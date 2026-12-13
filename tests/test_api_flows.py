from fastapi.testclient import TestClient

from math_app.db.database import get_session_factory
from math_app.db.models import ActivePracticeQuestion, DailyQuizRecord
from math_app.engine.generator import GeneratedQuestion


def test_profile_defaults_and_streak_toggle_setting(client: TestClient) -> None:
    resp = client.get("/api/v1/profile")
    assert resp.status_code == 200
    data = resp.json()
    assert data["streak_reset_mode"] == "soft"
    assert data["tier_status"]["tier"] == "Foundations"

    patch = client.patch("/api/v1/settings", json={"streak_reset_mode": "strict", "display_name": "Alex"})
    assert patch.status_code == 200
    updated = patch.json()
    assert updated["streak_reset_mode"] == "strict"
    assert updated["display_name"] == "Alex"


def test_practice_soft_vs_strict_streak_and_topic_advancement(client: TestClient) -> None:
    # Start manually at arithmetic_ops (Foundations, d=1, K(1)=3).
    start = client.post("/api/v1/onboarding/manual", json={"topic_id": "arithmetic_ops"})
    assert start.status_code == 200
    assert start.json()["active_topic_id"] == "arithmetic_ops"

    session_factory = get_session_factory()

    def _current_expected() -> str:
        with session_factory() as db:
            row = db.query(ActivePracticeQuestion).first()
            assert row is not None
            return GeneratedQuestion.from_json(row.question_json).expected_answer

    # Get 2 right in a row -> streak = 2.
    for expected_streak in (1, 2):
        q = client.get("/api/v1/practice/next")
        assert q.status_code == 200
        ans = _current_expected()
        sub = client.post("/api/v1/practice/submit", json={"answer": ans})
        assert sub.status_code == 200
        assert sub.json()["is_correct"] is True
        assert sub.json()["topic_streak"] == expected_streak

    # Default "soft" mode: wrong answer steps streak back from 2 -> 1.
    client.get("/api/v1/practice/next")
    miss = client.post("/api/v1/practice/submit", json={"answer": "99999999"})
    assert miss.status_code == 200
    assert miss.json()["is_correct"] is False
    assert miss.json()["topic_streak"] == 1

    # Switch to "strict" mode: wrong answer resets streak from 1 -> 0.
    client.patch("/api/v1/settings", json={"streak_reset_mode": "strict"})
    client.get("/api/v1/practice/next")
    miss2 = client.post("/api/v1/practice/submit", json={"answer": "99999999"})
    assert miss2.status_code == 200
    assert miss2.json()["topic_streak"] == 0

    # Now answer 3 correct in a row -> masters arithmetic_ops and advances depth-first in number_sense.
    final_sub = None
    for _ in range(3):
        client.get("/api/v1/practice/next")
        ans = _current_expected()
        final_sub = client.post("/api/v1/practice/submit", json={"answer": ans}).json()
    assert final_sub is not None
    assert final_sub["topic_mastered"] is True
    assert final_sub["advanced_to_topic_id"] in {"fractions_ratios", "exponents_roots"}


def test_forfeit_solution_does_not_grant_streak(client: TestClient) -> None:
    client.post("/api/v1/onboarding/manual", json={"topic_id": "arithmetic_ops"})
    client.get("/api/v1/practice/next")
    reveal = client.post("/api/v1/practice/forfeit-solution")
    assert reveal.status_code == 200
    expected_ans = reveal.json()["expected_answer"]

    sub = client.post("/api/v1/practice/submit", json={"answer": expected_ans})
    assert sub.status_code == 200
    assert sub.json()["is_correct"] is True
    assert sub.json()["topic_streak"] == 0


def test_placement_diagnostic_completes_and_sets_frontier(client: TestClient) -> None:
    start = client.post("/api/v1/placement/start?max_steps=4")
    assert start.status_code == 200
    sess_id = start.json()["session_id"]

    # Step 1: idk, Step 2-4: idk -> places user in Foundations.
    step_data = None
    for _ in range(4):
        resp = client.post(f"/api/v1/placement/{sess_id}/answer", json={"action": "idk"})
        assert resp.status_code == 200
        step_data = resp.json()

    assert step_data is not None
    assert step_data["completed"] is True
    assert step_data["placed_topic_id"] == "arithmetic_ops"
    assert client.get("/api/v1/profile").json()["is_onboarded"] is True


