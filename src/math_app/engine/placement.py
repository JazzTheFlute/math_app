import json
import random
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from math_app.curriculum.tiers import difficulty_to_rating, rating_to_tier_status
from math_app.curriculum.topics import get_topic, list_topics
from math_app.db.models import PlacementSession, QuestionAttempt, UserProfile
from math_app.engine.generator import GeneratedQuestion, generate_question
from math_app.engine.grader import grade_answer
from math_app.engine.progression import (
    elo_update,
    ensure_progress_map,
    is_topic_unlocked,
)
from math_app.schemas import PlacementStartOut, PlacementStepOut, QuestionOut


def _to_question_out(q: GeneratedQuestion) -> QuestionOut:
    t = get_topic(q.topic_id)
    return QuestionOut(
        topic_id=t.id,
        topic_title=t.title,
        branch=t.branch,
        tier=t.tier,
        difficulty_weight=t.difficulty_weight,
        complexity=q.complexity,
        prompt_text=q.prompt_text,
        prompt_latex=q.prompt_latex,
        answer_type=q.answer_type,
        hint=q.hint,
    )


def _pick_diagnostic_question(estimated_rating: float, asked_topic_ids: set[str], step: int) -> GeneratedQuestion:
    candidates = [t for t in list_topics() if t.id not in asked_topic_ids]
    if not candidates:
        candidates = list_topics()
    candidates.sort(key=lambda t: (abs(difficulty_to_rating(t.difficulty_weight) - estimated_rating), t.difficulty_weight))
    chosen = candidates[0]
    topic_base = difficulty_to_rating(chosen.difficulty_weight)
    complexity = max(0.1, min(0.95, 0.5 + (estimated_rating - topic_base) / 300.0))
    seed = random.SystemRandom().randint(1, 2_000_000_000) + step
    return generate_question(chosen.id, seed=seed, complexity=complexity)


def start_placement(db: Session, profile: UserProfile, max_steps: int = 10) -> PlacementStartOut:
    # Close any prior active placement session cleanly.
    active = (
        db.query(PlacementSession)
        .filter(PlacementSession.user_id == profile.id, PlacementSession.status == "active")
        .all()
    )
    for sess in active:
        sess.status = "completed"
        sess.completed_at = datetime.now(UTC)

    initial_rating = 800.0
    first_q = _pick_diagnostic_question(initial_rating, set(), step=0)
    session = PlacementSession(
        user_id=profile.id,
        status="active",
        current_rating=initial_rating,
        step_count=0,
        max_steps=max_steps,
        history_json="[]",
        current_question_json=first_q.to_json(),
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return PlacementStartOut(
        session_id=session.id,
        step=1,
        max_steps=session.max_steps,
        estimated_rating=session.current_rating,
        tier_status=rating_to_tier_status(session.current_rating),
        question=_to_question_out(first_q),
    )


def submit_placement_answer(
    db: Session,
    profile: UserProfile,
    session: PlacementSession,
    action: str,
    answer: str | None,
) -> PlacementStepOut:
    if session.status != "active" or not session.current_question_json:
        raise ValueError("Placement session is already completed.")

    q = GeneratedQuestion.from_json(session.current_question_json)
    topic = get_topic(q.topic_id)
    history: list[dict] = json.loads(session.history_json)

    if action == "idk":
        is_correct = False
        submitted_str = "[Skipped / Haven't learned yet]"
        feedback = "Skipped — adjusting level downward."
    else:
        if not answer or not answer.strip():
            raise ValueError("Answer is required when action is 'submit'.")
        submitted_str = answer.strip()
        grade = grade_answer(submitted_str, q.expected_answer, q.answer_type)
        is_correct = grade.is_correct
        feedback = grade.feedback_message

    rating_before = session.current_rating
    q_rating = difficulty_to_rating(topic.difficulty_weight) + (q.complexity - 0.5) * 120.0
    k_step = max(80.0, 220.0 - session.step_count * 15.0)
    rating_after = elo_update(rating_before, q_rating, is_correct, k_step=k_step)

    session.current_rating = rating_after
    session.step_count += 1
    history.append({"topic_id": q.topic_id, "is_correct": is_correct, "rating_after": rating_after})
    session.history_json = json.dumps(history)

    db.add(
        QuestionAttempt(
            user_id=profile.id,
            topic_id=q.topic_id,
            mode="placement",
            seed=q.seed,
            complexity=q.complexity,
            prompt_latex=q.prompt_latex,
            expected_answer=q.expected_answer,
            submitted_answer=submitted_str,
            is_correct=is_correct,
            rating_before=rating_before,
            rating_after=rating_after,
        )
    )

    if session.step_count >= session.max_steps:
        session.status = "completed"
        session.completed_at = datetime.now(UTC)
        session.current_question_json = None

        progress_map = ensure_progress_map(db, profile.id)
        for p in progress_map.values():
            p.streak = 0
            p.mastered = False
            p.placed_cleared = False

        missed_topic_ids = {item["topic_id"] for item in history if not item["is_correct"]}
        correct_total = sum(1 for item in history if item["is_correct"])
        if correct_total == 0:
            rating_after = min(rating_after, 200.0)
            session.current_rating = rating_after

        # Mark topics comfortably below estimated rating as placed_cleared (respecting DAG order and missed topics).
        ordered = sorted(list_topics(), key=lambda t: (t.difficulty_weight, t.id))
        cleared_ids: list[str] = []
        for t in ordered:
            t_rating = difficulty_to_rating(t.difficulty_weight)
            prereqs_ok = all(progress_map[pr].placed_cleared for pr in t.prerequisites)
            if prereqs_ok and t.id not in missed_topic_ids and t_rating <= rating_after - 150.0:
                progress_map[t.id].placed_cleared = True
                cleared_ids.append(t.id)

        unlocked_frontier = [
            t for t in ordered if is_topic_unlocked(t, progress_map) and not progress_map[t.id].placed_cleared
        ]
        if unlocked_frontier:
            unlocked_frontier.sort(key=lambda t: (abs(difficulty_to_rating(t.difficulty_weight) - rating_after), t.difficulty_weight))
            placed_topic = unlocked_frontier[0].id
        else:
            placed_topic = ordered[-1].id

        profile.rating = rating_after
        profile.is_onboarded = True
        profile.active_topic_id = placed_topic
        db.commit()
        db.refresh(session)
        db.refresh(profile)

        return PlacementStepOut(
            session_id=session.id,
            completed=True,
            step=session.step_count,
            max_steps=session.max_steps,
            estimated_rating=rating_after,
            tier_status=rating_to_tier_status(rating_after),
            last_is_correct=is_correct,
            last_feedback=feedback,
            question=None,
            placed_topic_id=placed_topic,
            cleared_topic_ids=cleared_ids,
        )

    asked_ids = {item["topic_id"] for item in history}
    next_q = _pick_diagnostic_question(rating_after, asked_ids, step=session.step_count)
    session.current_question_json = next_q.to_json()
    db.commit()
    db.refresh(session)

    return PlacementStepOut(
        session_id=session.id,
        completed=False,
        step=session.step_count + 1,
        max_steps=session.max_steps,
        estimated_rating=rating_after,
        tier_status=rating_to_tier_status(rating_after),
        last_is_correct=is_correct,
        last_feedback=feedback,
        question=_to_question_out(next_q),
    )
