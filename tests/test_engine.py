from math_app.curriculum.tiers import rating_to_tier_status
from math_app.curriculum.topics import TOPICS
from math_app.db.models import TopicProgress
from math_app.engine.generator import generate_question
from math_app.engine.grader import evaluate_sandbox, grade_answer
from math_app.engine.progression import select_next_topic, streak_target


def test_tier_mapping_scales_across_all_five_tiers() -> None:
    assert rating_to_tier_status(150).tier == "Foundations"
    assert rating_to_tier_status(750).tier == "Intermediate"
    assert rating_to_tier_status(1400).tier == "Advanced"
    assert rating_to_tier_status(2000).tier == "Undergraduate"
    top = rating_to_tier_status(2650)
    assert top.tier == "Olympiad"
    assert top.sub_level == "Olympiad I"


def test_streak_target_scales_with_difficulty() -> None:
    assert streak_target(1) == 3
    assert streak_target(2) == 3
    assert streak_target(3) == 4
    assert streak_target(4) == 5
    assert streak_target(6) == 6
    assert streak_target(10) == 9


def test_all_generators_and_grader_roundtrip() -> None:
    for topic_id in TOPICS:
        for c in (0.0, 0.5, 1.0):
            q = generate_question(topic_id, seed=9876, complexity=c)
            result = grade_answer(q.expected_answer, q.expected_answer, q.answer_type)
            assert result.is_correct, f"Failed roundtrip for {topic_id} (c={c}): {result.feedback_message}"


def test_symbolic_grader_edge_cases() -> None:
    assert grade_answer("(x - 3)(x - 2)", "(x - 2)*(x - 3)", "factored_expression").is_correct
    unfactored = grade_answer("x^2 - 5x + 6", "(x - 2)*(x - 3)", "factored_expression")
    assert not unfactored.is_correct
    assert "factored" in unfactored.feedback_message.lower()

    assert grade_answer("-3 <= x", "x >= -3", "inequality").is_correct
    flipped = grade_answer("x <= -3", "x >= -3", "inequality")
    assert not flipped.is_correct
    assert "flip" in flipped.feedback_message.lower()

    assert grade_answer("3, -2", "-2, 3", "set").is_correct
    assert grade_answer("4, 1", "(4, 1)", "tuple").is_correct
    swapped = grade_answer("(1, 4)", "(4, 1)", "tuple")
    assert not swapped.is_correct
    assert "swapped" in swapped.feedback_message.lower()


def test_depth_first_branch_advancement() -> None:
    # Simulate mastering linear_equations (algebra) while coordinate_geometry (geometry) is also unlocked.
    prog_map = {
        tid: TopicProgress(
            user_id=1,
            topic_id=tid,
            mastered=(tid in {"arithmetic_ops", "fractions_ratios", "exponents_roots", "linear_equations"}),
            placed_cleared=False,
        )
        for tid in TOPICS
    }
    next_id = select_next_topic("linear_equations", prog_map)
    # Must stay in algebra branch (linear_inequalities) instead of switching to geometry or discrete.
    assert next_id == "linear_inequalities"


def test_sandbox_evaluator() -> None:
    res, _latex = evaluate_sandbox("x**2 - 5*x + 6", operation="factor")
    assert res == "(x - 3)*(x - 2)" or res == "(x - 2)*(x - 3)"
