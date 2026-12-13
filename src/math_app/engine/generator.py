import random

import sympy as sp

from math_app.curriculum.topics import get_topic
from math_app.engine.generators_advanced import ADVANCED_GENERATORS
from math_app.engine.question_types import GeneratedQuestion


def _nz(rng: random.Random, low: int, high: int, exclude: set[int] | None = None) -> int:
    blocked = {0} | (exclude or set())
    choices = [v for v in range(low, high + 1) if v not in blocked]
    return rng.choice(choices)


def _gen_arithmetic_ops(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.35:
        a = rng.randint(2, 12)
        b = rng.randint(2, 9)
        d = rng.randint(2, 9)
        expr_str = f"{a} + {b} * {d}"
        expr_latex = rf"{a} + {b} \times {d}"
        val = a + b * d
        steps = [
            f"Multiply first: {b} × {d} = {b * d}.",
            f"Add: {a} + {b * d} = {val}.",
        ]
    elif c < 0.7:
        a = rng.randint(5, 18)
        b = _nz(rng, -6, 6)
        d = rng.randint(2, 8)
        e = rng.randint(1, 9)
        expr_str = f"{a} - ({b}) * ({d} - {e})"
        expr_latex = rf"{a} - ({b}) \times ({d} - {e})"
        inner = d - e
        prod = b * inner
        val = a - prod
        steps = [
            f"Evaluate parentheses: {d} - {e} = {inner}.",
            f"Multiply: ({b}) × ({inner}) = {prod}.",
            f"Subtract: {a} - ({prod}) = {val}.",
        ]
    else:
        a = _nz(rng, -8, 12)
        b = rng.randint(2, 5)
        d = rng.randint(2, 4)
        e = rng.randint(1, 6)
        f = rng.randint(2, 5)
        expr_str = f"({a} + {b} * {d}) - {e}**2 + {f}"
        expr_latex = rf"({a} + {b} \times {d}) - {e}^2 + {f}"
        paren = a + b * d
        sq = e**2
        val = paren - sq + f
        steps = [
            f"Inside parentheses: {a} + {b * d} = {paren}.",
            f"Exponent: {e}^2 = {sq}.",
            f"Combine left to right: {paren} - {sq} + {f} = {val}.",
        ]
    return GeneratedQuestion(
        topic_id="arithmetic_ops",
        seed=0,
        complexity=c,
        prompt_text=f"Evaluate: {expr_str}",
        prompt_latex=rf"\text{{Evaluate: }} {expr_latex}",
        answer_type="number",
        expected_answer=str(val),
        expected_latex=str(val),
        hint="Follow PEMDAS/BEDMAS: parentheses, exponents, multiplication/division left-to-right, then addition/subtraction.",
        solution_steps=steps,
    )


def _gen_fractions_ratios(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.4:
        d1 = rng.choice([2, 3, 4, 5, 6])
        d2 = rng.choice([2, 3, 4, 5, 6])
        n1 = rng.randint(1, d1 - 1)
        n2 = rng.randint(1, d2 - 1)
        r1, r2 = sp.Rational(n1, d1), sp.Rational(n2, d2)
        ans = r1 + r2
        prompt_text = f"Simplify: {n1}/{d1} + {n2}/{d2}"
        prompt_latex = rf"\text{{Simplify: }} \frac{{{n1}}}{{{d1}}} + \frac{{{n2}}}{{{d2}}}"
        steps = [
            f"Convert to a common denominator and add numerators.",
            f"Reduced exact fraction: {ans}.",
        ]
    elif c < 0.7:
        d1 = rng.choice([3, 4, 5, 6, 8])
        d2 = rng.choice([3, 4, 5, 6, 9])
        n1 = rng.randint(1, d1 + 2)
        n2 = rng.randint(1, d2 + 2)
        r1, r2 = sp.Rational(n1, d1), sp.Rational(n2, d2)
        ans = r1 - r2
        prompt_text = f"Simplify: {n1}/{d1} - {n2}/{d2}"
        prompt_latex = rf"\text{{Simplify: }} \frac{{{n1}}}{{{d1}}} - \frac{{{n2}}}{{{d2}}}"
        steps = [
            "Rewrite both fractions with a common denominator.",
            f"Subtract numerators and reduce: {ans}.",
        ]
    elif c < 0.85 and rng.random() < 0.5:
        pct = rng.choice([15, 20, 25, 30, 40, 60, 75])
        base = rng.choice([40, 60, 80, 120, 160, 200])
        ans = sp.Rational(pct, 100) * base
        prompt_text = f"What is {pct}% of {base}?"
        prompt_latex = rf"\text{{Compute }} {pct}\%\text{{ of }} {base}."
        steps = [
            f"Convert {pct}% to {sp.Rational(pct, 100)}.",
            f"Multiply: {sp.Rational(pct, 100)} × {base} = {ans}.",
        ]
    else:
        d1 = rng.choice([3, 4, 5, 6, 7, 8])
        d2 = rng.choice([2, 3, 5, 7, 9])
        n1 = rng.randint(2, 9)
        n2 = rng.randint(2, 9)
        r1, r2 = sp.Rational(n1, d1), sp.Rational(n2, d2)
        ans = r1 / r2
        prompt_text = f"Simplify: ({n1}/{d1}) / ({n2}/{d2})"
        prompt_latex = rf"\text{{Simplify: }} \frac{{{n1}}}{{{d1}}} \div \frac{{{n2}}}{{{d2}}}"
        steps = [
            rf"Multiply by the reciprocal: ({n1}/{d1}) * ({d2}/{n2}).",
            f"Cancel common factors and reduce: {ans}.",
        ]
    return GeneratedQuestion(
        topic_id="fractions_ratios",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="number",
        expected_answer=str(ans),
        expected_latex=sp.latex(ans),
        hint="Find a common denominator for addition/subtraction, or multiply by the reciprocal for division.",
        solution_steps=steps,
    )


def _gen_exponents_roots(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.4:
        base = rng.randint(2, 5)
        e1 = rng.randint(2, 5)
        e2 = rng.randint(1, 4)
        e3 = rng.randint(1, e1 + e2 - 1)
        ans = base ** (e1 + e2 - e3)
        prompt_text = f"Evaluate: ({base}**{e1} * {base}**{e2}) / {base}**{e3}"
        prompt_latex = rf"\text{{Evaluate: }} \frac{{{base}^{{{e1}}} \cdot {base}^{{{e2}}}}}{{{base}^{{{e3}}}}}"
        steps = [
            f"Combine numerator exponents: {base}^({e1}+{e2}) = {base}^{e1 + e2}.",
            f"Subtract denominator exponent: {base}^({e1 + e2}-{e3}) = {base}^{e1 + e2 - e3} = {ans}.",
        ]
        ans_latex = str(ans)
        ans_str = str(ans)
    elif c < 0.72:
        k = rng.randint(2, 6)
        sf = rng.choice([2, 3, 5, 6, 7])
        radicand = (k**2) * sf
        expr = sp.sqrt(radicand)
        prompt_text = f"Simplify sqrt({radicand}) in exact radical form."
        prompt_latex = rf"\text{{Simplify }} \sqrt{{{radicand}}} \text{{ in exact form.}}"
        ans_str = str(expr)
        ans_latex = sp.latex(expr)
        steps = [
            f"Factor out the largest perfect square: {radicand} = {k**2} × {sf}.",
            rf"Take the square root of {k**2}: {k}*sqrt({sf}).",
        ]
    elif c < 0.88 and rng.random() < 0.5:
        root_base, root_deg, power_num = rng.choice([(8, 3, 2), (16, 4, 3), (27, 3, 2), (9, 2, 3), (25, 2, 3)])
        root_val = round(root_base ** (1 / root_deg))
        ans = root_val**power_num
        prompt_text = f"Evaluate exact value: {root_base}**({power_num}/{root_deg})"
        prompt_latex = rf"\text{{Evaluate: }} {root_base}^{{\frac{{{power_num}}}{{{root_deg}}}}}"
        ans_str = str(ans)
        ans_latex = str(ans)
        steps = [
            f"Take the {root_deg}-th root first: {root_base}^(1/{root_deg}) = {root_val}.",
            f"Raise to the {power_num}-th power: {root_val}^{power_num} = {ans}.",
        ]
    else:
        a = rng.randint(2, 4)
        m = rng.randint(2, 4)
        n = rng.randint(2, 3)
        p = rng.randint(1, m * n - 1)
        ans = a ** (m * n - p)
        prompt_text = f"Evaluate: ({a}**{m})**{n} / {a}**{p}"
        prompt_latex = rf"\text{{Evaluate: }} \frac{{({a}^{{{m}}})^{{{n}}}}}{{{a}^{{{p}}}}}"
        ans_str = str(ans)
        ans_latex = str(ans)
        steps = [
            f"Multiply exponents in the power of a power: {a}^({m}×{n}) = {a}^{m * n}.",
            f"Subtract denominator exponent: {a}^({m * n}-{p}) = {ans}.",
        ]
    return GeneratedQuestion(
        topic_id="exponents_roots",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="expression",
        expected_answer=ans_str,
        expected_latex=ans_latex,
        hint="Use a^m * a^n = a^(m+n), (a^m)^n = a^(mn), and factor perfect squares out of radicals.",
        solution_steps=steps,
    )


def _gen_linear_equations(rng: random.Random, c: float) -> GeneratedQuestion:
    x = sp.Symbol("x")
    if c < 0.4:
        x0 = _nz(rng, -8, 10)
        a = rng.randint(2, 7)
        b = _nz(rng, -12, 12)
        rhs = a * x0 + b
        lhs = a * x + b
        prompt_text = f"Solve for x: {sp.sstr(lhs)} = {rhs}"
        prompt_latex = rf"\text{{Solve for }} x\text{{: }} {sp.latex(lhs)} = {rhs}"
        ans = sp.Integer(x0)
        steps = [
            f"Isolate {a}x by subtracting {b} from both sides: {a}x = {rhs - b}.",
            f"Divide both sides by {a}: x = {x0}.",
        ]
    elif c < 0.75:
        x0 = _nz(rng, -7, 9)
        a = _nz(rng, -6, 8)
        d = _nz(rng, -6, 8, exclude={a})
        b = _nz(rng, -10, 10)
        e = a * x0 + b - d * x0
        lhs = a * x + b
        rhs = d * x + e
        prompt_text = f"Solve for x: {a}x + ({b}) = {d}x + ({e})".replace("+ (-", "- (")
        prompt_latex = rf"\text{{Solve for }} x\text{{: }} {sp.latex(lhs)} = {sp.latex(rhs)}"
        ans = sp.Integer(x0)
        steps = [
            f"Collect x terms on one side: ({a - d})x = {e - b}.",
            f"Divide by {a - d}: x = {x0}.",
        ]
    else:
        num = _nz(rng, -5, 7)
        den = rng.choice([2, 3, 4, 5])
        ans = sp.Rational(num, den)
        a = rng.randint(2, 6)
        b = _nz(rng, -6, 6)
        k = rng.randint(2, 4)
        # k*(a*x + b) = c_rhs
        c_rhs = sp.simplify(k * (a * ans + b))
        lhs = k * (a * x + b)
        prompt_text = f"Solve for x: {k}({a}x + {b}) = {c_rhs}"
        prompt_latex = rf"\text{{Solve for }} x\text{{: }} {k}({sp.latex(a * x + b)}) = {sp.latex(c_rhs)}"
        steps = [
            f"Distribute {k} (or divide both sides by {k}): {a * k}x + {b * k} = {c_rhs}.",
            f"Isolate x and simplify fraction: x = {ans}.",
        ]
    return GeneratedQuestion(
        topic_id="linear_equations",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="number",
        expected_answer=str(ans),
        expected_latex=sp.latex(ans),
        hint="Collect variable terms on one side and constant terms on the other, then divide by the coefficient of x.",
        solution_steps=steps,
    )


def _gen_linear_inequalities(rng: random.Random, c: float) -> GeneratedQuestion:
    x = sp.Symbol("x")
    boundary = _nz(rng, -8, 8)
    op_choice = rng.choice(["<", "<=", ">", ">="])
    if c < 0.45:
        a = rng.randint(2, 6)
        b = _nz(rng, -10, 10)
        rhs = a * boundary + b
        lhs_expr = a * x + b
        expected_op = op_choice
        steps = [
            f"Subtract {b} from both sides: {a}x {op_choice} {rhs - b}.",
            f"Divide by positive {a} (direction stays the same): x {expected_op} {boundary}.",
        ]
    else:
        # Negative coefficient forces inequality flip!
        a = -rng.randint(2, 6)
        b = _nz(rng, -12, 12)
        rhs = a * boundary + b
        lhs_expr = a * x + b
        flip = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
        expected_op = flip[op_choice]
        steps = [
            f"Subtract {b} from both sides: {a}x {op_choice} {rhs - b}.",
            f"Divide by negative {a} and FLIP the inequality sign: x {expected_op} {boundary}.",
        ]

    expected_str = f"x {expected_op} {boundary}"
    latex_op = {"<": "<", "<=": r"\le", ">": ">", ">=": r"\ge"}
    return GeneratedQuestion(
        topic_id="linear_inequalities",
        seed=0,
        complexity=c,
        prompt_text=f"Solve for x (write an inequality like x > 2 or x <= -3): {sp.sstr(lhs_expr)} {op_choice} {rhs}",
        prompt_latex=rf"\text{{Solve for }} x\text{{: }} {sp.latex(lhs_expr)} {latex_op[op_choice]} {rhs}",
        answer_type="inequality",
        expected_answer=expected_str,
        expected_latex=rf"x {latex_op[expected_op]} {boundary}",
        hint="Isolate x just like a linear equation, and remember to flip the inequality sign if you multiply or divide by a negative number.",
        solution_steps=steps,
    )


def _gen_systems_of_equations(rng: random.Random, c: float) -> GeneratedQuestion:
    x, y = sp.symbols("x y")
    x0 = _nz(rng, -5, 6)
    y0 = _nz(rng, -5, 6)
    if c < 0.45:
        a1, b1 = 1, 1
        a2, b2 = 1, -1
        if rng.random() < 0.5:
            a1 = rng.randint(2, 4)
    else:
        while True:
            a1 = _nz(rng, -4, 5)
            b1 = _nz(rng, -4, 5)
            a2 = _nz(rng, -4, 5)
            b2 = _nz(rng, -4, 5)
            if a1 * b2 - a2 * b1 != 0:
                break
    c1 = a1 * x0 + b1 * y0
    c2 = a2 * x0 + b2 * y0
    eq1 = a1 * x + b1 * y
    eq2 = a2 * x + b2 * y
    return GeneratedQuestion(
        topic_id="systems_of_equations",
        seed=0,
        complexity=c,
        prompt_text=f"Solve the system for (x, y): {sp.sstr(eq1)} = {c1} and {sp.sstr(eq2)} = {c2}",
        prompt_latex=rf"\text{{Solve for }} (x, y)\text{{: }} \begin{{cases}} {sp.latex(eq1)} = {c1} \\ {sp.latex(eq2)} = {c2} \end{{cases}}",
        answer_type="tuple",
        expected_answer=f"({x0}, {y0})",
        expected_latex=rf"({x0},\ {y0})",
        hint="Scale one or both equations so adding or subtracting eliminates one variable, then back-substitute.",
        solution_steps=[
            f"Eliminate one variable between {sp.sstr(eq1)} = {c1} and {sp.sstr(eq2)} = {c2}.",
            f"Solve to get x = {x0}, then substitute back to obtain y = {y0}.",
            f"Solution pair: ({x0}, {y0}).",
        ],
    )


def _gen_polynomial_factoring(rng: random.Random, c: float) -> GeneratedQuestion:
    x = sp.Symbol("x")
    if c < 0.45:
        r1 = _nz(rng, -7, 7)
        r2 = _nz(rng, -7, 7)
        factored = (x - r1) * (x - r2)
    elif c < 0.75:
        # Difference of squares or monic with larger terms
        if rng.random() < 0.4:
            a = rng.randint(2, 5)
            b = rng.randint(1, 9)
            factored = (a * x - b) * (a * x + b)
        else:
            r1 = _nz(rng, -9, 9)
            r2 = _nz(rng, -9, 9)
            factored = (x - r1) * (x - r2)
    else:
        a = rng.choice([2, 3])
        r1 = _nz(rng, -5, 5)
        r2 = _nz(rng, -5, 5)
        factored = (a * x - r1) * (x - r2)

    expanded = sp.expand(factored)
    return GeneratedQuestion(
        topic_id="polynomial_factoring",
        seed=0,
        complexity=c,
        prompt_text=f"Factor completely: {sp.sstr(expanded)}",
        prompt_latex=rf"\text{{Factor: }} {sp.latex(expanded)}",
        answer_type="factored_expression",
        expected_answer=sp.sstr(factored),
        expected_latex=sp.latex(factored),
        hint="Look for two binomials whose outer/inner products sum to the middle term and constants multiply to the constant term.",
        solution_steps=[
            f"Start from {sp.sstr(expanded)}.",
            f"Split into binomial factors: {sp.sstr(factored)}.",
        ],
    )


def _gen_quadratic_equations(rng: random.Random, c: float) -> GeneratedQuestion:
    x = sp.Symbol("x")
    if c < 0.5:
        r1 = _nz(rng, -7, 7)
        r2 = _nz(rng, -7, 7, exclude={r1})
        poly = sp.expand((x - r1) * (x - r2))
        roots = sorted([r1, r2])
        expected_str = f"{roots[0]}, {roots[1]}"
        expected_latex = rf"\{{{roots[0]},\ {roots[1]}\}}"
        steps = [
            f"Factor as (x - ({r1}))(x - ({r2})) = 0.",
            f"Set each factor to zero: x = {roots[0]} or x = {roots[1]}.",
        ]
    else:
        a = rng.choice([2, 3])
        p = _nz(rng, -5, 5)
        q = _nz(rng, -5, 5)
        r1 = sp.Rational(p, a)
        r2 = sp.Integer(q)
        while r1 == r2:
            p = _nz(rng, -5, 5)
            r1 = sp.Rational(p, a)
        poly = sp.expand((a * x - p) * (x - q))
        roots_sorted = sorted([r1, r2], key=float)
        expected_str = f"{roots_sorted[0]}, {roots_sorted[1]}"
        expected_latex = rf"\{{{sp.latex(roots_sorted[0])},\ {sp.latex(roots_sorted[1])}\}}"
        steps = [
            f"Factor or apply the quadratic formula to {sp.sstr(poly)} = 0.",
            f"Roots: x = {roots_sorted[0]} and x = {roots_sorted[1]}.",
        ]

    return GeneratedQuestion(
        topic_id="quadratic_equations",
        seed=0,
        complexity=c,
        prompt_text=f"Find all real solutions for x (comma-separated): {sp.sstr(poly)} = 0",
        prompt_latex=rf"\text{{Solve for }} x\text{{: }} {sp.latex(poly)} = 0",
        answer_type="set",
        expected_answer=expected_str,
        expected_latex=expected_latex,
        hint="Factor the quadratic or use the quadratic formula x = (-b ± sqrt(b^2 - 4ac)) / (2a).",
        solution_steps=steps,
    )


def _gen_coordinate_geometry(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.4:
        x1 = rng.randint(-5, 5)
        y1 = rng.randint(-5, 5)
        dx = _nz(rng, -6, 6)
        dy = _nz(rng, -10, 10)
        x2, y2 = x1 + dx, y1 + dy
        ans = sp.Rational(dy, dx)
        prompt_text = f"Find the slope of the line passing through ({x1}, {y1}) and ({x2}, {y2})."
        prompt_latex = rf"\text{{Find the slope between }} ({x1}, {y1}) \text{{ and }} ({x2}, {y2})."
        steps = [
            f"Use m = (y2 - y1) / (x2 - x1) = ({y2} - {y1}) / ({x2} - {x1}) = {dy} / {dx}.",
            f"Simplify: {ans}.",
        ]
        ans_type = "number"
        ans_str = str(ans)
        ans_latex = sp.latex(ans)
    elif c < 0.7:
        x1 = rng.randint(-6, 6)
        y1 = rng.randint(-6, 6)
        x2 = rng.randint(-6, 6)
        y2 = rng.randint(-6, 6)
        mx = sp.Rational(x1 + x2, 2)
        my = sp.Rational(y1 + y2, 2)
        ans_str = f"({mx}, {my})"
        ans_latex = rf"\left({sp.latex(mx)},\ {sp.latex(my)}\right)"
        prompt_text = f"Find the midpoint (x, y) between ({x1}, {y1}) and ({x2}, {y2})."
        prompt_latex = rf"\text{{Find the midpoint between }} ({x1}, {y1}) \text{{ and }} ({x2}, {y2})."
        steps = [
            f"Average x-coordinates: ({x1} + {x2}) / 2 = {mx}.",
            f"Average y-coordinates: ({y1} + {y2}) / 2 = {my}.",
        ]
        ans_type = "tuple"
    else:
        x1 = rng.randint(-4, 4)
        y1 = rng.randint(-4, 4)
        dx = rng.randint(1, 6)
        dy = rng.randint(1, 6)
        x2, y2 = x1 + dx, y1 + dy
        ans = sp.sqrt(dx**2 + dy**2)
        prompt_text = f"Find the exact distance between ({x1}, {y1}) and ({x2}, {y2})."
        prompt_latex = rf"\text{{Find the distance between }} ({x1}, {y1}) \text{{ and }} ({x2}, {y2})."
        steps = [
            f"Compute dx = {dx}, dy = {dy}.",
            f"Distance = sqrt({dx}^2 + {dy}^2) = sqrt({dx**2 + dy**2}) = {ans}.",
        ]
        ans_type = "expression"
        ans_str = str(ans)
        ans_latex = sp.latex(ans)
    return GeneratedQuestion(
        topic_id="coordinate_geometry",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type=ans_type,
        expected_answer=ans_str,
        expected_latex=ans_latex,
        hint="Slope is (y2-y1)/(x2-x1), midpoint is ((x1+x2)/2, (y1+y2)/2), distance is sqrt(dx^2 + dy^2).",
        solution_steps=steps,
    )


def _gen_pythagorean_triangles(rng: random.Random, c: float) -> GeneratedQuestion:
    triples = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25)]
    if c < 0.45:
        a, b, hyp = rng.choice(triples)
        scale = rng.choice([1, 2])
        a, b, hyp = a * scale, b * scale, hyp * scale
        ans = sp.Integer(hyp)
        prompt_text = f"A right triangle has legs {a} and {b}. Find the hypotenuse."
        prompt_latex = rf"\text{{Right triangle legs }} a = {a},\ b = {b}\text{{. Find hypotenuse }} c."
        steps = [
            f"c^2 = {a}^2 + {b}^2 = {a**2 + b**2}.",
            f"c = sqrt({a**2 + b**2}) = {hyp}.",
        ]
    elif c < 0.75:
        a, b, hyp = rng.choice(triples)
        scale = rng.choice([1, 2])
        a, b, hyp = a * scale, b * scale, hyp * scale
        ans = sp.Integer(a)
        prompt_text = f"A right triangle has hypotenuse {hyp} and one leg {b}. Find the other leg."
        prompt_latex = rf"\text{{Right triangle hypotenuse }} c = {hyp}\text{{ and leg }} b = {b}\text{{. Find leg }} a."
        steps = [
            f"a^2 = c^2 - b^2 = {hyp}^2 - {b}^2 = {hyp**2 - b**2}.",
            f"a = sqrt({hyp**2 - b**2}) = {a}.",
        ]
    else:
        a = rng.randint(2, 7)
        b = rng.randint(2, 7)
        ans = sp.sqrt(a**2 + b**2)
        prompt_text = f"A right triangle has legs {a} and {b}. Find the exact hypotenuse."
        prompt_latex = rf"\text{{Right triangle legs }} a = {a},\ b = {b}\text{{. Find exact hypotenuse }} c."
        steps = [
            f"c^2 = {a}^2 + {b}^2 = {a**2 + b**2}.",
            f"c = sqrt({a**2 + b**2}) = {ans}.",
        ]
    return GeneratedQuestion(
        topic_id="pythagorean_triangles",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="expression",
        expected_answer=str(ans),
        expected_latex=sp.latex(ans),
        hint="Apply a^2 + b^2 = c^2, where c is always the hypotenuse opposite the 90-degree angle.",
        solution_steps=steps,
    )


def _gen_intro_probability(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.5:
        red = rng.randint(2, 8)
        blue = rng.randint(2, 8)
        green = rng.randint(1, 5)
        total = red + blue + green
        target = rng.choice([("red", red), ("blue", blue), ("not green", red + blue)])
        ans = sp.Rational(target[1], total)
        prompt_text = f"A bag contains {red} red, {blue} blue, and {green} green marbles. What is P({target[0]}) as a fraction?"
        prompt_latex = rf"\text{{Bag: }} {red}\text{{ red, }} {blue}\text{{ blue, }} {green}\text{{ green. Find }} P(\text{{{target[0]}}})\text{{.}}"
        steps = [
            f"Total marbles = {red} + {blue} + {green} = {total}.",
            f"Favorable = {target[1]}, so P = {target[1]}/{total} = {ans}.",
        ]
    else:
        # Two fair 6-sided dice or complementary probability
        threshold = rng.choice([4, 5, 9, 10, 11])
        pairs = [(i, j) for i in range(1, 7) for j in range(1, 7)]
        if threshold <= 5:
            fav = sum(1 for i, j in pairs if i + j <= threshold)
            cond_text = f"at most {threshold}"
            cond_latex = rf"\text{{sum}} \le {threshold}"
        else:
            fav = sum(1 for i, j in pairs if i + j >= threshold)
            cond_text = f"at least {threshold}"
            cond_latex = rf"\text{{sum}} \ge {threshold}"
        ans = sp.Rational(fav, 36)
        prompt_text = f"Two fair 6-sided dice are rolled. What is the probability the sum is {cond_text}?"
        prompt_latex = rf"\text{{Two fair 6-sided dice: find }} P({cond_latex})\text{{.}}"
        steps = [
            f"There are 6 × 6 = 36 equally likely outcomes.",
            f"{fav} outcomes satisfy the condition, giving {fav}/36 = {ans}.",
        ]
    return GeneratedQuestion(
        topic_id="intro_probability",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="number",
        expected_answer=str(ans),
        expected_latex=sp.latex(ans),
        hint="Divide the number of favorable outcomes by the total number of equally likely outcomes, and reduce.",
        solution_steps=steps,
    )


def _gen_trig_foundations(rng: random.Random, c: float) -> GeneratedQuestion:
    if c < 0.45:
        triples = [(3, 4, 5), (5, 12, 13), (8, 15, 17)]
        opp, adj, hyp = rng.choice(triples)
        fn = rng.choice(["sin", "cos", "tan"])
        if fn == "sin":
            ans = sp.Rational(opp, hyp)
            rule = "Opp / Hyp"
        elif fn == "cos":
            ans = sp.Rational(adj, hyp)
            rule = "Adj / Hyp"
        else:
            ans = sp.Rational(opp, adj)
            rule = "Opp / Adj"
        prompt_text = f"In a right triangle with opposite={opp}, adjacent={adj}, and hypotenuse={hyp}, find {fn}(theta)."
        prompt_latex = rf"\text{{Right triangle: Opp}}={opp},\ \text{{Adj}}={adj},\ \text{{Hyp}}={hyp}\text{{. Find }} \{fn}\theta."
        steps = [
            f"Use {fn}(theta) = {rule}.",
            f"Substitute side lengths: {ans}.",
        ]
    elif c > 0.78 and rng.random() < 0.5:
        opp, adj, hyp = rng.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17)])
        sin_val = sp.Rational(opp, hyp)
        ans = sp.Rational(adj, hyp)
        prompt_text = f"For an acute angle theta with sin(theta) = {sin_val}, find cos(theta)."
        prompt_latex = rf"\text{{For acute }} \theta \text{{ with }} \sin\theta = {sp.latex(sin_val)}\text{{, find }} \cos\theta."
        steps = [
            f"Use sin^2(theta) + cos^2(theta) = 1: cos^2(theta) = 1 - ({sin_val})^2 = {1 - sin_val**2}.",
            f"Since theta is acute, take the positive square root: cos(theta) = {ans}.",
        ]
    else:
        angles = [
            (r"\frac{\pi}{6}", sp.pi / 6),
            (r"\frac{\pi}{4}", sp.pi / 4),
            (r"\frac{\pi}{3}", sp.pi / 3),
        ]
        angle_latex, angle_sym = rng.choice(angles)
        fn_name, fn_sym = rng.choice([("sin", sp.sin), ("cos", sp.cos), ("tan", sp.tan)])
        ans = sp.simplify(fn_sym(angle_sym))
        prompt_text = f"Evaluate exact value: {fn_name}({angle_sym})"
        prompt_latex = rf"\text{{Evaluate exact value: }} \{fn_name}\!\left({angle_latex}\right)"
        steps = [
            f"Recall the special right-triangle / unit-circle value at {angle_sym}.",
            f"{fn_name}({angle_sym}) = {ans}.",
        ]
    return GeneratedQuestion(
        topic_id="trig_foundations",
        seed=0,
        complexity=c,
        prompt_text=prompt_text,
        prompt_latex=prompt_latex,
        answer_type="expression",
        expected_answer=str(ans),
        expected_latex=sp.latex(ans),
        hint="Remember SOH-CAH-TOA, sin^2 + cos^2 = 1, and the special triangle values (30-60-90 and 45-45-90).",
        solution_steps=steps,
    )


_GENERATORS = {
    "arithmetic_ops": _gen_arithmetic_ops,
    "fractions_ratios": _gen_fractions_ratios,
    "exponents_roots": _gen_exponents_roots,
    "linear_equations": _gen_linear_equations,
    "linear_inequalities": _gen_linear_inequalities,
    "systems_of_equations": _gen_systems_of_equations,
    "polynomial_factoring": _gen_polynomial_factoring,
    "quadratic_equations": _gen_quadratic_equations,
    "coordinate_geometry": _gen_coordinate_geometry,
    "pythagorean_triangles": _gen_pythagorean_triangles,
    "intro_probability": _gen_intro_probability,
    "trig_foundations": _gen_trig_foundations,
    **ADVANCED_GENERATORS,
}


def generate_question(topic_id: str, seed: int, complexity: float = 0.0) -> GeneratedQuestion:
    get_topic(topic_id)  # Validate topic exists
    clamped_c = max(0.0, min(1.0, float(complexity)))
    rng = random.Random(seed)
    q = _GENERATORS[topic_id](rng, clamped_c)
    q.seed = seed
    q.complexity = round(clamped_c, 3)
    return q
