from dataclasses import dataclass

from math_app.schemas import MasteryTierName


@dataclass(frozen=True)
class WorkedExampleStepDef:
    explanation: str
    math_latex: str


@dataclass(frozen=True)
class ConceptGuide:
    intuition: str
    rules_latex: list[str]
    worked_example_problem: str
    worked_example_steps: list[WorkedExampleStepDef]
    common_pitfalls: list[str]
    sandbox_examples: list[str]


@dataclass(frozen=True)
class TopicDef:
    id: str
    title: str
    branch: str
    tier: MasteryTierName
    difficulty_weight: int
    prerequisites: tuple[str, ...]
    concept_guide: ConceptGuide
