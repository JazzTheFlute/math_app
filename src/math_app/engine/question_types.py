import json
from dataclasses import asdict, dataclass


@dataclass
class GeneratedQuestion:
    topic_id: str
    seed: int
    complexity: float
    prompt_text: str
    prompt_latex: str
    answer_type: str  # "number" | "expression" | "factored_expression" | "inequality" | "set" | "tuple"
    expected_answer: str
    expected_latex: str
    hint: str
    solution_steps: list[str]

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, raw: str) -> "GeneratedQuestion":
        return cls(**json.loads(raw))
