import json
import random
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from math_app.curriculum.tiers import rating_to_tier_status
from math_app.curriculum.topics import get_topic, list_topics
from math_app.db.database import get_db
from math_app.db.models import ActivePracticeQuestion, PlacementSession, QuestionAttempt, UserProfile
from math_app.engine.generator import GeneratedQuestion, generate_question
from math_app.engine.grader import evaluate_sandbox, grade_answer
from math_app.engine.placement import start_placement, submit_placement_answer
from math_app.engine.progression import (
    apply_answer_progression,
    complexity_for_streak,
    ensure_profile,
    ensure_progress_map,
    is_topic_unlocked,
    manual_select_start,
    streak_target,
    to_topic_progress_out,
)
from math_app.engine.qotd import build_qotd_out, get_or_create_qotd, submit_qotd
from math_app.engine.review import get_next_review_question, list_due_reviews, submit_review_answer
from math_app.schemas import (
    AnalyticsOut,
    AnswerFeedbackOut,
    AnswerSubmitRequest,
    BranchStatOut,
    ConceptGuideOut,
    DriveBackupOut,
    ManualStartRequest,
    MistakeItemOut,
    PlacementAnswerRequest,
    PlacementStartOut,
    PlacementStepOut,
    ProfileOut,
    QotdOut,
    QotdSubmitOut,
    QuestionOut,
    RatingPointOut,
    ReviewDueOut,
    SandboxRequest,
    SandboxResponse,
    SettingsUpdateRequest,
    TopicDetailOut,
    TopicProgressOut,
    WorkedExampleStep,
)

DEFAULT_DRIVE_FOLDER_ID = "1kX9bAZbkxA9WJLp-6dkS5dMivIPze7pR"

router = APIRouter(prefix="/api/v1")


def _profile_out(profile: UserProfile) -> ProfileOut:
    mode = "strict" if profile.streak_reset_mode == "strict" else "soft"
    return ProfileOut(
        id=profile.id,
        display_name=profile.display_name,
        rating=round(profile.rating, 1),
        tier_status=rating_to_tier_status(profile.rating),
        is_onboarded=profile.is_onboarded,
        active_topic_id=profile.active_topic_id,
        streak_reset_mode=mode,
        daily_streak=profile.daily_streak,
        last_qotd_date=profile.last_qotd_date,
    )


def _concept_guide_out(topic_id: str) -> ConceptGuideOut:
    t = get_topic(topic_id)
    g = t.concept_guide
    return ConceptGuideOut(
        topic_id=t.id,
        title=t.title,
        tier=t.tier,
        branch=t.branch,
        difficulty_weight=t.difficulty_weight,
        intuition=g.intuition,
        rules_latex=g.rules_latex,
        worked_example_problem=g.worked_example_problem,
        worked_example_steps=[
            WorkedExampleStep(explanation=s.explanation, math_latex=s.math_latex)
            for s in g.worked_example_steps
        ],
        common_pitfalls=g.common_pitfalls,
        sandbox_examples=g.sandbox_examples,
    )


@router.get("/profile", response_model=ProfileOut)
def get_profile(db: Session = Depends(get_db)) -> ProfileOut:
    profile = ensure_profile(db)
    ensure_progress_map(db, profile.id)
    return _profile_out(profile)


@router.patch("/settings", response_model=ProfileOut)
def update_settings(payload: SettingsUpdateRequest, db: Session = Depends(get_db)) -> ProfileOut:
    profile = ensure_profile(db)
    if payload.display_name is not None:
        profile.display_name = payload.display_name.strip()
    if payload.streak_reset_mode is not None:
        profile.streak_reset_mode = payload.streak_reset_mode
    db.commit()
    db.refresh(profile)
    return _profile_out(profile)


