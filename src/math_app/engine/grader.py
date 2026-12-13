from dataclasses import dataclass

import numpy as np
import sympy as sp
from sympy.core.relational import Relational
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)
from sympy.solvers.inequalities import solve_univariate_inequality

TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

X_SYM, Y_SYM, Z_SYM, K_SYM = sp.symbols("x y z k")

SAFE_LOCALS: dict[str, object] = {
    "x": X_SYM,
    "y": Y_SYM,
    "z": Z_SYM,
    "k": K_SYM,
    "pi": sp.pi,
    "E": sp.E,
    "e": sp.E,
    "oo": sp.oo,
    "sqrt": sp.sqrt,
    "exp": sp.exp,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "log": sp.log,
    "abs": sp.Abs,
    "Rational": sp.Rational,
    "factorial": sp.factorial,
    "binomial": sp.binomial,
    "diff": sp.diff,
    "integrate": sp.integrate,
    "summation": sp.summation,
    "Mod": sp.Mod,
    "igcd": sp.igcd,
}


@dataclass
class GradeResult:
    is_correct: bool
    feedback_message: str


def safe_parse_expr(raw: str, evaluate: bool = True) -> sp.Basic:
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError("Answer cannot be empty.")
    if len(cleaned) > 200:
        raise ValueError("Answer expression is too long.")
    if "__" in cleaned or ";" in cleaned:
        raise ValueError("Unsupported characters in expression.")
    return parse_expr(cleaned, local_dict=SAFE_LOCALS, transformations=TRANSFORMS, evaluate=evaluate)


def _expressions_equivalent(user_expr: sp.Basic, expected_expr: sp.Basic) -> bool:
    try:
        diff = sp.simplify(user_expr - expected_expr)
        if diff == 0:
            return True
    except Exception:
        pass

    # Fallback numeric check via NumPy on free symbols.
    free = sorted((user_expr.free_symbols | expected_expr.free_symbols), key=lambda s: s.name)
    try:
        if not free:
            return bool(np.isclose(complex(user_expr.evalf()), complex(expected_expr.evalf()), rtol=1e-7, atol=1e-9))
        f_user = sp.lambdify(free, user_expr, modules=["numpy"])
        f_exp = sp.lambdify(free, expected_expr, modules=["numpy"])
        rng = np.random.default_rng(42)
        for _ in range(5):
            pts = rng.uniform(0.3, 2.7, size=len(free))
            v1 = f_user(*pts)
            v2 = f_exp(*pts)
            if not np.isclose(v1, v2, rtol=1e-6, atol=1e-8):
                return False
        return True
    except Exception:
        return False


def _strip_var_prefix(raw: str) -> str:
    cleaned = raw.strip()
    for prefix in ("x=", "x =", "y=", "y ="):
        if cleaned.lower().startswith(prefix):
            return cleaned[len(prefix) :].strip()
    return cleaned


def _split_collection(raw: str) -> list[str]:
    stripped = raw.strip()
    if (stripped.startswith("{") and stripped.endswith("}")) or (
        stripped.startswith("(") and stripped.endswith(")")
    ):
        stripped = stripped[1:-1].strip()
    return [part.strip() for part in stripped.split(",") if part.strip()]


