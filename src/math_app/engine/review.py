import random
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from math_app.curriculum.tiers import difficulty_to_rating, rating_to_tier_status
from math_app.curriculum.topics import get_topic
from math_app.db.models import ActivePracticeQuestion, QuestionAttempt, TopicProgress, UserProfile
from math_app.engine.generator import GeneratedQuestion, generate_question
from math_app.engine.grader import grade_answer
from math_app.engine.progression import elo_update, ensure_progress_map, streak_target
from math_app.schemas import AnswerFeedbackOut, QuestionOut, ReviewDueOut

REVIEW_LADDER_DAYS = [1, 3, 7, 21, 60]


def _next_interval(current_days: int, is_correct: bool) -> int:
    if not is_correct:
        return 1
    for step in REVIEW_LADDER_DAYS:
        if step > current_days:
            return step
    return 60


def _ensure_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def list_due_reviews(db: Session, profile: UserProfile, now: datetime | None = None) -> list[ReviewDueOut]:
    current_time = now or datetime.now(UTC)
    progress_map = ensure_progress_map(db, profile.id)
    due: list[ReviewDueOut] = []
    for tid, prog in progress_map.items():
        if not prog.mastered:
            continue
        due_at = _ensure_aware(prog.next_review_at)
        if due_at is None or due_at <= current_time:
            t = get_topic(tid)
            due.append(
                ReviewDueOut(
                    topic_id=tid,
                    title=t.title,
                    branch=t.branch,
                    tier=t.tier,
                    difficulty_weight=t.difficulty_weight,
                    review_interval_days=prog.review_interval_days,
                    next_review_at=due_at.isoformat() if due_at else None,
                )
            )
    due.sort(key=lambda item: (item.difficulty_weight, item.topic_id))
    return due


def get_next_review_question(db: Session, profile: UserProfile, topic_id: str | None = None) -> QuestionOut:
    due = list_due_reviews(db, profile)
    if topic_id is not None:
        target_id = topic_id
        get_topic(target_id)
    elif due:
        target_id = due[0].topic_id
    else:
        raise ValueError("No mastered topics are currently due for spaced repetition review.")

    topic = get_topic(target_id)
    progress_map = ensure_progress_map(db, profile.id)
    prog = progress_map[target_id]

    seed = random.SystemRandom().randint(1, 2_000_000_000)
    q = generate_question(target_id, seed=seed, complexity=0.65)

    active = db.query(ActivePracticeQuestion).filter(ActivePracticeQuestion.user_id == profile.id).first()
    if active is None:
        active = ActivePracticeQuestion(
            user_id=profile.id,
            topic_id=target_id,
            mode="review",
            seed=seed,
            complexity=q.complexity,
            question_json=q.to_json(),
            forfeited_streak=False,
        )
        db.add(active)
    else:
        active.topic_id = target_id
        active.mode = "review"
        active.seed = seed
        active.complexity = q.complexity
        active.question_json = q.to_json()
        active.forfeited_streak = False
    db.commit()

    return QuestionOut(
        topic_id=topic.id,
        topic_title=topic.title,
        branch=topic.branch,
        tier=topic.tier,
        difficulty_weight=topic.difficulty_weight,
        complexity=q.complexity,
        prompt_text=q.prompt_text,
        prompt_latex=q.prompt_latex,
        answer_type=q.answer_type,
        hint=q.hint,
        streak=prog.streak,
        streak_target=streak_target(topic.difficulty_weight),
    )


def submit_review_answer(db: Session, profile: UserProfile, submitted_answer: str) -> AnswerFeedbackOut:
    active = (
        db.query(ActivePracticeQuestion)
        .filter(ActivePracticeQuestion.user_id == profile.id, ActivePracticeQuestion.mode == "review")
        .first()
    )
    if active is None:
        raise ValueError("No active review question. Fetch /api/v1/review/next first.")

    q = GeneratedQuestion.from_json(active.question_json)
    grade = grade_answer(submitted_answer, q.expected_answer, q.answer_type)
    topic = get_topic(q.topic_id)
    progress_map = ensure_progress_map(db, profile.id)
    prog: TopicProgress = progress_map[q.topic_id]

    rating_before = profile.rating
    q_rating = difficulty_to_rating(topic.difficulty_weight) + (q.complexity - 0.5) * 120.0
    rating_after = elo_update(rating_before, q_rating, grade.is_correct, k_step=16.0)
    profile.rating = rating_after

    prog.attempts_count += 1
    if grade.is_correct:
        prog.correct_count += 1
    prog.review_interval_days = _next_interval(prog.review_interval_days, grade.is_correct)
    prog.next_review_at = datetime.now(UTC) + timedelta(days=prog.review_interval_days)
    prog.last_practiced_at = datetime.now(UTC)

    db.add(
        QuestionAttempt(
            user_id=profile.id,
            topic_id=q.topic_id,
            mode="review",
            seed=q.seed,
            complexity=q.complexity,
            prompt_latex=q.prompt_latex,
            expected_answer=q.expected_answer,
            submitted_answer=submitted_answer.strip(),
            is_correct=grade.is_correct,
            rating_before=rating_before,
            rating_after=rating_after,
        )
    )
    db.delete(active)
    db.commit()
    db.refresh(profile)
    db.refresh(prog)

    msg = (
        f"Review complete! Next review scheduled in {prog.review_interval_days} day(s)."
        if grade.is_correct
        else f"{grade.feedback_message} (Scheduled for a quick refresher in 1 day; your active topic streak is unaffected.)"
    )

    return AnswerFeedbackOut(
        is_correct=grade.is_correct,
        submitted_answer=submitted_answer.strip(),
        expected_answer=q.expected_answer,
        expected_latex=q.expected_latex,
        feedback_message=msg,
        solution_steps=q.solution_steps,
        rating_before=rating_before,
        rating_after=rating_after,
        tier_status=rating_to_tier_status(rating_after),
        topic_id=q.topic_id,
        topic_streak=prog.streak,
        streak_target=streak_target(topic.difficulty_weight),
        topic_mastered=prog.mastered,
    )