@router.post("/onboarding/manual", response_model=ProfileOut)
def onboarding_manual(payload: ManualStartRequest, db: Session = Depends(get_db)) -> ProfileOut:
    profile = ensure_profile(db)
    try:
        manual_select_start(db, profile, tier=payload.tier, topic_id=payload.topic_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _profile_out(profile)


@router.post("/placement/start", response_model=PlacementStartOut)
def placement_start(
    max_steps: int = Query(default=10, ge=3, le=15),
    db: Session = Depends(get_db),
) -> PlacementStartOut:
    profile = ensure_profile(db)
    return start_placement(db, profile, max_steps=max_steps)


@router.post("/placement/{session_id}/answer", response_model=PlacementStepOut)
def placement_answer(
    session_id: int,
    payload: PlacementAnswerRequest,
    db: Session = Depends(get_db),
) -> PlacementStepOut:
    profile = ensure_profile(db)
    session = db.get(PlacementSession, session_id)
    if session is None or session.user_id != profile.id:
        raise HTTPException(status_code=404, detail="Placement session not found.")
    try:
        return submit_placement_answer(db, profile, session, payload.action, payload.answer)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/topics", response_model=list[TopicProgressOut])
def get_topics(db: Session = Depends(get_db)) -> list[TopicProgressOut]:
    profile = ensure_profile(db)
    progress_map = ensure_progress_map(db, profile.id)
    ordered = sorted(list_topics(), key=lambda t: (t.difficulty_weight, t.branch, t.id))
    return [to_topic_progress_out(t, progress_map[t.id], progress_map) for t in ordered]


@router.get("/topics/{topic_id}", response_model=TopicDetailOut)
def get_topic_detail(topic_id: str, db: Session = Depends(get_db)) -> TopicDetailOut:
    try:
        topic = get_topic(topic_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    profile = ensure_profile(db)
    progress_map = ensure_progress_map(db, profile.id)
    return TopicDetailOut(
        progress=to_topic_progress_out(topic, progress_map[topic.id], progress_map),
        concept_guide=_concept_guide_out(topic_id),
    )


@router.post("/topics/{topic_id}/select", response_model=ProfileOut)
def select_active_topic(topic_id: str, db: Session = Depends(get_db)) -> ProfileOut:
    try:
        topic = get_topic(topic_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    profile = ensure_profile(db)
    progress_map = ensure_progress_map(db, profile.id)
    if not is_topic_unlocked(topic, progress_map):
        raise HTTPException(
            status_code=400,
            detail=f"Topic '{topic_id}' is locked until prerequisites are cleared: {', '.join(topic.prerequisites)}",
        )
    profile.active_topic_id = topic.id
    profile.is_onboarded = True
    # Clear stale active practice question when switching topics.
    existing = db.query(ActivePracticeQuestion).filter(ActivePracticeQuestion.user_id == profile.id).first()
    if existing is not None:
        db.delete(existing)
    db.commit()
    db.refresh(profile)
    return _profile_out(profile)


@router.post("/sandbox/evaluate", response_model=SandboxResponse)
def sandbox_evaluate(payload: SandboxRequest) -> SandboxResponse:
    try:
        result_str, result_latex = evaluate_sandbox(payload.expression, payload.operation)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid expression: {exc}") from exc
    return SandboxResponse(
        input=payload.expression,
        operation=payload.operation,
        result=result_str,
        result_latex=result_latex,
    )


@router.get("/practice/next", response_model=QuestionOut)
def get_next_practice_question(
    force_new: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> QuestionOut:
    profile = ensure_profile(db)
    progress_map = ensure_progress_map(db, profile.id)
    topic_id = profile.active_topic_id or "arithmetic_ops"
    topic = get_topic(topic_id)
    prog = progress_map[topic_id]
    target = streak_target(topic.difficulty_weight)

    active = db.query(ActivePracticeQuestion).filter(ActivePracticeQuestion.user_id == profile.id).first()
    if active is not None and active.mode == "practice" and active.topic_id == topic_id and not force_new:
        q = GeneratedQuestion.from_json(active.question_json)
        forfeited = active.forfeited_streak
    else:
        complexity = complexity_for_streak(prog.streak, target)
        seed = random.SystemRandom().randint(1, 2_000_000_000)
        q = generate_question(topic_id, seed=seed, complexity=complexity)
        if active is None:
            active = ActivePracticeQuestion(
                user_id=profile.id,
                topic_id=topic_id,
                mode="practice",
                seed=seed,
                complexity=q.complexity,
                question_json=q.to_json(),
                forfeited_streak=False,
            )
            db.add(active)
        else:
            active.topic_id = topic_id
            active.mode = "practice"
            active.seed = seed
            active.complexity = q.complexity
            active.question_json = q.to_json()
            active.forfeited_streak = False
        db.commit()
        forfeited = False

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
        streak_target=target,
        forfeited_streak=forfeited,
    )


@router.post("/practice/forfeit-solution")
def forfeit_active_solution(db: Session = Depends(get_db)) -> dict:
    profile = ensure_profile(db)
    active = db.query(ActivePracticeQuestion).filter(ActivePracticeQuestion.user_id == profile.id).first()
    if active is None:
        raise HTTPException(status_code=404, detail="No active practice question found.")
    active.forfeited_streak = True
    db.commit()
    q = GeneratedQuestion.from_json(active.question_json)
    return {
        "forfeited_streak": True,
        "expected_answer": q.expected_answer,
        "expected_latex": q.expected_latex,
        "solution_steps": q.solution_steps,
    }


@router.post("/practice/submit", response_model=AnswerFeedbackOut)
def submit_practice_answer(payload: AnswerSubmitRequest, db: Session = Depends(get_db)) -> AnswerFeedbackOut:
    profile = ensure_profile(db)
    active = db.query(ActivePracticeQuestion).filter(ActivePracticeQuestion.user_id == profile.id).first()
    if active is None:
        raise HTTPException(status_code=404, detail="No active practice question. Fetch /api/v1/practice/next first.")

    q = GeneratedQuestion.from_json(active.question_json)
    grade = grade_answer(payload.answer, q.expected_answer, q.answer_type)

    rating_before, rating_after, prog, _mastered, advanced_to = apply_answer_progression(
        db=db,
        profile=profile,
        topic_id=q.topic_id,
        complexity=q.complexity,
        is_correct=grade.is_correct,
        streak_eligible=not active.forfeited_streak,
    )

    db.add(
        QuestionAttempt(
            user_id=profile.id,
            topic_id=q.topic_id,
            mode="practice",
            seed=q.seed,
            complexity=q.complexity,
            prompt_latex=q.prompt_latex,
            expected_answer=q.expected_answer,
            submitted_answer=payload.answer.strip(),
            is_correct=grade.is_correct,
            rating_before=rating_before,
            rating_after=rating_after,
        )
    )
    db.delete(active)
    db.commit()

    topic = get_topic(q.topic_id)
    next_title = get_topic(advanced_to).title if advanced_to else None
    feedback_msg = grade.feedback_message
    if active.forfeited_streak and grade.is_correct:
        feedback_msg = "Correct! (Streak unchanged because the exact solution was revealed.)"

    return AnswerFeedbackOut(
        is_correct=grade.is_correct,
        submitted_answer=payload.answer.strip(),
        expected_answer=q.expected_answer,
        expected_latex=q.expected_latex,
        feedback_message=feedback_msg,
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


@router.get("/qotd", response_model=QotdOut)
def get_qotd(
    quiz_date: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
) -> QotdOut:
    profile = ensure_profile(db)
    record, q = get_or_create_qotd(db, profile, quiz_date=quiz_date)
    return build_qotd_out(db, profile, record, q)


@router.post("/qotd/submit", response_model=QotdSubmitOut)
def post_qotd_submit(
    payload: AnswerSubmitRequest,
    quiz_date: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
) -> QotdSubmitOut:
    profile = ensure_profile(db)
    try:
        return submit_qotd(db, profile, payload.answer, quiz_date=quiz_date)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/review/due", response_model=list[ReviewDueOut])
def get_due_reviews(db: Session = Depends(get_db)) -> list[ReviewDueOut]:
    profile = ensure_profile(db)
    return list_due_reviews(db, profile)


@router.get("/review/next", response_model=QuestionOut)
def get_review_next(
    topic_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> QuestionOut:
    profile = ensure_profile(db)
    try:
        return get_next_review_question(db, profile, topic_id=topic_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/review/submit", response_model=AnswerFeedbackOut)
def post_review_submit(payload: AnswerSubmitRequest, db: Session = Depends(get_db)) -> AnswerFeedbackOut:
    profile = ensure_profile(db)
    try:
        return submit_review_answer(db, profile, payload.answer)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _build_export_payload(db: Session, profile: UserProfile) -> dict:
    progress_map = ensure_progress_map(db, profile.id)
    ordered = sorted(list_topics(), key=lambda t: (t.difficulty_weight, t.branch, t.id))
    attempts = (
        db.query(QuestionAttempt)
        .filter(QuestionAttempt.user_id == profile.id)
        .order_by(QuestionAttempt.id.desc())
        .limit(100)
        .all()
    )
    return {
        "exported_at": datetime.now(UTC).isoformat(),
        "profile": _profile_out(profile).model_dump(),
        "topics": [to_topic_progress_out(t, progress_map[t.id], progress_map).model_dump() for t in ordered],
        "recent_attempts": [
            {
                "topic_id": a.topic_id,
                "mode": a.mode,
                "is_correct": a.is_correct,
                "rating_before": a.rating_before,
                "rating_after": a.rating_after,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in attempts
        ],
    }


@router.get("/export")
def export_progress(db: Session = Depends(get_db)) -> dict:
    profile = ensure_profile(db)
    return _build_export_payload(db, profile)


@router.post("/backup/drive", response_model=DriveBackupOut)
def backup_to_drive(
    folder_id: str = Query(default=DEFAULT_DRIVE_FOLDER_ID),
    db: Session = Depends(get_db),
) -> DriveBackupOut:
    profile = ensure_profile(db)
    payload = _build_export_payload(db, profile)
    filename = f"math_app_progress_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}.json"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir) / filename
        tmp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        try:
            proc = subprocess.run(
                ["gdrive", "mutate", "upload", str(tmp_path), "--parent", folder_id],
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
        except FileNotFoundError:
            return DriveBackupOut(
                uploaded=False,
                folder_id=folder_id,
                filename=filename,
                message="gdrive CLI is not installed on this host.",
            )
        if proc.returncode != 0:
            return DriveBackupOut(
                uploaded=False,
                folder_id=folder_id,
                filename=filename,
                message=proc.stderr.strip() or proc.stdout.strip() or "gdrive upload failed.",
            )
    return DriveBackupOut(
        uploaded=True,
        folder_id=folder_id,
        filename=filename,
        message="Progress backup uploaded to Google Drive.",
    )


@router.get("/analytics", response_model=AnalyticsOut)
def get_analytics(db: Session = Depends(get_db)) -> AnalyticsOut:
    profile = ensure_profile(db)
    progress_map = ensure_progress_map(db, profile.id)
    attempts = (
        db.query(QuestionAttempt)
        .filter(QuestionAttempt.user_id == profile.id)
        .order_by(QuestionAttempt.id.asc())
        .all()
    )
    total_attempts = len(attempts)
    total_correct = sum(1 for a in attempts if a.is_correct)
    accuracy_pct = round((total_correct / total_attempts) * 100.0, 1) if total_attempts else 0.0

    # Last 40 chronological points for rating history graph.
    recent_slice = attempts[-40:]
    rating_history = [
        RatingPointOut(
            index=idx + 1,
            rating=round(a.rating_after, 1),
            mode=a.mode,
            topic_id=a.topic_id,
            is_correct=a.is_correct,
            created_at=a.created_at.isoformat() if a.created_at else None,
        )
        for idx, a in enumerate(recent_slice)
    ]

    # Branch breakdown combining topic mastery + attempt accuracy.
    branch_buckets: dict[str, dict] = {}
    for t in list_topics():
        b = branch_buckets.setdefault(
            t.branch,
            {"attempts": 0, "correct": 0, "mastered": 0, "total": 0},
        )
        prog = progress_map[t.id]
        b["total"] += 1
        if prog.mastered or prog.placed_cleared:
            b["mastered"] += 1
        b["attempts"] += prog.attempts_count
        b["correct"] += prog.correct_count

    branch_stats = [
        BranchStatOut(
            branch=branch,
            attempts=vals["attempts"],
            correct=vals["correct"],
            accuracy_pct=round((vals["correct"] / vals["attempts"]) * 100.0, 1) if vals["attempts"] else 0.0,
            mastered_count=vals["mastered"],
            total_count=vals["total"],
        )
        for branch, vals in sorted(branch_buckets.items())
    ]

    mistakes = [a for a in reversed(attempts) if not a.is_correct][:20]
    recent_mistakes = []
    for m in mistakes:
        try:
            title = get_topic(m.topic_id).title
        except KeyError:
            title = m.topic_id
        recent_mistakes.append(
            MistakeItemOut(
                topic_id=m.topic_id,
                topic_title=title,
                mode=m.mode,
                prompt_latex=m.prompt_latex,
                submitted_answer=m.submitted_answer,
                expected_answer=m.expected_answer,
                created_at=m.created_at.isoformat() if m.created_at else None,
            )
        )

    return AnalyticsOut(
        total_attempts=total_attempts,
        total_correct=total_correct,
        accuracy_pct=accuracy_pct,
        rating_history=rating_history,
        branch_stats=branch_stats,
        recent_mistakes=recent_mistakes,
    )
