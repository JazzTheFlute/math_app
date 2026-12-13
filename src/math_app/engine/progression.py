import threading
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from math_app.curriculum.tiers import TIER_BASELINE_RATING, difficulty_to_rating
from math_app.curriculum.topics import TOPICS, TopicDef, get_topic, list_topics
from math_app.db.models import TopicProgress, UserProfile
from math_app.schemas import MasteryTierName, TopicProgressOut

_BOOTSTRAP_LOCK = threading.RLock()


def streak_target(difficulty_weight: int) -> int:
    """Harder topics require more consecutive correct answers: K(d) = 3 + floor(0.7 * (d - 1))."""
    d = max(1, difficulty_weight)
    return 3 + int(0.7 * (d - 1))


def complexity_for_streak(streak: int, target: int) -> float:
    if target <= 1:
        return 0.0
    return round(max(0.0, min(1.0, streak / (target - 1))), 3)


def elo_update(rating: float, question_rating: float, is_correct: bool, k_step: float = 32.0) -> float:
    expected = 1.0 / (1.0 + 10.0 ** ((question_rating - rating) / 400.0))
    actual = 1.0 if is_correct else 0.0
    return round(max(0.0, rating + k_step * (actual - expected)), 2)


def ensure_profile(db: Session, user_id: int = 1) -> UserProfile:
    with _BOOTSTRAP_LOCK:
        profile = db.get(UserProfile, user_id)
        if profile is None:
            profile = UserProfile(
                id=user_id,
                display_name="Learner",
                rating=200.0,
                is_onboarded=False,
                active_topic_id="arithmetic_ops",
                streak_reset_mode="soft",
                daily_streak=0,
            )
            db.add(profile)
            try:
                db.commit()
                db.refresh(profile)
            except IntegrityError:
                db.rollback()
                profile = db.get(UserProfile, user_id)
                assert profile is not None
        if not profile.active_topic_id or profile.active_topic_id not in TOPICS:
            profile.active_topic_id = "arithmetic_ops"
            db.commit()
            db.refresh(profile)
        return profile


def ensure_progress_map(db: Session, user_id: int) -> dict[str, TopicProgress]:
    with _BOOTSTRAP_LOCK:
        rows = db.query(TopicProgress).filter(TopicProgress.user_id == user_id).all()
        by_topic = {row.topic_id: row for row in rows}
        created = False
        for topic in list_topics():
            if topic.id not in by_topic:
                row = TopicProgress(user_id=user_id, topic_id=topic.id)
                db.add(row)
                by_topic[topic.id] = row
                created = True
        if created:
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
            rows = db.query(TopicProgress).filter(TopicProgress.user_id == user_id).all()
            by_topic = {row.topic_id: row for row in rows}
        return by_topic


def is_topic_unlocked(topic: TopicDef, progress_map: dict[str, TopicProgress]) -> bool:
    for prereq_id in topic.prerequisites:
        p = progress_map.get(prereq_id)
        if p is None or not (p.mastered or p.placed_cleared):
            return False
    return True


def select_next_topic(current_topic_id: str, progress_map: dict[str, TopicProgress]) -> str:
    """Advance depth-first along the current branch before switching branches."""
    current = get_topic(current_topic_id)
    unlocked_unmastered = [
        t
        for t in list_topics()
        if is_topic_unlocked(t, progress_map) and not progress_map[t.id].mastered
    ]
    if not unlocked_unmastered:
        # All curriculum topics mastered: stay on highest-difficulty topic in current branch (or overall).
        same_branch = [t for t in list_topics() if t.branch == current.branch]
        pool = same_branch or list_topics()
        pool.sort(key=lambda t: (-t.difficulty_weight, t.id))
        return pool[0].id

    same_branch_candidates = [t for t in unlocked_unmastered if t.branch == current.branch]
    if same_branch_candidates:
        ge_current = [t for t in same_branch_candidates if t.difficulty_weight >= current.difficulty_weight]
        pool = ge_current if ge_current else same_branch_candidates
        pool.sort(key=lambda t: (t.difficulty_weight, t.id))
        return pool[0].id

    # Current branch has no unlocked unmastered topics left: pick lowest-difficulty unlocked topic across other branches.
    unlocked_unmastered.sort(key=lambda t: (t.difficulty_weight, t.branch, t.id))
    return unlocked_unmastered[0].id