def test_qotd_deterministic_and_daily_streak(client: TestClient) -> None:
    client.post("/api/v1/onboarding/manual", json={"topic_id": "arithmetic_ops"})
    q1 = client.get("/api/v1/qotd?quiz_date=2026-12-10")
    q2 = client.get("/api/v1/qotd?quiz_date=2026-12-10")
    assert q1.status_code == 200
    assert q1.json()["question"]["prompt_text"] == q2.json()["question"]["prompt_text"]

    session_factory = get_session_factory()
    with session_factory() as db:
        rec = db.query(DailyQuizRecord).filter(DailyQuizRecord.quiz_date == "2026-12-10").first()
        assert rec is not None
        ans_day1 = GeneratedQuestion.from_json(rec.question_json).expected_answer

    sub1 = client.post("/api/v1/qotd/submit?quiz_date=2026-12-10", json={"answer": ans_day1})
    assert sub1.status_code == 200
    assert sub1.json()["is_correct"] is True
    assert sub1.json()["daily_streak"] == 1
    assert sub1.json()["topic_streak"] == 1

    # Duplicate submission on same day is rejected.
    dup = client.post("/api/v1/qotd/submit?quiz_date=2026-12-10", json={"answer": ans_day1})
    assert dup.status_code == 409

    # Next day QotD increments daily_streak to 2.
    client.get("/api/v1/qotd?quiz_date=2026-12-11")
    with session_factory() as db:
        rec2 = db.query(DailyQuizRecord).filter(DailyQuizRecord.quiz_date == "2026-12-11").first()
        assert rec2 is not None
        ans_day2 = GeneratedQuestion.from_json(rec2.question_json).expected_answer

    sub2 = client.post("/api/v1/qotd/submit?quiz_date=2026-12-11", json={"answer": ans_day2})
    assert sub2.status_code == 200
    assert sub2.json()["daily_streak"] == 2


def test_topic_concept_guide_and_sandbox_endpoint(client: TestClient) -> None:
    detail = client.get("/api/v1/topics/linear_equations")
    assert detail.status_code == 200
    guide = detail.json()["concept_guide"]
    assert guide["title"] == "Linear Equations"
    assert len(guide["worked_example_steps"]) >= 2

    sandbox = client.post("/api/v1/sandbox/evaluate", json={"expression": "(x+2)^2", "operation": "expand"})
    assert sandbox.status_code == 200
    assert sandbox.json()["result"] == "x**2 + 4*x + 4"


def test_curriculum_covers_all_five_tiers_and_review_export(client: TestClient) -> None:
    topics = client.get("/api/v1/topics").json()
    tiers = {t["tier"] for t in topics}
    assert tiers == {"Foundations", "Intermediate", "Advanced", "Undergraduate", "Olympiad"}
    assert len(topics) == 20

    # Master arithmetic_ops and force its review due date into the past to test spaced repetition review.
    client.post("/api/v1/onboarding/manual", json={"topic_id": "arithmetic_ops"})
    session_factory = get_session_factory()
    for _ in range(3):
        client.get("/api/v1/practice/next")
        with session_factory() as db:
            row = db.query(ActivePracticeQuestion).first()
            assert row is not None
            ans = GeneratedQuestion.from_json(row.question_json).expected_answer
        client.post("/api/v1/practice/submit", json={"answer": ans})

    from datetime import UTC, datetime, timedelta
    from math_app.db.models import TopicProgress

    with session_factory() as db:
        tp = db.query(TopicProgress).filter(TopicProgress.topic_id == "arithmetic_ops").first()
        assert tp is not None and tp.mastered is True
        tp.next_review_at = datetime.now(UTC) - timedelta(hours=1)
        db.commit()

    due = client.get("/api/v1/review/due")
    assert due.status_code == 200
    assert len(due.json()) == 1
    assert due.json()[0]["topic_id"] == "arithmetic_ops"

    rev_q = client.get("/api/v1/review/next")
    assert rev_q.status_code == 200
    with session_factory() as db:
        row = db.query(ActivePracticeQuestion).filter(ActivePracticeQuestion.mode == "review").first()
        assert row is not None
        rev_ans = GeneratedQuestion.from_json(row.question_json).expected_answer
    rev_sub = client.post("/api/v1/review/submit", json={"answer": rev_ans})
    assert rev_sub.status_code == 200
    assert rev_sub.json()["is_correct"] is True
    assert len(client.get("/api/v1/review/due").json()) == 0

    exported = client.get("/api/v1/export")
    assert exported.status_code == 200
    assert len(exported.json()["topics"]) == 20

    root_html = client.get("/")
    assert root_html.status_code == 200
    assert ("Math App" in root_html.text) or ("math_app_client" in root_html.text)


def test_concurrent_initial_requests_are_thread_safe(client: TestClient) -> None:
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [
            executor.submit(client.get, path)
            for path in ("/api/v1/profile", "/api/v1/topics", "/api/v1/qotd", "/api/v1/review/due")
        ]
        statuses = [f.result().status_code for f in futures]
    assert statuses == [200, 200, 200, 200]


def test_analytics_records_history_branches_and_mistakes(client: TestClient) -> None:
    client.post("/api/v1/onboarding/manual", json={"topic_id": "arithmetic_ops"})
    client.get("/api/v1/practice/next")
    client.post("/api/v1/practice/submit", json={"answer": "99999999"})

    analytics = client.get("/api/v1/analytics")
    assert analytics.status_code == 200
    data = analytics.json()
    assert data["total_attempts"] == 1
    assert data["total_correct"] == 0
    assert len(data["rating_history"]) == 1
    assert len(data["recent_mistakes"]) == 1
    assert data["recent_mistakes"][0]["topic_id"] == "arithmetic_ops"
    assert any(b["branch"] == "number_sense" for b in data["branch_stats"])
