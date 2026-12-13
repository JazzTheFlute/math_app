from math_app.curriculum.topic_types import ConceptGuide, TopicDef, WorkedExampleStepDef

ADVANCED_TOPICS: dict[str, TopicDef] = {
    "logs_exponentials": TopicDef(
        id="logs_exponentials",
        title="Logarithms & Exponential Equations",
        branch="algebra",
        tier="Advanced",
        difficulty_weight=6,
        prerequisites=("quadratic_equations", "exponents_roots"),
        concept_guide=ConceptGuide(
            intuition=(
                "A logarithm answers 'what exponent turns base b into x?' "
                "Because logarithms and exponentials are inverses, taking a log brings unknown exponents down to earth."
            ),
            rules_latex=[
                r"\log_b(x) = y \iff b^y = x \quad (b > 0,\ b \ne 1,\ x > 0)",
                r"\log_b(xy) = \log_b x + \log_b y, \qquad \log_b(x^k) = k \log_b x",
            ],
            worked_example_problem=r"Solve $\log_2(3x - 2) = 4$.",
            worked_example_steps=[
                WorkedExampleStepDef("Rewrite in exponential form with base 2.", r"3x - 2 = 2^4 = 16"),
                WorkedExampleStepDef("Solve the resulting linear equation.", r"3x = 18 \implies x = 6"),
            ],
            common_pitfalls=[
                "Forgetting to check that the argument inside log(...) stays strictly positive.",
                "Splitting log(a + b) into log(a) + log(b) (logs split products, not sums).",
            ],
            sandbox_examples=["log(16, 2)", "log(8) + log(2)"],
        ),
    ),
    "combinatorics_counting": TopicDef(
        id="combinatorics_counting",
        title="Permutations & Combinations",
        branch="discrete",
        tier="Advanced",
        difficulty_weight=6,
        prerequisites=("intro_probability",),
        concept_guide=ConceptGuide(
            intuition=(
                "Counting comes down to one question: does order matter? "
                "Permutations count ordered arrangements; combinations divide out the repeated orderings when only the group matters."
            ),
            rules_latex=[
                r"P(n, r) = \frac{n!}{(n - r)!}, \qquad C(n, r) = \binom{n}{r} = \frac{n!}{r!(n - r)!}",
            ],
            worked_example_problem=r"How many 3-person committees can be chosen from $7$ people?",
            worked_example_steps=[
                WorkedExampleStepDef("Order on a committee does not matter, so use combinations C(7, 3).", r"\binom{7}{3} = \frac{7 \times 6 \times 5}{3 \times 2 \times 1}"),
                WorkedExampleStepDef("Cancel 3*2 = 6 and multiply.", r"7 \times 5 = 35"),
            ],
            common_pitfalls=[
                "Using permutations when order does not matter (or vice versa).",
                "Forgetting that 0! = 1.",
            ],
            sandbox_examples=["binomial(7, 3)", "factorial(6) / factorial(3)"],
        ),
    ),
    "limits_derivatives": TopicDef(
        id="limits_derivatives",
        title="Limits & Differentiation",
        branch="calculus",
        tier="Undergraduate",
        difficulty_weight=7,
        prerequisites=("quadratic_equations", "trig_foundations", "logs_exponentials"),
        concept_guide=ConceptGuide(
            intuition=(
                "A limit captures where a function is heading arbitrarily close to a point; "
                "the derivative measures the exact instantaneous rate of change (tangent slope) at any x."
            ),
            rules_latex=[
                r"\frac{d}{dx}(x^n) = n x^{n-1}, \qquad \frac{d}{dx}(f \cdot g) = f'g + fg'",
                r"\frac{d}{dx} f(g(x)) = f'(g(x))\,g'(x)",
            ],
            worked_example_problem=r"Find $\frac{d}{dx}\left(3x^4 - 5x^2 + 7\right)$.",
            worked_example_steps=[
                WorkedExampleStepDef("Apply the power rule term by term.", r"3(4x^3) - 5(2x) + 0"),
                WorkedExampleStepDef("Simplify coefficients.", r"12x^3 - 10x"),
            ],
            common_pitfalls=[
                "Forgetting the inner derivative g'(x) when applying the chain rule.",
                "Differentiating a constant as 1 instead of 0.",
            ],
            sandbox_examples=["diff(3*x**4 - 5*x**2 + 7, x)", "diff(sin(2*x), x)"],
        ),
    ),
    "integration_series": TopicDef(
        id="integration_series",
        title="Definite Integrals & Series",
        branch="calculus",
        tier="Undergraduate",
        difficulty_weight=8,
        prerequisites=("limits_derivatives",),
        concept_guide=ConceptGuide(
            intuition=(
                "Integration accumulates tiny slices of area under a curve; the Fundamental Theorem of Calculus "
                "connects that signed area directly to the antiderivative evaluated at the endpoints."
            ),
            rules_latex=[
                r"\int_a^b f(x)\,dx = F(b) - F(a) \quad (F' = f)",
                r"\sum_{k=0}^{\infty} ar^k = \frac{a}{1 - r} \quad (|r| < 1)",
            ],
            worked_example_problem=r"Evaluate $\int_1^3 (2x + 1)\,dx$.",
            worked_example_steps=[
                WorkedExampleStepDef("Find an antiderivative F(x).", r"F(x) = x^2 + x"),
                WorkedExampleStepDef("Evaluate F(3) - F(1).", r"(9 + 3) - (1 + 1) = 12 - 2 = 10"),
            ],
            common_pitfalls=[
                "Subtracting F(a) - F(b) in reverse order.",
                "Applying the infinite geometric sum formula when |r| >= 1.",
            ],
            sandbox_examples=["integrate(2*x + 1, (x, 1, 3))", "summation(1/2**k, (k, 0, oo))"],
        ),
    ),
    "linear_algebra_matrices": TopicDef(
        id="linear_algebra_matrices",
        title="Matrices, Determinants & Eigenvalues",
        branch="linear_algebra",
        tier="Undergraduate",
        difficulty_weight=7,
        prerequisites=("systems_of_equations",),
        concept_guide=ConceptGuide(
            intuition=(
                "A matrix represents a linear transformation of space. The determinant tells you how much "
                "area or volume gets scaled (and flips sign when orientation reverses); eigenvalues are the scaling factors along invariant directions."
            ),
            rules_latex=[
                r"\det\begin{pmatrix} a & b \\ c & d \end{pmatrix} = ad - bc",
                r"\det(A - \lambda I) = 0 \implies \lambda^2 - \operatorname{tr}(A)\lambda + \det(A) = 0",
            ],
            worked_example_problem=r"Find the eigenvalues of $A = \begin{pmatrix} 4 & 1 \\ 0 & 7 \end{pmatrix}$.",
            worked_example_steps=[
                WorkedExampleStepDef("Form the characteristic equation det(A - lambda*I) = 0.", r"(4 - \lambda)(7 - \lambda) - 0 = 0"),
                WorkedExampleStepDef("Read off the roots (diagonal entries of a triangular matrix).", r"\lambda = 4,\ 7"),
            ],
            common_pitfalls=[
                "Adding bc instead of subtracting bc in ad - bc.",
                "Forgetting that trace equals the sum of eigenvalues and determinant equals their product.",
            ],
            sandbox_examples=["4*7 - 1*0", "x**2 - 11*x + 28"],
        ),
    ),
    "probability_distributions": TopicDef(
        id="probability_distributions",
        title="Expected Value & Variance",
        branch="discrete",
        tier="Undergraduate",
        difficulty_weight=8,
        prerequisites=("combinatorics_counting", "integration_series"),
        concept_guide=ConceptGuide(
            intuition=(
                "Expected value is the long-run average of a random quantity weighted by probabilities, "
                "while variance measures how widely values spread around that mean."
            ),
            rules_latex=[
                r"\mathbb{E}[X] = \sum_x x\,P(X=x), \qquad \operatorname{Var}(X) = \mathbb{E}[X^2] - (\mathbb{E}[X])^2",
                r"X \sim \operatorname{Binomial}(n, p) \implies \mathbb{E}[X] = np,\ \operatorname{Var}(X) = np(1-p)",
            ],
            worked_example_problem=r"If $X \sim \operatorname{Binomial}(12, \frac{1}{3})$, find $\mathbb{E}[X]$.",
            worked_example_steps=[
                WorkedExampleStepDef("Multiply number of trials n by success probability p.", r"\mathbb{E}[X] = 12 \times \frac{1}{3} = 4"),
            ],
            common_pitfalls=[
                "Computing E[X]^2 instead of E[X^2] - E[X]^2 for variance.",
                "Assuming E[XY] = E[X]E[Y] without independence.",
            ],
            sandbox_examples=["12 * (1/3)", "12 * (1/3) * (2/3)"],
        ),
    ),
    "olympiad_number_theory": TopicDef(
        id="olympiad_number_theory",
        title="Modular Arithmetic & Congruences",
        branch="olympiad",
        tier="Olympiad",
        difficulty_weight=9,
        prerequisites=("combinatorics_counting",),
        concept_guide=ConceptGuide(
            intuition=(
                "Modular arithmetic wraps the integers around a clock of size m, letting us reduce huge "
                "powers and solve divisibility questions cleanly using remainders."
            ),
            rules_latex=[
                r"a \equiv b \pmod m \iff m \mid (a - b)",
                r"\gcd(a, p) = 1,\ p \text{ prime} \implies a^{p-1} \equiv 1 \pmod p",
            ],
            worked_example_problem=r"Find $3^{20} \bmod 7$.",
            worked_example_steps=[
                WorkedExampleStepDef("By Fermat's Little Theorem since 7 is prime and gcd(3, 7)=1:", r"3^6 \equiv 1 \pmod 7"),
                WorkedExampleStepDef("Reduce exponent 20 mod 6: 20 = 3*6 + 2.", r"3^{20} \equiv (3^6)^3 \cdot 3^2 \equiv 9 \equiv 2 \pmod 7"),
            ],
            common_pitfalls=[
                "Reducing the exponent modulo p instead of modulo p - 1 (or phi(m)).",
                "Canceling a common factor inside a congruence without dividing the modulus by gcd.",
            ],
            sandbox_examples=["Mod(3**20, 7)", "igcd(84, 30)"],
        ),
    ),
    "olympiad_inequalities": TopicDef(
        id="olympiad_inequalities",
        title="Olympiad Inequalities & Synthesis",
        branch="olympiad",
        tier="Olympiad",
        difficulty_weight=10,
        prerequisites=("olympiad_number_theory", "integration_series", "linear_algebra_matrices"),
        concept_guide=ConceptGuide(
            intuition=(
                "Classical inequalities like AM-GM and Cauchy-Schwarz bound sums, products, and extrema "
                "without calculus—and equality holds precisely when terms balance."
            ),
            rules_latex=[
                r"\frac{x_1 + \cdots + x_n}{n} \ge \sqrt[n]{x_1 \cdots x_n} \quad (x_i > 0)",
                r"\left(\sum a_i^2\right)\left(\sum b_i^2\right) \ge \left(\sum a_i b_i\right)^2",
            ],
            worked_example_problem=r"For $x > 0$, find the minimum value of $x + \frac{9}{x}$.",
            worked_example_steps=[
                WorkedExampleStepDef("Apply AM-GM to x and 9/x.", r"\frac{x + 9/x}{2} \ge \sqrt{x \cdot \frac{9}{x}} = 3"),
                WorkedExampleStepDef("Multiply by 2; equality holds at x = 3.", r"x + \frac{9}{x} \ge 6"),
            ],
            common_pitfalls=[
                "Applying AM-GM to variables that can be negative.",
                "Claiming a minimum without checking that equality is actually achievable.",
            ],
            sandbox_examples=["x + 9/x", "sqrt(9)"],
        ),
    ),
}
