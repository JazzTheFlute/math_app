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


TOPICS: dict[str, TopicDef] = {
    "arithmetic_ops": TopicDef(
        id="arithmetic_ops",
        title="Integer & Order of Operations",
        branch="number_sense",
        tier="Foundations",
        difficulty_weight=1,
        prerequisites=(),
        concept_guide=ConceptGuide(
            intuition=(
                "Expressions are evaluated in a universal order (Parentheses, Exponents, "
                "Multiplication/Division left-to-right, Addition/Subtraction left-to-right) "
                "so every reader gets the exact same value."
            ),
            rules_latex=[
                r"\text{Order: } () \to a^n \to \times, \div\text{ (left to right)} \to +, -\text{ (left to right)}",
                r"a - (-b) = a + b, \qquad (-a)(-b) = ab",
            ],
            worked_example_problem=r"Evaluate $8 - 3 \times (4 - 7) + 2^2$.",
            worked_example_steps=[
                WorkedExampleStepDef("Evaluate inside parentheses first.", r"4 - 7 = -3"),
                WorkedExampleStepDef("Evaluate the exponent.", r"2^2 = 4"),
                WorkedExampleStepDef("Multiply before adding or subtracting.", r"3 \times (-3) = -9"),
                WorkedExampleStepDef("Subtracting a negative adds, then finish left to right.", r"8 - (-9) + 4 = 8 + 9 + 4 = 21"),
            ],
            common_pitfalls=[
                "Adding or subtracting before multiplying.",
                "Forgetting that subtracting a negative turns into addition.",
                "Applying a negative sign inside (-a)^2 inconsistently vs -a^2.",
            ],
            sandbox_examples=["8 - 3*(4 - 7) + 2**2", "(12 - 4) / 2 + 5 * (-3)"],
        ),
    ),
    "fractions_ratios": TopicDef(
        id="fractions_ratios",
        title="Fractions, Decimals & Ratios",
        branch="number_sense",
        tier="Foundations",
        difficulty_weight=2,
        prerequisites=("arithmetic_ops",),
        concept_guide=ConceptGuide(
            intuition=(
                "A fraction represents parts of a whole. To add or subtract fractions, "
                "they must share the same unit size (a common denominator); to multiply, "
                "scale numerators and denominators directly."
            ),
            rules_latex=[
                r"\frac{a}{b} + \frac{c}{d} = \frac{ad + bc}{bd}",
                r"\frac{a}{b} \times \frac{c}{d} = \frac{ac}{bd}, \qquad \frac{a}{b} \div \frac{c}{d} = \frac{a}{b} \times \frac{d}{c}",
            ],
            worked_example_problem=r"Simplify $\frac{2}{3} + \frac{3}{4}$.",
            worked_example_steps=[
                WorkedExampleStepDef("Find the least common denominator of 3 and 4, which is 12.", r"\frac{2}{3} = \frac{8}{12}, \quad \frac{3}{4} = \frac{9}{12}"),
                WorkedExampleStepDef("Add the numerators while keeping the denominator.", r"\frac{8 + 9}{12} = \frac{17}{12}"),
            ],
            common_pitfalls=[
                "Adding denominators together when adding fractions.",
                "Forgetting to reduce the final fraction by the GCD.",
                "Forgetting to take the reciprocal of the second fraction when dividing.",
            ],
            sandbox_examples=["2/3 + 3/4", "(5/6) / (10/9)"],
        ),
    ),
    "exponents_roots": TopicDef(
        id="exponents_roots",
        title="Exponents & Radicals",
        branch="number_sense",
        tier="Foundations",
        difficulty_weight=2,
        prerequisites=("arithmetic_ops",),
        concept_guide=ConceptGuide(
            intuition=(
                "Exponents count repeated multiplication. When the bases match, multiplying "
                "adds the powers and dividing subtracts them; radicals undo integer powers."
            ),
            rules_latex=[
                r"a^m \cdot a^n = a^{m+n}, \qquad \frac{a^m}{a^n} = a^{m-n}, \qquad (a^m)^n = a^{mn}",
                r"\sqrt{a \cdot b} = \sqrt{a}\sqrt{b} \quad (a,b \ge 0)",
            ],
            worked_example_problem=r"Simplify $\sqrt{72}$.",
            worked_example_steps=[
                WorkedExampleStepDef("Factor out the largest perfect square dividing 72.", r"72 = 36 \times 2"),
                WorkedExampleStepDef("Split the radical and evaluate the perfect square.", r"\sqrt{36 \times 2} = \sqrt{36}\sqrt{2} = 6\sqrt{2}"),
            ],
            common_pitfalls=[
                "Multiplying exponents instead of adding them in a^m * a^n.",
                "Assuming sqrt(a + b) equals sqrt(a) + sqrt(b).",
            ],
            sandbox_examples=["sqrt(72)", "(2**3 * 2**4) / 2**2"],
        ),
    ),
    "linear_equations": TopicDef(
        id="linear_equations",
        title="Linear Equations",
        branch="algebra",
        tier="Intermediate",
        difficulty_weight=3,
        prerequisites=("fractions_ratios", "exponents_roots"),
        concept_guide=ConceptGuide(
            intuition=(
                "An equation is a balanced scale. Whatever valid operation you apply to one side "
                "must be applied to the other until the unknown variable x stands alone."
            ),
            rules_latex=[
                r"ax + b = c \implies x = \frac{c - b}{a} \quad (a \ne 0)",
                r"a(x + k) = ax + ak",
            ],
            worked_example_problem=r"Solve $3x - 7 = x + 5$ for $x$.",
            worked_example_steps=[
                WorkedExampleStepDef("Collect x terms on the left by subtracting x from both sides.", r"2x - 7 = 5"),
                WorkedExampleStepDef("Add 7 to both sides.", r"2x = 12"),
                WorkedExampleStepDef("Divide both sides by 2.", r"x = 6"),
            ],
            common_pitfalls=[
                "Forgetting to flip the sign when moving a term across the equals sign.",
                "Distributing a leading coefficient to only the first term inside parentheses.",
            ],
            sandbox_examples=["3*x - 7 - (x + 5)", "2*(x + 4) - 10"],
        ),
    ),
    "linear_inequalities": TopicDef(
        id="linear_inequalities",
        title="Linear Inequalities",
        branch="algebra",
        tier="Intermediate",
        difficulty_weight=3,
        prerequisites=("linear_equations",),
        concept_guide=ConceptGuide(
            intuition=(
                "Inequalities behave just like linear equations when adding or subtracting, "
                "except multiplying or dividing by a negative number reverses the order on the number line."
            ),
            rules_latex=[
                r"a < b \implies a + c < b + c",
                r"a < b \text{ and } k < 0 \implies ka > kb",
            ],
            worked_example_problem=r"Solve $-2x + 5 \le 11$.",
            worked_example_steps=[
                WorkedExampleStepDef("Subtract 5 from both sides.", r"-2x \le 6"),
                WorkedExampleStepDef("Divide by -2 and flip the inequality direction.", r"x \ge -3"),
            ],
            common_pitfalls=[
                "Forgetting to reverse < / > when dividing by a negative coefficient.",
                "Confusing strict (<, >) with inclusive (<=, >=) inequalities.",
            ],
            sandbox_examples=["-2*x + 5", "4*(x - 1) - 8"],
        ),
    ),
    "systems_of_equations": TopicDef(
        id="systems_of_equations",
        title="Systems of Linear Equations",
        branch="algebra",
        tier="Intermediate",
        difficulty_weight=4,
        prerequisites=("linear_inequalities",),
        concept_guide=ConceptGuide(
            intuition=(
                "A system of two linear equations looks for the single point (x, y) where both "
                "lines cross. Elimination combines scaled equations to cancel one variable at a time."
            ),
            rules_latex=[
                r"\begin{cases} a_1 x + b_1 y = c_1 \\ a_2 x + b_2 y = c_2 \end{cases}",
                r"\text{Substitute } y \text{ or scale equations so one variable cancels.}",
            ],
            worked_example_problem=r"Solve $\begin{cases} 2x + y = 7 \\ x - y = 2 \end{cases}$.",
            worked_example_steps=[
                WorkedExampleStepDef("Add the two equations directly to eliminate y.", r"(2x + x) + (y - y) = 7 + 2 \implies 3x = 9"),
                WorkedExampleStepDef("Solve for x.", r"x = 3"),
                WorkedExampleStepDef("Substitute x = 3 into the second equation to find y.", r"3 - y = 2 \implies y = 1 \implies (3, 1)"),
            ],
            common_pitfalls=[
                "Forgetting to multiply every term (including the constant) when scaling an equation.",
                "Mixing up the order (x, y) in the final coordinate pair.",
            ],
            sandbox_examples=["2*3 + 1", "3 - 1"],
        ),
    ),
    "polynomial_factoring": TopicDef(
        id="polynomial_factoring",
        title="Polynomials & Factoring",
        branch="algebra",
        tier="Advanced",
        difficulty_weight=5,
        prerequisites=("systems_of_equations",),
        concept_guide=ConceptGuide(
            intuition=(
                "Factoring rewrites a sum of terms as a product of simpler polynomials, revealing "
                "the structure and zeros of the expression."
            ),
            rules_latex=[
                r"x^2 + (p+q)x + pq = (x + p)(x + q)",
                r"a^2 - b^2 = (a - b)(a + b)",
            ],
            worked_example_problem=r"Factor $x^2 - 5x + 6$.",
            worked_example_steps=[
                WorkedExampleStepDef("Find two integers whose product is 6 and sum is -5.", r"(-2)(-3) = 6, \quad -2 + (-3) = -5"),
                WorkedExampleStepDef("Write as a product of binomials.", r"(x - 2)(x - 3)"),
            ],
            common_pitfalls=[
                "Getting the signs reversed when the middle term is negative and constant is positive.",
                "Forgetting to factor out a greatest common factor first.",
            ],
            sandbox_examples=["x**2 - 5*x + 6", "2*x**2 + 5*x - 3"],
        ),
    ),
    "quadratic_equations": TopicDef(
        id="quadratic_equations",
        title="Quadratic Equations",
        branch="algebra",
        tier="Advanced",
        difficulty_weight=5,
        prerequisites=("polynomial_factoring",),
        concept_guide=ConceptGuide(
            intuition=(
                "A quadratic equation ax^2 + bx + c = 0 describes a parabola crossing the x-axis. "
                "When factoring is tricky, the quadratic formula always finds the exact roots."
            ),
            rules_latex=[
                r"ax^2 + bx + c = 0 \implies x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}",
                r"\Delta = b^2 - 4ac \quad (\Delta > 0: 2\text{ real roots}, \ \Delta = 0: 1\text{ root})",
            ],
            worked_example_problem=r"Find the roots of $x^2 - x - 6 = 0$.",
            worked_example_steps=[
                WorkedExampleStepDef("Factor the quadratic expression.", r"(x - 3)(x + 2) = 0"),
                WorkedExampleStepDef("Set each factor to zero.", r"x = 3 \text{ or } x = -2"),
            ],
            common_pitfalls=[
                "Setting x equal to the constants in (x - r) without flipping the sign.",
                "Forgetting the negative sign on b or dividing only the radical by 2a.",
            ],
            sandbox_examples=["x**2 - x - 6", "2*x**2 - 7*x + 3"],
        ),
    ),
    "coordinate_geometry": TopicDef(
        id="coordinate_geometry",
        title="Coordinate Geometry & Slopes",
        branch="geometry",
        tier="Intermediate",
        difficulty_weight=3,
        prerequisites=("linear_equations",),
        concept_guide=ConceptGuide(
            intuition=(
                "Algebra meets geometry on the coordinate plane: slope measures steepness as "
                "rise over run, while the distance formula applies the Pythagorean theorem to point pairs."
            ),
            rules_latex=[
                r"m = \frac{y_2 - y_1}{x_2 - x_1}, \qquad d = \sqrt{(x_2 - x_1)^2 + (y_2 - y_1)^2}",
                r"M = \left(\frac{x_1 + x_2}{2}, \frac{y_1 + y_2}{2}\right)",
            ],
            worked_example_problem=r"Find the slope between $(1, 2)$ and $(5, 10)$.",
            worked_example_steps=[
                WorkedExampleStepDef("Compute change in y over change in x.", r"m = \frac{10 - 2}{5 - 1} = \frac{8}{4}"),
                WorkedExampleStepDef("Simplify the fraction.", r"m = 2"),
            ],
            common_pitfalls=[
                "Putting run over rise (delta x / delta y) instead of delta y / delta x.",
                "Subtracting coordinates in opposite orders in numerator and denominator.",
            ],
            sandbox_examples=["(10 - 2) / (5 - 1)", "sqrt((4 - 1)**2 + (6 - 2)**2)"],
        ),
    ),
    "pythagorean_triangles": TopicDef(
        id="pythagorean_triangles",
        title="Triangles & Pythagorean Theorem",
        branch="geometry",
        tier="Intermediate",
        difficulty_weight=4,
        prerequisites=("coordinate_geometry", "exponents_roots"),
        concept_guide=ConceptGuide(
            intuition=(
                "In any right triangle, the squares built on the two shorter legs add up in area "
                "to the square built on the longest side (the hypotenuse)."
            ),
            rules_latex=[
                r"a^2 + b^2 = c^2 \quad (c \text{ is the hypotenuse opposite } 90^\circ)",
                r"c = \sqrt{a^2 + b^2}, \qquad a = \sqrt{c^2 - b^2}",
            ],
            worked_example_problem=r"A right triangle has legs $6$ and $8$. Find the hypotenuse $c$.",
            worked_example_steps=[
                WorkedExampleStepDef("Substitute legs a = 6 and b = 8 into a^2 + b^2 = c^2.", r"c^2 = 6^2 + 8^2 = 36 + 64 = 100"),
                WorkedExampleStepDef("Take the positive square root.", r"c = \sqrt{100} = 10"),
            ],
            common_pitfalls=[
                "Adding a^2 + b^2 when solving for a leg instead of subtracting b^2 from c^2.",
                "Forgetting to take the square root at the end.",
            ],
            sandbox_examples=["sqrt(6**2 + 8**2)", "sqrt(13**2 - 5**2)"],
        ),
    ),
    "intro_probability": TopicDef(
        id="intro_probability",
        title="Counting & Basic Probability",
        branch="discrete",
        tier="Intermediate",
        difficulty_weight=4,
        prerequisites=("fractions_ratios",),
        concept_guide=ConceptGuide(
            intuition=(
                "When all outcomes are equally likely, probability is simply the fraction of "
                "favorable outcomes divided by total possible outcomes."
            ),
            rules_latex=[
                r"P(A) = \frac{\text{favorable outcomes}}{\text{total outcomes}}, \qquad 0 \le P(A) \le 1",
                r"P(\text{not } A) = 1 - P(A)",
            ],
            worked_example_problem=r"A bag has $3$ red and $5$ blue marbles. What is $P(\text{red})$?",
            worked_example_steps=[
                WorkedExampleStepDef("Count total marbles.", r"3 + 5 = 8"),
                WorkedExampleStepDef("Divide favorable outcomes by total outcomes.", r"P(\text{red}) = \frac{3}{8}"),
            ],
            common_pitfalls=[
                "Dividing favorable by unfavorable (odds) instead of favorable by total.",
                "Forgetting to include replacement vs. without-replacement adjustments.",
            ],
            sandbox_examples=["3 / (3 + 5)", "1 - (5 / 12)"],
        ),
    ),
    "trig_foundations": TopicDef(
        id="trig_foundations",
        title="Right-Triangle Trigonometry",
        branch="geometry",
        tier="Advanced",
        difficulty_weight=6,
        prerequisites=("pythagorean_triangles",),
        concept_guide=ConceptGuide(
            intuition=(
                "Similar right triangles share identical side ratios for a given acute angle. "
                "Sine, cosine, and tangent name those three fundamental side ratios (SOH-CAH-TOA)."
            ),
            rules_latex=[
                r"\sin\theta = \frac{\text{Opp}}{\text{Hyp}}, \quad \cos\theta = \frac{\text{Adj}}{\text{Hyp}}, \quad \tan\theta = \frac{\text{Opp}}{\text{Adj}}",
                r"\sin^2\theta + \cos^2\theta = 1",
            ],
            worked_example_problem=r"In a $5\text{-}12\text{-}13$ right triangle, find $\sin\theta$ if opposite is $5$.",
            worked_example_steps=[
                WorkedExampleStepDef("Identify the opposite side (5) and hypotenuse (13).", r"\text{Opp} = 5, \quad \text{Hyp} = 13"),
                WorkedExampleStepDef("Form the sine ratio.", r"\sin\theta = \frac{5}{13}"),
            ],
            common_pitfalls=[
                "Confusing opposite and adjacent sides relative to the target angle.",
                "Dividing by a leg instead of the hypotenuse for sine or cosine.",
            ],
            sandbox_examples=["sin(pi/6)", "cos(pi/4)**2 + sin(pi/4)**2"],
        ),
    ),
}


def list_topics() -> list[TopicDef]:
    return list(TOPICS.values())


def get_topic(topic_id: str) -> TopicDef:
    if topic_id not in TOPICS:
        raise KeyError(f"Unknown topic_id: {topic_id}")
    return TOPICS[topic_id]
