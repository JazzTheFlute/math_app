import hashlib
import threading
from datetime import UTC, date, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from math_app.curriculum.tiers import rating_to_tier_status
from math_app.curriculum.topics import get_topic
from math_app.db.models import DailyQuizRecord, QuestionAttempt, UserProfile
from math_app.engine.generator import GeneratedQuestion, generate_question
from math_app.engine.grader import grade_answer
from math_app.engine.progression import (
    apply_answer_progression,
    complexity_for_streak,
    ensure_progress_map,
    streak_target,
)
from math_app.schemas import QotdOut, QotdSubmitOut, QuestionOut

_QOTD_LOCK = threading.RLock()


def _deterministic_seed(quiz_date: str, user_id: int, topic_id: str) -> int:
    digest = hashlib.sha256(f"{quiz_date}:{user_id}:{topic_id}".encode()).digest()
    return int.from_bytes(digest[:4], "big") % 2_000_000_000


def _current_date_str(override_date: str | None = None) -> str:
    if override_date:
        return override_date
    return datetime.now().date().isoformat()


def get_or_create_qotd(db: Session, profile: UserProfile, quiz_date: str | None = None) -> tuple[DailyQuizRecord, GeneratedQuestion]:
    day = _current_date_str(quiz_date)
    with _QOTD_LOCK:
        record = (
            db.query(DailyQuizRecord)
            .filter(DailyQuizRecord.user_id == profile.id, DailyQuizRecord.quiz_date == day)
            .first()
        )
        if record is not None:
            return record, GeneratedQuestion.from_json(record.question_json)

        topic_id = profile.active_topic_id or "arithmetic_ops"
        topic = get_topic(topic_id)
        progress_map = ensure_progress_map(db, profile.id)
        prog = progress_map[topic_id]
        target = streak_target(topic.difficulty_weight)
        complexity = complexity_for_streak(prog.streak, target)
        seed = _deterministic_seed(day, profile.id, topic_id)
        q = generate_question(topic_id, seed=seed, complexity=complexity)

        record = DailyQuizRecord(
            user_id=profile.id,
            quiz_date=day,
            topic_id=topic_id,
            seed=seed,
            question_json=q.to_json(),
            completed=False,
        )
        db.add(record)
        try:
            db.commit()
            db.refresh(record)
        except IntegrityError:
            db.rollback()
            record = (
                db.query(DailyQuizRecord)
                .filter(DailyQuizRecord.user_id == profile.id, DailyQuizRecord.quiz_date == day)
                .first()
            )
            assert record is not None
            return record, GeneratedQuestion.from_json(record.question_json)
        return record, q


def build_qotd_out(db: Session, profile: UserProfile, record: DailyQuizRecord, q: GeneratedQuestion) -> QotdOut:
    topic = get_topic(record.topic_id)
    progress_map = ensure_progress_map(db, profile.id)
    prog = progress_map[record.topic_id]
    q_out = QuestionOut(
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
    return QotdOut(
        quiz_date=record.quiz_date,
        completed=record.completed,
        is_correct=record.is_correct,
        daily_streak=profile.daily_streak,
        question=q_out,
        submitted_answer=record.submitted_answer if record.completed else None,
        expected_answer=q.expected_answer if record.completed else None,
        expected_latex=q.expected_latex if record.completed else None,
        solution_steps=q.solution_steps if record.completed else [],
    )


def submit_qotd(
    db: Session,
    profile: UserProfile,
    submitted_answer: str,
    quiz_date: str | None = None,
) -> QotdSubmitOut:
    record, q = get_or_create_qotd(db, profile, quiz_date=quiz_date)
    if record.completed:
        raise ValueError(f"Question of the Day for {record.quiz_date} has already been completed.")

    grade = grade_answer(submitted_answer, q.expected_answer, q.answer_type)

    # Update daily streak based on consecutive calendar dates.
    day_obj = date.fromisoformat(record.quiz_date)
    yesterday_str = (day_obj - timedelta(days=1)).isoformat()
    if grade.is_correct:
        if profile.last_qotd_date == yesterday_str:
            profile.daily_streak += 1
        elif profile.last_qotd_date != record.quiz_date:
            profile.daily_streak = 1
        profile.last_qotd_date = record.quiz_date
    else:
        profile.daily_streak = 0
        profile.last_qotd_date = record.quiz_date

    record.completed = True
    record.is_correct = grade.is_correct
    record.submitted_answer = submitted_answer.strip()
    record.completed_at = datetime.now(UTC)

    rating_before, rating_after, prog, mastered, advanced_to = apply_answer_progression(
        db=db,
        profile=profile,
        topic_id=q.topic_id,
        complexity=q.complexity,
        is_correct=grade.is_correct,
        streak_eligible=True,
    )

    db.add(
        QuestionAttempt(
            user_id=profile.id,
            topic_id=q.topic_id,
            mode="qotd",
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
    db.commit()
    db.refresh(profile)

    topic = get_topic(q.topic_id)
    next_title = get_topic(advanced_to).title if advanced_to else None
    return QotdSubmitOut(
        quiz_date=record.quiz_date,
        daily_streak=profile.daily_streak,
        is_correct=grade.is_correct,
        submitted_answer=submitted_answer.strip(),
        expected_answer=q.expected_answer,
        expected_latex=q.expected_latex,
        feedback_message=grade.feedback_message,
        solution_steps=q.solution_steps,
        rating_before=rating_before,
        rating_after=rating_after,
        tier_status=rating_to_tier_status(rating_after),
        topic_id=q.topic_id,
        topic_streak=prog.streak,
        streak_target=streak_target(topic.difficulty_weight),
        topic_mastered=prog.mastered,
        advanced_to_topic_id=advanced_to,
        next_topic_title=next_title,
    )
