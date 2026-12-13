from math_app.schemas import MasteryTierName, TierStatus

TIER_BANDS: list[tuple[MasteryTierName, int, float, float | None, str]] = [
    ("Foundations", 1, 0.0, 600.0, "Elementary Arithmetic & Number Sense"),
    ("Intermediate", 2, 600.0, 1200.0, "Pre-Algebra, Algebra I & Euclidean Geometry"),
    ("Advanced", 3, 1200.0, 1800.0, "Algebra II, Trigonometry & Pre-Calculus"),
    ("Undergraduate", 4, 1800.0, 2400.0, "University Calculus, Linear Algebra & Stats"),
    ("Olympiad", 5, 2400.0, None, "Contest Math & Proof-Level Analysis"),
]

TIER_BASELINE_RATING: dict[MasteryTierName, float] = {
    "Foundations": 200.0,
    "Intermediate": 700.0,
    "Advanced": 1300.0,
    "Undergraduate": 1900.0,
    "Olympiad": 2500.0,
}


def difficulty_to_rating(difficulty_weight: int) -> float:
    """Map difficulty_weight d in [1..10] onto the continuous rating scale."""
    clamped = max(1, min(10, difficulty_weight))
    # d=1 -> 200, d=2 -> 425, d=3 -> 650, d=4 -> 875, d=5 -> 1100, d=6 -> 1325, ...
    return 200.0 + (clamped - 1) * 225.0


def rating_to_tier_status(rating: float) -> TierStatus:
    r = max(0.0, float(rating))
    for idx, (tier, tier_index, low, high, equiv) in enumerate(TIER_BANDS):
        if high is None or r < high:
            if high is None:
                # Unbounded top tier: progress cycles through 300-point Olympiad milestones.
                offset = r - low
                milestone = int(offset // 300.0) + 1
                progress = round((offset % 300.0) / 300.0, 3)
                roman = {1: "I", 2: "II", 3: "III"}.get(milestone, f"{milestone}")
                sub_level = f"Olympiad {roman}"
                next_tier = f"Olympiad {milestone + 1}"
                next_tier_rating = low + milestone * 300.0
            else:
                span = high - low
                progress = round(max(0.0, min(1.0, (r - low) / span)), 3)
                sub_step = min(9, int(progress * 10))
                sub_level = f"{tier} {tier_index}.{sub_step}"
                next_tier = TIER_BANDS[idx + 1][0]
                next_tier_rating = high
            return TierStatus(
                tier=tier,
                tier_index=tier_index,
                sub_level=sub_level,
                progress_in_tier=progress,
                rating=round(r, 1),
                academic_equivalent=equiv,
                next_tier=next_tier,
                next_tier_rating=next_tier_rating,
            )
    # Fallback (unreachable)
    return TierStatus(
        tier="Olympiad",
        tier_index=5,
        sub_level="Olympiad I",
        progress_in_tier=0.0,
        rating=round(r, 1),
        academic_equivalent="Contest Math & Proof-Level Analysis",
    )
