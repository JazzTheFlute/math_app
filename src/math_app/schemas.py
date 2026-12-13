from typing import Literal

from pydantic import BaseModel, Field

StreakResetMode = Literal["soft", "strict"]
MasteryTierName = Literal["Foundations", "Intermediate", "Advanced", "Undergraduate", "Olympiad"]


class TierStatus(BaseModel):
    tier: MasteryTierName
    tier_index: int
    sub_level: str
    progress_in_tier: float
    rating: float
    academic_equivalent: str
    next_tier: str | None = None
    next_tier_rating: float | None = None


class TopicProgressOut(BaseModel):
    topic_id: str
    title: str
    branch: str
    tier: MasteryTierName
    difficulty_weight: int
    prerequisites: list[str]
    streak: int
    streak_target: int
    mastered: bool
    placed_cleared: bool
    unlocked: bool
    attempts_count: int
    correct_count: int


class ProfileOut(BaseModel):
    id: int
    display_name: str
    rating: float
    tier_status: TierStatus
    is_onboarded: bool
    active_topic_id: str | None
    streak_reset_mode: StreakResetMode
    daily_streak: int
    last_qotd_date: str | None


class SettingsUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    streak_reset_mode: StreakResetMode | None = None


class ManualStartRequest(BaseModel):
    tier: MasteryTierName | None = None
    topic_id: str | None = None


class WorkedExampleStep(BaseModel):
    explanation: str
    math_latex: str


class ConceptGuideOut(BaseModel):
    topic_id: str
    title: str
    tier: MasteryTierName
    branch: str
    difficulty_weight: int
    intuition: str
    rules_latex: list[str]
    worked_example_problem: str
    worked_example_steps: list[WorkedExampleStep]
    common_pitfalls: list[str]
    sandbox_examples: list[str]


class TopicDetailOut(BaseModel):
    progress: TopicProgressOut
    concept_guide: ConceptGuideOut


class QuestionOut(BaseModel):
    topic_id: str
    topic_title: str
    branch: str
    tier: MasteryTierName
    difficulty_weight: int
    complexity: float
    prompt_text: str
    prompt_latex: str
    answer_type: str
    hint: str | None = None
    streak: int | None = None
    streak_target: int | None = None
    forfeited_streak: bool = False


class AnswerSubmitRequest(BaseModel):
    answer: str = Field(..., min_length=1)


class AnswerFeedbackOut(BaseModel):
    is_correct: bool
    submitted_answer: str
    expected_answer: str
    expected_latex: str
    feedback_message: str
    solution_steps: list[str]
    rating_before: float
    rating_after: float
    tier_status: TierStatus
    topic_id: str
    topic_streak: int
    streak_target: int
    topic_mastered: bool
    advanced_to_topic_id: str | None = None
    next_topic_title: str | None = None


class PlacementStartOut(BaseModel):
    session_id: int
    step: int
    max_steps: int
    estimated_rating: float
    tier_status: TierStatus
    question: QuestionOut


class PlacementAnswerRequest(BaseModel):
    action: Literal["submit", "idk"] = "submit"
    answer: str | None = None


class PlacementStepOut(BaseModel):
    session_id: int
    completed: bool
    step: int
    max_steps: int
    estimated_rating: float
    tier_status: TierStatus
    last_is_correct: bool | None = None
    last_feedback: str | None = None
    question: QuestionOut | None = None
    placed_topic_id: str | None = None
    cleared_topic_ids: list[str] = Field(default_factory=list)


class QotdOut(BaseModel):
    quiz_date: str
    completed: bool
    is_correct: bool | None = None
    daily_streak: int
    question: QuestionOut
    submitted_answer: str | None = None
    expected_answer: str | None = None
    expected_latex: str | None = None
    solution_steps: list[str] = Field(default_factory=list)


class QotdSubmitOut(AnswerFeedbackOut):
    quiz_date: str
    daily_streak: int


class SandboxRequest(BaseModel):
    expression: str = Field(..., min_length=1, max_length=200)
    operation: Literal["simplify", "factor", "expand", "evaluate"] = "simplify"


class SandboxResponse(BaseModel):
    input: str
    operation: str
    result: str
    result_latex: str


class ReviewDueOut(BaseModel):
    topic_id: str
    title: str
    branch: str
    tier: MasteryTierName
    difficulty_weight: int
    review_interval_days: int
    next_review_at: str | None = None


class DriveBackupOut(BaseModel):
    uploaded: bool
    folder_id: str
    filename: str
    message: str


class RatingPointOut(BaseModel):
    index: int
    rating: float
    mode: str
    topic_id: str
    is_correct: bool
    created_at: str | None = None


class BranchStatOut(BaseModel):
    branch: str
    attempts: int
    correct: int
    accuracy_pct: float
    mastered_count: int
    total_count: int


class MistakeItemOut(BaseModel):
    topic_id: str
    topic_title: str
    mode: str
    prompt_latex: str
    submitted_answer: str
    expected_answer: str
    created_at: str | None = None


class AnalyticsOut(BaseModel):
    total_attempts: int
    total_correct: int
    accuracy_pct: float
    rating_history: list[RatingPointOut]
    branch_stats: list[BranchStatOut]
    recent_mistakes: list[MistakeItemOut]