def grade_answer(submitted: str, expected: str, answer_type: str) -> GradeResult:
    try:
        if answer_type in ("number", "expression"):
            user_expr = safe_parse_expr(_strip_var_prefix(submitted))
            exp_expr = safe_parse_expr(expected)
            if _expressions_equivalent(user_expr, exp_expr):
                return GradeResult(True, "Correct!")
            # Targeted diagnostics
            if _expressions_equivalent(user_expr, -exp_expr):
                return GradeResult(False, "Not quite — check your sign (+ / -).")
            try:
                if exp_expr != 0 and _expressions_equivalent(user_expr * exp_expr, sp.Integer(1)):
                    return GradeResult(False, "Close — your answer is the reciprocal of the expected value.")
            except Exception:
                pass
            return GradeResult(False, "Not quite — review the steps or open Concept Deep-Dive to check the rule.")

        if answer_type == "factored_expression":
            user_raw_expr = safe_parse_expr(submitted, evaluate=False)
            exp_expr = safe_parse_expr(expected)
            if not _expressions_equivalent(user_raw_expr, exp_expr):
                return GradeResult(False, "Your factored expression is not algebraically equivalent to the polynomial.")
            # Must actually be factored (a Mul or Pow with non-constant factors, not expanded sum).
            is_product = isinstance(user_raw_expr, (sp.Mul, sp.Pow)) and any(
                X_SYM in arg.free_symbols for arg in user_raw_expr.args
            )
            if not is_product:
                return GradeResult(False, "Equivalent expression, but make sure your answer is written in factored form.")
            return GradeResult(True, "Correct!")

        if answer_type == "inequality":
            user_rel = safe_parse_expr(submitted)
            exp_rel = safe_parse_expr(expected)
            if not isinstance(user_rel, Relational) or not isinstance(exp_rel, Relational):
                return GradeResult(False, "Please enter an inequality involving x (for example: x > 3 or x <= -2).")
            user_set = solve_univariate_inequality(user_rel, X_SYM, relational=False)
            exp_set = solve_univariate_inequality(exp_rel, X_SYM, relational=False)
            if user_set == exp_set:
                return GradeResult(True, "Correct!")
            # Check flipped inequality direction.
            flipped_map = {sp.Lt: sp.Gt, sp.Gt: sp.Lt, sp.Le: sp.Ge, sp.Ge: sp.Le}
            flipped_cls = flipped_map.get(type(user_rel))
            if flipped_cls is not None:
                flipped_set = solve_univariate_inequality(
                    flipped_cls(user_rel.lhs, user_rel.rhs), X_SYM, relational=False
                )
                if flipped_set == exp_set:
                    return GradeResult(
                        False,
                        "Remember to flip the inequality sign when multiplying or dividing by a negative number.",
                    )
            return GradeResult(False, "Not quite — check your boundary value and inequality direction.")

        if answer_type == "set":
            user_parts = _split_collection(submitted)
            exp_parts = _split_collection(expected)
            user_vals = [safe_parse_expr(_strip_var_prefix(p)) for p in user_parts]
            exp_vals = [safe_parse_expr(p) for p in exp_parts]
            if not user_vals:
                return GradeResult(False, "Please enter your solution(s) separated by commas.")
            matched = 0
            used: set[int] = set()
            for ev in exp_vals:
                for idx, uv in enumerate(user_vals):
                    if idx not in used and _expressions_equivalent(uv, ev):
                        used.add(idx)
                        matched += 1
                        break
            if matched == len(exp_vals) and len(used) == len(user_vals):
                return GradeResult(True, "Correct!")
            return GradeResult(False, "Not quite — verify all roots/solutions and separate them with commas.")

        if answer_type == "tuple":
            user_parts = _split_collection(submitted)
            exp_parts = _split_collection(expected)
            if len(user_parts) != len(exp_parts):
                return GradeResult(False, "Please enter an ordered pair like (x, y).")
            user_vals = [safe_parse_expr(_strip_var_prefix(p)) for p in user_parts]
            exp_vals = [safe_parse_expr(p) for p in exp_parts]
            if all(_expressions_equivalent(u, e) for u, e in zip(user_vals, exp_vals)):
                return GradeResult(True, "Correct!")
            if len(user_vals) == 2 and _expressions_equivalent(user_vals[0], exp_vals[1]) and _expressions_equivalent(user_vals[1], exp_vals[0]):
                return GradeResult(False, "Your coordinates are swapped — remember the order is (x, y).")
            return GradeResult(False, "Not quite — check both coordinates by substituting back into the equations.")

        return GradeResult(False, f"Unsupported answer type: {answer_type}")
    except Exception as exc:
        return GradeResult(False, f"Could not parse answer: {exc}")


def evaluate_sandbox(expression: str, operation: str = "simplify") -> tuple[str, str]:
    expr = safe_parse_expr(expression)
    if operation == "factor":
        out = sp.factor(expr)
    elif operation == "expand":
        out = sp.expand(expr)
    elif operation == "evaluate":
        out = expr.evalf()
    else:
        out = sp.simplify(expr)
    return sp.sstr(out), sp.latex(out)