def apply_answer_progression(
    db: Session,
    profile: UserProfile,
    topic_id: str,
    complexity: float,
    is_correct: bool,
    streak_eligible: bool = True,
) -> tuple[float, float, TopicProgress, bool, str | None]:
    progress_map = ensure_progress_map(db, profile.id)
    prog = progress_map[topic_id]
    topic = get_topic(topic_id)
    target = streak_target(topic.difficulty_weight)

    rating_before = profile.rating
    q_rating = difficulty_to_rating(topic.difficulty_weight) + (complexity - 0.5) * 120.0
    rating_after = elo_update(rating_before, q_rating, is_correct, k_step=32.0)
    profile.rating = rating_after

    prog.attempts_count += 1
    prog.last_practiced_at = datetime.now(UTC)

    newly_mastered = False
    advanced_to: str | None = None

    if is_correct:
        prog.correct_count += 1
        if streak_eligible:
            prog.streak += 1
            if prog.streak >= target:
                if not prog.mastered:
                    newly_mastered = True
                    prog.review_interval_days = 3
                    prog.next_review_at = datetime.now(UTC) + timedelta(days=3)
                prog.mastered = True
                if profile.active_topic_id == topic_id:
                    next_id = select_next_topic(topic_id, progress_map)
                    if next_id != topic_id:
                        profile.active_topic_id = next_id
                        advanced_to = next_id
    else:
        if streak_eligible:
            if profile.streak_reset_mode == "strict":
                prog.streak = 0
            else:
                prog.streak = max(0, prog.streak - 1)

    db.commit()
    db.refresh(profile)
    db.refresh(prog)
    return rating_before, rating_after, prog, newly_mastered, advanced_to


def _clear_ancestors(topic_id: str, progress_map: dict[str, TopicProgress]) -> None:
    topic = get_topic(topic_id)
    for prereq_id in topic.prerequisites:
        _clear_ancestors(prereq_id, progress_map)
        progress_map[prereq_id].placed_cleared = True


def manual_select_start(
    db: Session,
    profile: UserProfile,
    tier: MasteryTierName | None = None,
    topic_id: str | None = None,
) -> str:
    progress_map = ensure_progress_map(db, profile.id)
    for p in progress_map.values():
        p.streak = 0
        p.mastered = False
        p.placed_cleared = False

    if topic_id is not None:
        target = get_topic(topic_id)
        _clear_ancestors(target.id, progress_map)
        profile.rating = difficulty_to_rating(target.difficulty_weight)
        profile.active_topic_id = target.id
    elif tier is not None:
        candidates = [t for t in list_topics() if t.tier == tier]
        if candidates:
            candidates.sort(key=lambda t: (t.difficulty_weight, t.id))
            target = candidates[0]
        else:
            # Tiers above the current vertical slice start at the highest available frontier topic.
            ordered = sorted(list_topics(), key=lambda t: (-t.difficulty_weight, t.id))
            target = ordered[0]
        _clear_ancestors(target.id, progress_map)
        profile.rating = TIER_BASELINE_RATING[tier]
        profile.active_topic_id = target.id
    else:
        profile.rating = 200.0
        profile.active_topic_id = "arithmetic_ops"

    profile.is_onboarded = True
    db.commit()
    db.refresh(profile)
    return profile.active_topic_id


def to_topic_progress_out(topic: TopicDef, prog: TopicProgress, progress_map: dict[str, TopicProgress]) -> TopicProgressOut:
    return TopicProgressOut(
        topic_id=topic.id,
        title=topic.title,
        branch=topic.branch,
        tier=topic.tier,
        difficulty_weight=topic.difficulty_weight,
        prerequisites=list(topic.prerequisites),
        streak=prog.streak,
        streak_target=streak_target(topic.difficulty_weight),
        mastered=prog.mastered,
        placed_cleared=prog.placed_cleared,
        unlocked=is_topic_unlocked(topic, progress_map),
        attempts_count=prog.attempts_count,
        correct_count=prog.correct_count,
    )
