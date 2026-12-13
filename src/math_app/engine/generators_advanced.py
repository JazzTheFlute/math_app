import math
import random

import sympy as sp

from math_app.engine.question_types import GeneratedQuestion


def _nz(rng: random.Random, low: int, high: int, exclude: set[int] | None = None) -> int:
    blocked = {0} | (exclude or set())
    choices = [v for v in range(low, high + 1) if v not in blocked]
    return rng.choice(choices)


def gen_logs_exponentials(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.45:
        base = rng.choice([2, 3, 5])
        exp = rng.randint(2, 5)
        val = base**exp
        prompt_text = f"Evaluate log base {base} of {val}."
        prompt_latex = rf"\text{{Evaluate: }} \log_{{{base}}}({val})"
        ans = sp.Integer(exp)
        steps = [
            f"Ask: {base}^y = {val}.",
            f"Since {base}^{exp} = {val}, y = {exp}.",
        ]
    elif c < 0.8:
        base = rng.choice([2, 3])
        exp = rng.randint(2, 4)
        rhs = base**exp
        a = rng.randint(2, 5)
        x0 = rng.randint(1, 6)
        b = rhs - a * x0
        prompt_text = f"Solve for x: log base {base} of ({a}*x + {b}) = {exp}".replace("+ -", "- ")
        prompt_latex = rf"\text{{Solve for }} x\text{{: }} \log_{{{base}}}({a}x + ({b})) = {exp}"
        ans = sp.Integer(x0)
        steps = [
            f"Rewrite in exponential form: {a}x + ({b}) = {base}^{exp} = {rhs}.",
            f"Solve linear equation: {a}x = {rhs - b} => x = {x0}.",
        ]
    else:
        base = rng.choice([2, 3, 5])
        x0 = _nz(rng, -3, 5)
        m = rng.randint(2, 4)
        exp = rng.randint(2, 4)
        b = exp - m * x0
        rhs = base**exp
        prompt_text = f"Solve for x: {base}**({m}*x + {b}) = {rhs}".replace("+ -", "- ")
        prompt_latex = rf"\text{{Solve for }} x\text{{: }} {base}^{{{m}x + ({b})}} = {rhs}"
        ans = sp.Integer(x0)
        steps = [
            f"Express {rhs} as {base}^{exp}.",
            f"Equate exponents: {m}x + ({b}) = {exp} => x = {x0}.",
        ]
    return GeneratedQuestion(
        topic_id="logs_exponentials",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="number",
        expected_answer=str(ans),
        expected_latex=sp.latex(ans),
        hint="Convert log_b(A) = y into b^y = A, or match bases on both sides.",
        solution_steps=steps,
    )


def gen_combinatorics_counting(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.45:
        n = rng.randint(5, 9)
        r = rng.randint(2, 4)
        ans = math.comb(n, r)
        prompt_text = f"How many {r}-person committees can be chosen from {n} people?"
        prompt_latex = rf"\text{{Compute }} \binom{{{n}}}{{{r}}}."
        steps = [
            f"Order does not matter, so compute C({n}, {r}) = {n}! / ({r}! * {n - r}!).",
            f"Result = {ans}.",
        ]
    elif c < 0.8:
        n = rng.randint(5, 8)
        r = rng.randint(2, 4)
        ans = math.perm(n, r)
        prompt_text = f"How many ordered sequences of {r} distinct items can be picked from {n} items?"
        prompt_latex = rf"\text{{Compute }} P({n}, {r}) = \frac{{{n}!}}{{({n}-{r})!}}."
        steps = [
            f"Order matters: multiply {n} × {n - 1} × ... ({r} factors).",
            f"Result = {ans}.",
        ]
    else:
        n = rng.randint(4, 7)
        m = rng.randint(4, 6)
        k1 = 2
        k2 = 2
        ans = math.comb(n, k1) * math.comb(m, k2)
        prompt_text = f"From {n} math books and {m} science books, how many ways can you pick {k1} math and {k2} science books?"
        prompt_latex = rf"\text{{Pick }} {k1}\text{{ of }} {n}\text{{ math and }} {k2}\text{{ of }} {m}\text{{ science books.}}"
        steps = [
            f"Choose math books: C({n}, {k1}) = {math.comb(n, k1)}.",
            f"Choose science books: C({m}, {k2}) = {math.comb(m, k2)}.",
            f"Multiply independent choices: {math.comb(n, k1)} × {math.comb(m, k2)} = {ans}.",
        ]
    return GeneratedQuestion(
        topic_id="combinatorics_counting",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="number",
        expected_answer=str(ans),
        expected_latex=str(ans),
        hint="Use C(n, r) when order does not matter and P(n, r) when order matters.",
        solution_steps=steps,
    )


def gen_limits_derivatives(rng: random.Random, c: float) -> GeneratedQuestion:
    x = sp.Symbol("x")
    if c < 0.45:
        a = _nz(rng, -5, 6)
        b = _nz(rng, -6, 6)
        d = rng.randint(-9, 9)
        p = rng.choice([2, 3, 4])
        expr = a * x**p + b * x + d
        deriv = sp.diff(expr, x)
        prompt_text = f"Find d/dx of {sp.sstr(expr)}."
        prompt_latex = rf"\text{{Find }} \frac{{d}}{{dx}}\!\left({sp.latex(expr)}\right)."
        ans_str = sp.sstr(deriv)
        ans_latex = sp.latex(deriv)
        steps = [
            "Apply the power rule d/dx(x^n) = n*x^(n-1) term by term.",
            f"Derivative = {ans_str}.",
        ]
    elif c < 0.72:
        k = rng.randint(2, 5)
        a = _nz(rng, -4, 5)
        fn = rng.choice([sp.sin, sp.cos, sp.exp])
        expr = a * fn(k * x)
        deriv = sp.diff(expr, x)
        prompt_text = f"Differentiate with respect to x: {sp.sstr(expr)}"
        prompt_latex = rf"\text{{Find }} \frac{{d}}{{dx}}\!\left({sp.latex(expr)}\right)."
        ans_str = sp.sstr(deriv)
        ans_latex = sp.latex(deriv)
        steps = [
            f"Apply the chain rule with inner derivative d/dx({k}x) = {k}.",
            f"Result = {ans_str}.",
        ]
    elif c < 0.86 and rng.random() < 0.5:
        k = rng.randint(2, 4)
        fn = rng.choice([sp.sin, sp.exp])
        expr = x * fn(k * x)
        deriv = sp.diff(expr, x)
        prompt_text = f"Using the product rule, find d/dx of {sp.sstr(expr)}."
        prompt_latex = rf"\text{{Find }} \frac{{d}}{{dx}}\!\left({sp.latex(expr)}\right)."
        ans_str = sp.sstr(deriv)
        ans_latex = sp.latex(deriv)
        steps = [
            "Apply product rule (fg)' = f'g + fg' with f(x) = x.",
            f"Derivative = {ans_str}.",
        ]
    elif c >= 0.86 and rng.random() < 0.45:
        k = rng.randint(2, 9)
        m = rng.randint(1, 5)
        ans_val = sp.Rational(k, m)
        prompt_text = f"Evaluate the limit as x -> 0: sin({k}*x) / ({m}*x)"
        prompt_latex = rf"\lim_{{x \to 0}} \frac{{\sin({k}x)}}{{{m}x}}"
        ans_str = sp.sstr(ans_val)
        ans_latex = sp.latex(ans_val)
        steps = [
            f"Use lim_(u -> 0) sin(u)/u = 1 by rewriting ({k}/{m}) * (sin({k}x)/({k}x)).",
            f"Limit = {ans_str}.",
        ]
    else:
        # Removable discontinuity limit (x - r1)(x + r2) / (x - r1) as x -> r1
        r1 = _nz(rng, -5, 5)
        r2 = _nz(rng, -5, 6)
        num = sp.expand((x - r1) * (x - r2))
        den = x - r1
        lim_val = r1 - r2
        prompt_text = f"Evaluate the limit as x -> {r1}: ({sp.sstr(num)}) / ({sp.sstr(den)})"
        prompt_latex = rf"\lim_{{x \to {r1}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"
        ans_str = str(lim_val)
        ans_latex = str(lim_val)
        steps = [
            f"Factor numerator as (x - ({r1}))(x - ({r2})).",
            f"Cancel (x - ({r1})) and substitute x = {r1}: {r1} - ({r2}) = {lim_val}.",
        ]
    return GeneratedQuestion(
        topic_id="limits_derivatives",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="expression",
        expected_answer=ans_str,
        expected_latex=ans_latex,
        hint="Use power/product/chain rules for derivatives, or factor/use sin(u)/u -> 1 for limits.",
        solution_steps=steps,
    )


def gen_integration_series(rng: random.Random, c: float) -> GeneratedQuestion:
    x = sp.Symbol("x")
    if c < 0.65:
        a = rng.randint(1, 4)
        b = _nz(rng, -4, 5)
        low = rng.randint(0, 2)
        high = low + rng.randint(2, 4)
        expr = 3 * a * x**2 + 2 * b * x if c > 0.35 else 2 * a * x + b
        antideriv = sp.integrate(expr, x)
        val = sp.integrate(expr, (x, low, high))
        prompt_text = f"Evaluate the definite integral from x={low} to x={high} of ({sp.sstr(expr)}) dx."
        prompt_latex = rf"\int_{{{low}}}^{{{high}}} \left({sp.latex(expr)}\right)\,dx"
        ans_str = sp.sstr(val)
        ans_latex = sp.latex(val)
        steps = [
            f"Find antiderivative F(x) = {sp.sstr(antideriv)}.",
            f"Compute F({high}) - F({low}) = {ans_str}.",
        ]
    else:
        a = rng.randint(2, 9)
        den = rng.choice([2, 3, 4, 5])
        r = sp.Rational(1, den) * rng.choice([1, -1])
        val = sp.Rational(a, 1) / (1 - r)
        prompt_text = f"Find the infinite geometric series sum with first term a={a} and ratio r={r}."
        prompt_latex = rf"\sum_{{k=0}}^{{\infty}} {a}\left({sp.latex(r)}\right)^k"
        ans_str = sp.sstr(val)
        ans_latex = sp.latex(val)
        steps = [
            f"Since |r| = {abs(r)} < 1, apply S = a / (1 - r).",
            f"S = {a} / (1 - ({r})) = {ans_str}.",
        ]
    return GeneratedQuestion(
        topic_id="integration_series",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="number",
        expected_answer=ans_str,
        expected_latex=ans_latex,
        hint="Evaluate F(b) - F(a) for definite integrals, or a / (1 - r) for convergent geometric series.",
        solution_steps=steps,
    )


def gen_linear_algebra_matrices(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.45:
        a = _nz(rng, -5, 6)
        b = _nz(rng, -5, 6)
        d = _nz(rng, -5, 6)
        e = _nz(rng, -5, 6)
        det = a * e - b * d
        prompt_text = f"Compute the determinant of [[{a}, {b}], [{d}, {e}]]."
        prompt_latex = rf"\det\begin{{pmatrix}} {a} & {b} \\ {d} & {e} \end{{pmatrix}}"
        return GeneratedQuestion(
            topic_id="linear_algebra_matrices",
            seed=0,
            complexity=c,
            prompt_text=prompt_text,
            prompt_latex=prompt_latex,
            answer_type="number",
            expected_answer=str(det),
            expected_latex=str(det),
            hint="For a 2x2 matrix [[a, b], [c, d]], det = a*d - b*c.",
            solution_steps=[
                f"det = ({a})({e}) - ({b})({d}) = {a * e} - ({b * d}) = {det}.",
            ],
        )
    elif c < 0.8:
        l1 = _nz(rng, -6, 7)
        l2 = _nz(rng, -6, 7, exclude={l1})
        off = _nz(rng, -4, 4)
        roots = sorted([l1, l2])
        prompt_text = f"Find the eigenvalues (comma-separated) of [[{l1}, {off}], [0, {l2}]]."
        prompt_latex = rf"\text{{Find the eigenvalues of }} \begin{{pmatrix}} {l1} & {off} \\ 0 & {l2} \end{{pmatrix}}."
        return GeneratedQuestion(
            topic_id="linear_algebra_matrices",
            seed=0,
            complexity=c,
            prompt_text=prompt_text,
            prompt_latex=prompt_latex,
            answer_type="set",
            expected_answer=f"{roots[0]}, {roots[1]}",
            expected_latex=rf"\{{{roots[0]},\ {roots[1]}\}}",
            hint="The eigenvalues of a triangular matrix sit directly on its main diagonal.",
            solution_steps=[
                f"det(A - lambda*I) = ({l1} - lambda)({l2} - lambda) = 0.",
                f"Eigenvalues: {roots[0]}, {roots[1]}.",
            ],
        )
    else:
        # 2x2 matrix with conjugate/clean integer eigenvalues via similarity transform or symmetric/trace-det construction
        l1 = _nz(rng, -5, 6)
        l2 = _nz(rng, -5, 6, exclude={l1})
        # [[l1 + k, k], [-k + ...]] simple integer construct: [[a, b], [c, d]] with trace=l1+l2, det=l1*l2
        # Choose a = l1 + 1, d = l2 - 1 -> ad = (l1+1)(l2-1) = l1*l2 - l1 + l2 - 1 -> bc = ad - l1*l2 = l2 - l1 - 1
        a = l1 + 1
        d = l2 - 1
        bc = d - l1
        if bc == 0:
            a, d, b, f = l1, l2, 0, 0
        else:
            b, f = 1, bc
        roots = sorted([l1, l2])
        tr = a + d
        det = a * d - b * f
        prompt_text = f"Find the eigenvalues (comma-separated) of [[{a}, {b}], [{f}, {d}]]."
        prompt_latex = rf"\text{{Find the eigenvalues of }} \begin{{pmatrix}} {a} & {b} \\ {f} & {d} \end{{pmatrix}}."
        return GeneratedQuestion(
            topic_id="linear_algebra_matrices",
            seed=0,
            complexity=c,
            prompt_text=prompt_text,
            prompt_latex=prompt_latex,
            answer_type="set",
            expected_answer=f"{roots[0]}, {roots[1]}",
            expected_latex=rf"\{{{roots[0]},\ {roots[1]}\}}",
            hint="Solve lambda^2 - tr(A)*lambda + det(A) = 0.",
            solution_steps=[
                f"Trace = {tr}, det = {det}.",
                f"Characteristic equation: lambda^2 - ({tr})*lambda + ({det}) = 0.",
                f"Roots: {roots[0]}, {roots[1]}.",
            ],
        )


def gen_probability_distributions(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.5:
        n = rng.choice([8, 10, 12, 15, 16, 20])
        den = rng.choice([2, 4, 5])
        num = rng.randint(1, den - 1)
        p = sp.Rational(num, den)
        ans = n * p
        prompt_text = f"If X ~ Binomial(n={n}, p={p}), find E[X]."
        prompt_latex = rf"X \sim \operatorname{{Binomial}}\!\left({n},\ {sp.latex(p)}\right).\ \text{{Find }} \mathbb{{E}}[X]."
        steps = [
            f"For Binomial(n, p), E[X] = n * p = {n} * ({p}) = {ans}.",
        ]
    else:
        n = rng.choice([9, 12, 16, 18, 25])
        den = rng.choice([3, 4, 5])
        num = rng.randint(1, den - 1)
        p = sp.Rational(num, den)
        ans = n * p * (1 - p)
        prompt_text = f"If X ~ Binomial(n={n}, p={p}), find Var(X)."
        prompt_latex = rf"X \sim \operatorname{{Binomial}}\!\left({n},\ {sp.latex(p)}\right).\ \text{{Find }} \operatorname{{Var}}(X)."
        steps = [
            f"For Binomial(n, p), Var(X) = n * p * (1 - p).",
            f"Var(X) = {n} * ({p}) * ({1 - p}) = {ans}.",
        ]
    return GeneratedQuestion(
        topic_id="probability_distributions",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="number",
        expected_answer=sp.sstr(ans),
        expected_latex=sp.latex(ans),
        hint="For X ~ Binomial(n, p), E[X] = np and Var(X) = np(1 - p).",
        solution_steps=steps,
    )


def gen_olympiad_number_theory(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.35:
        p = rng.choice([5, 7, 11, 13])
        base = rng.randint(2, p - 1)
        exp = rng.randint(15, 40)
        rem = pow(base, exp, p)
        prompt_text = f"Find the remainder when {base}^{exp} is divided by {p} (in 0..{p - 1})."
        prompt_latex = rf"\text{{Find }} {base}^{{{exp}}} \bmod {p}."
        steps = [
            f"By Fermat's Little Theorem, {base}^{p - 1} ≡ 1 (mod {p}).",
            f"Reduce exponent {exp} mod {p - 1}: {exp} = ({exp // (p - 1)})({p - 1}) + {exp % (p - 1)}.",
            f"Compute {base}^{exp % (p - 1)} mod {p} = {rem}.",
        ]
    elif c < 0.65 and rng.random() < 0.5:
        n = rng.choice([30, 50, 75, 100, 125, 130])
        zeros = n // 5 + n // 25 + n // 125
        rem = zeros
        prompt_text = f"How many trailing zeros does {n}! end with in base 10?"
        prompt_latex = rf"\text{{Find the number of trailing zeros in }} {n}!."
        steps = [
            f"Count factors of 5 using Legendre's formula: floor({n}/5) + floor({n}/25) + floor({n}/125).",
            f"{n // 5} + {n // 25} + {n // 125} = {zeros}.",
        ]
    elif c >= 0.7 and rng.random() < 0.5:
        m1, m2 = rng.choice([(3, 5), (4, 7), (5, 7)])
        x0 = rng.randint(1, m1 * m2 - 1)
        a, b = x0 % m1, x0 % m2
        rem = x0
        prompt_text = f"Find the smallest non-negative integer x such that x ≡ {a} (mod {m1}) and x ≡ {b} (mod {m2})."
        prompt_latex = rf"\text{{Solve }} \begin{{cases}} x \equiv {a} \pmod{{{m1}}} \\ x \equiv {b} \pmod{{{m2}}} \end{{cases}}\ (0 \le x < {m1 * m2})."
        steps = [
            f"Check values congruent to {b} (mod {m2}) until one leaves remainder {a} mod {m1}.",
            f"Smallest solution in 0..{m1 * m2 - 1} is x = {x0}.",
        ]
    else:
        p = rng.choice([7, 11, 13, 17])
        a = rng.randint(2, p - 1)
        x0 = rng.randint(1, p - 1)
        b = (a * x0) % p
        rem = x0
        prompt_text = f"Find the least positive integer x in 0..{p - 1} satisfying {a}x ≡ {b} (mod {p})."
        prompt_latex = rf"\text{{Solve for }} x \in \{{0,\dots,{p - 1}\}}\text{{: }} {a}x \equiv {b} \pmod{{{p}}}."
        steps = [
            f"Find the modular inverse of {a} modulo {p} or test small multiples.",
            f"Check: {a} × {x0} = {a * x0} ≡ {b} (mod {p}), so x = {x0}.",
        ]
    return GeneratedQuestion(
        topic_id="olympiad_number_theory",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="number",
        expected_answer=str(rem),
        expected_latex=str(rem),
        hint="Use Fermat's Little Theorem, Legendre's p-adic valuation, or Chinese Remainder Theorem.",
        solution_steps=steps,
    )


def gen_olympiad_inequalities(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.4:
        k = rng.choice([4, 9, 16, 25, 36])
        sq = int(math.isqrt(k))
        ans = 2 * sq
        prompt_text = f"For x > 0, find the minimum value of x + {k}/x."
        prompt_latex = rf"\text{{For }} x > 0\text{{, find the minimum value of }} x + \frac{{{k}}}{{x}}."
        steps = [
            f"By AM-GM, (x + {k}/x) / 2 >= sqrt(x * {k}/x) = sqrt({k}) = {sq}.",
            f"Multiply by 2: minimum is {ans}, achieved at x = {sq}.",
        ]
    elif c < 0.72 and rng.random() < 0.5:
        t = rng.choice([2, 3, 4])
        k = t**3
        ans = 3 * t
        prompt_text = f"For x, y > 0, find the minimum value of x + y + {k}/(x*y)."
        prompt_latex = rf"\text{{For }} x, y > 0\text{{, find }} \min \left(x + y + \frac{{{k}}}{{xy}}\right)."
        steps = [
            f"By 3-variable AM-GM: (x + y + {k}/(xy))/3 >= (x * y * {k}/(xy))^(1/3) = {k}^(1/3) = {t}.",
            f"Minimum is 3 × {t} = {ans}, achieved at x = y = {t}.",
        ]
    elif c >= 0.72 and rng.random() < 0.5:
        a = rng.randint(2, 5)
        b = rng.randint(2, 5)
        s = rng.choice([2, 3, 4])
        # Titu's Lemma: a^2/x + b^2/y >= (a + b)^2 / (x + y), choose x+y = (a+b)/k or s | (a+b)^2
        total_sum = a + b
        ans = a + b
        prompt_text = f"For x, y > 0 with x + y = {total_sum}, find the minimum of {a**2}/x + {b**2}/y."
        prompt_latex = rf"\text{{If }} x, y > 0\text{{ and }} x + y = {total_sum}\text{{, find }} \min \left(\frac{{{a**2}}}{{x}} + \frac{{{b**2}}}{{y}}\right)."
        steps = [
            f"By Titu's Lemma (Cauchy-Schwarz in Engel form): {a**2}/x + {b**2}/y >= ({a} + {b})^2 / (x + y).",
            f"Substitute x + y = {total_sum}: {total_sum**2} / {total_sum} = {ans} (at x={a}, y={b}).",
        ]
    else:
        a = rng.randint(2, 5)
        b = rng.randint(2, 5)
        r2 = rng.randint(2, 6)
        ans = (a**2 + b**2) * r2
        prompt_text = f"If x^2 + y^2 = {r2}, find the maximum possible value of ({a}x + {b}y)^2."
        prompt_latex = rf"\text{{Given }} x^2 + y^2 = {r2}\text{{, find }} \max ({a}x + {b}y)^2."
        steps = [
            f"By Cauchy-Schwarz: ({a}x + {b}y)^2 <= ({a}^2 + {b}^2)(x^2 + y^2).",
            f"Substitute values: ({a**2 + b**2}) × {r2} = {ans}.",
        ]
    return GeneratedQuestion(
        topic_id="olympiad_inequalities",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="number",
        expected_answer=str(ans),
        expected_latex=str(ans),
        hint="Look for AM-GM (2 or 3 terms), Titu's Lemma, or Cauchy-Schwarz on dot-product squares.",
        solution_steps=steps,
    )


ADVANCED_GENERATORS = {
    "logs_exponentials": gen_logs_exponentials,
    "combinatorics_counting": gen_combinatorics_counting,
    "limits_derivatives": gen_limits_derivatives,
    "integration_series": gen_integration_series,
    "linear_algebra_matrices": gen_linear_algebra_matrices,
    "probability_distributions": gen_probability_distributions,
    "olympiad_number_theory": gen_olympiad_number_theory,
    "olympiad_inequalities": gen_olympiad_inequalities,
}
