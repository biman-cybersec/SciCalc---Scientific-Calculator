"""Educational mode: step-by-step explanations and practice problems with checked answers

Module 49 of 53.  `explain_text` shows the working for derivatives, integrals, equations, factoring, expanding and limits
(using the symbolic engine).  `make_problem` builds a practice problem from a topic, a level (1 to 3) and a seed number, so the
same seed always gives the same problem; `check_answer` marks an answer by its value, not by how it is written
(2x+2 and 2(x+1) are both right for a derivative of x^2+2x+1).
"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "lib_education"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import math
import random
import re
from fractions import Fraction
from typing import Any, Optional

from .errors import ArgumentError, CalcError, MathError
from .registry import register
from .lib_powers_rounding import _whole
from .lib_lists_matrices import _S
from .symbolic import (ONE, ZERO, add, diff, ev, expand, factor, free, from_poly, is_num, mul, num, num_den, num_poly, p_divmod, parse, rational_roots, simplify, sub,
                       subst, sym, to_str, _primitive, pow_)
from .lib_symbolic import _fmt_solutions, _limit, antiderivative, solve_equation, sym_diff_steps, sym_integ_steps, sym_solve_steps

CAT_EDU = "Education"

# key -> (label, what to type, example)
EXPLAIN_TOPICS = {
    "derivative": ("Derivative", "a function of x", "x^2*sin(x)"),
    "integral": ("Integral", "a function of x", "2*x*cos(x^2)"),
    "solve": ("Solve an equation", "an equation", "x^2+x-6=0"),
    "factor": ("Factor", "an expression", "x^2-5*x+6"),
    "expand": ("Expand", "an expression", "(x+2)*(x+3)"),
    "limit": ("Limit", "a function and a point, such as sin(x)/x at 0", "sin(x)/x at 0"),
}
PRACTICE_TOPICS = {
    "fractions": "Fractions",
    "linear": "Linear equations",
    "quadratic": "Quadratic equations",
    "factor": "Factoring",
    "expand": "Expanding brackets",
    "derivative": "Derivatives",
    "integral": "Integrals",
    "limit": "Limits",
}
_ORDER = list(PRACTICE_TOPICS)


# ====================================================================== explanations
def _lines(*parts) -> str:
    return "\n".join(p for p in parts if p)


def _factor_steps(e) -> str:
    vs = sorted(free(e))
    if len(vs) != 1:
        out = factor(e)
        return _lines(f"Factor {to_str(e)}:", "Take out the common numeric and letter factors.", f"Result: {to_str(out)}")
    v = vs[0]
    n, d = num_den(e)
    if d != ONE:
        return _lines(f"Factor {to_str(e)}:", "This is a fraction: factor the top and the bottom, then cancel common factors.", f"Result: {to_str(factor(e))}")
    p = num_poly(e, v)
    if not p or len(p) < 2:
        return _lines(f"Factor {to_str(e)}:", f"Result: {to_str(e)}")
    out = [f"Factor {to_str(e)}:"]
    content, prim = _primitive(p)
    if content not in (1, -1) or content < 0:
        out.append(f"Common factor of all terms: {content}" + (" (with the sign so the leading term is positive)" if content < 0 else "") + ".")
    roots, rest = rational_roots(p)
    if roots:
        out.append("Rational root test: any root p/q has p dividing the constant term and q dividing the leading coefficient.")
        out.append("Roots found: " + ", ".join(to_str(num(r)) + (f" (twice)" if m == 2 else f" ({m} times)" if m > 2 else "") for r, m in roots) + ".")
        out.append("Each root r = p/q gives a factor (q*" + v + " - p), so r = 2 gives (" + v + " - 2).")
    else:
        out.append("There are no rational roots, so this polynomial does not split into factors with whole numbers.")
    if len(rest) > 2 and roots:
        out.append(f"What is left, {to_str(from_poly(rest, v))}, has no rational roots, so it stays as one factor.")
    out.append(f"Result: {to_str(factor(e))}")
    return "\n".join(out)


def _expand_steps(e) -> str:
    out = [f"Expand {to_str(e)}:"]
    if e[0] == "*" and sum(1 for f in e[1] if f[0] == "+") >= 2:
        sums = [f for f in e[1] if f[0] == "+"]
        rest = [f for f in e[1] if f[0] != "+"]
        out.append("Multiply every term of one bracket by every term of the other bracket.")
        terms = [""]
        first, second = sums[0], sums[1]
        pieces = []
        for a in first[1]:
            for b in second[1]:
                pieces.append(to_str(mul(a, b, *rest)))
        out.append("Products: " + ", ".join(pieces) + ".")
    elif e[0] == "^" and e[1][0] == "+" and e[2][0] == "n" and e[2][1].denominator == 1:
        n = int(e[2][1])
        out.append(f"Write ({to_str(e[1])})^{n} as {n} copies multiplied together, and multiply them out one pair at a time" + (
            ("; for a square, (a + b)^2 = a^2 + 2ab + b^2") if n == 2 else "") + ".")
    else:
        out.append("Multiply out the brackets with the distributive law: a*(b + c) = a*b + a*c.")
    out.append("Collect like terms (add the terms with the same power).")
    out.append(f"Result: {to_str(expand(e))}")
    return "\n".join(out)


def _limit_steps(e, v: str, a) -> str:
    out = [f"Limit of {to_str(e)} as {v} approaches {to_str(a)}:"]
    n, d = num_den(e)
    try:
        n0, d0 = subst(n, sym(v), a), subst(d, sym(v), a)
        out.append(f"Substitute {v} = {to_str(a)}: top = {to_str(n0)}, bottom = {to_str(d0)}.")
    except MathError:
        out.append(f"Substituting {v} = {to_str(a)} directly is not possible.")
    log: list = []
    r = _limit(e, v, a, log)
    out.extend(log)
    out.append(f"Result: {to_str(simplify(r))}")
    return "\n".join(out)


def explain_text(topic: str, text: str) -> str:
    topic = str(topic).strip().lower()
    if topic not in EXPLAIN_TOPICS:
        raise ArgumentError("topic must be one of " + ", ".join(EXPLAIN_TOPICS))
    text = str(text).strip().strip("'\"")
    if not text:
        raise ArgumentError("type something to explain")
    if topic == "derivative":
        return str(sym_diff_steps(text))
    if topic == "integral":
        return str(sym_integ_steps(text))
    if topic == "solve":
        return str(sym_solve_steps(text))
    if topic == "factor":
        return _factor_steps(parse(text))
    if topic == "expand":
        return _expand_steps(parse(text))
    for sep in (" at ", " as x->", " as x approaches ", "@"):                # "sin(x)/x at 0"
        if sep in text:
            left, right = text.rsplit(sep, 1)
            e = parse(left)
            vs = sorted(free(e))
            return _limit_steps(e, vs[0] if vs else "x", parse(right))
    raise ArgumentError("write the limit as 'function at point', for example sin(x)/x at 0")


# ====================================================================== practice problems
def _rng(topic: str, level: int, seed: int) -> random.Random:
    return random.Random(seed * 1000003 + level * 9176 + _ORDER.index(topic) * 131)


def _poly(coefs: list) -> Any:
    return from_poly([Fraction(c) for c in coefs], "x")


def _nz(r: random.Random, lo: int, hi: int) -> int:
    while True:
        v = r.randint(lo, hi)
        if v:
            return v


def _frac_text(f: Fraction) -> str:
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def _p_fractions(level: int, r: random.Random) -> dict:
    def fr():
        d = r.randint(2, 9)
        return Fraction(r.randint(1, d + 3), d)
    if level == 1:
        d = r.randint(3, 12)
        a, b = Fraction(r.randint(1, d - 1), d), Fraction(r.randint(1, d - 1), d)
        text, value = f"{_frac_text(a)} + {_frac_text(b)}", a + b
        hint = "The denominators are equal: add the tops and keep the bottom, then simplify."
    elif level == 2:
        a, b = fr(), fr()
        while a.denominator == b.denominator:
            b = fr()
        op = r.choice("+-")
        text, value = f"{_frac_text(a)} {op} {_frac_text(b)}", (a + b if op == "+" else a - b)
        hint = "Find a common denominator (the least common multiple of the bottoms), rewrite both fractions, then combine."
    else:
        a, b, c = fr(), fr(), fr()
        text, value = f"{_frac_text(a)} * {_frac_text(b)} + {_frac_text(c)}", a * b + c
        hint = "Multiply first (tops times tops, bottoms times bottoms), then add using a common denominator."
    ans = _frac_text(value)
    return {"problem": f"Work out {text} and give the answer as a fraction in simplest form.", "answer": ans, "hint": hint, "kind": "value", "value": value,
            "steps": _lines(f"Work out {text}:", "Use a common denominator for adding or subtracting; multiply tops and bottoms for multiplying.", f"Result: {ans}")}


def _p_linear(level: int, r: random.Random) -> dict:
    x = _nz(r, -9, 9)
    if level == 1:
        a, b = r.randint(2, 9), r.randint(-9, 9)
        eq = f"{to_str(parse(f'{a}*x+({b})'))} = {a * x + b}"
        hint = "Subtract the constant from both sides, then divide by the number in front of x."
    elif level == 2:
        a, c = r.randint(2, 9), r.randint(-5, 5)
        while a == c:
            c = r.randint(-5, 5)
        b = r.randint(-9, 9)
        d = a * x + b - c * x
        eq = f"{to_str(parse(f'{a}*x+({b})'))} = {to_str(parse(f'{c}*x+({d})'))}"
        hint = "Collect the x terms on one side and the numbers on the other, then divide."
    else:
        a, b, c, d = r.randint(2, 5), r.randint(-5, 5), r.randint(-6, 6), r.randint(-3, 3)
        while a == d:
            d = r.randint(-3, 3)
        e = a * (x + b) - c - d * x
        eq = f"{to_str(parse(f'{a}*(x+({b}))-({c})'))} = {to_str(parse(f'{d}*x+({e})'))}"
        hint = "Multiply out the bracket first, then collect the x terms on one side."
    return {"problem": f"Solve {eq}.", "answer": f"x = {x}", "hint": hint, "kind": "roots", "values": [Fraction(x)], "steps": sym_solve_steps(eq)}


def _p_quadratic(level: int, r: random.Random) -> dict:
    if level == 1:
        p, q = _nz(r, -6, 6), _nz(r, -6, 6)
        poly = [p * q, -(p + q), 1]
        hint = "Look for two numbers that multiply to the constant term and add to the middle coefficient."
    elif level == 2:
        a, m, n = r.randint(2, 3), _nz(r, -5, 5), _nz(r, -6, 6)
        poly_e = expand(mul(add(mul(num(a), sym("x")), num(-m)), add(sym("x"), num(-n))))
        poly = num_poly(poly_e, "x") or [0, 0, 1]
        hint = "Try factoring, or use the quadratic formula x = (-b +/- sqrt(b^2 - 4ac)) / (2a)."
    else:
        while True:
            b = r.choice([-6, -4, -2, 2, 4, 6])
            c = r.randint(-7, 5)
            D = b * b - 4 * c
            if D > 0 and math.isqrt(D) ** 2 != D:
                break
        poly = [c, b, 1]
        hint = "This does not factor with whole numbers. Use the quadratic formula and leave square roots as they are."
    eq = f"{to_str(from_poly([Fraction(c) for c in poly], 'x'))} = 0"
    v, sols, exact = solve_equation(eq, "x")
    values = [Fraction(0)] * 0
    flt = [float(ev(s).real) for s in sols]
    return {"problem": f"Solve {eq}. Give all the solutions, separated by commas.", "answer": _fmt_solutions(v, sols, exact), "hint": hint, "kind": "roots",
            "values": flt, "steps": sym_solve_steps(eq)}


def _p_factor(level: int, r: random.Random) -> dict:
    x = sym("x")
    if level == 1:
        p, q = _nz(r, -7, 7), _nz(r, -7, 7)
        e = mul(add(x, num(p)), add(x, num(q)))
        hint = "Find two numbers that multiply to the constant term and add to the coefficient of x."
    elif level == 2:
        if r.random() < 0.5:
            a, p, q = r.randint(2, 3), _nz(r, -5, 5), _nz(r, -5, 5)
            e = mul(add(mul(num(a), x), num(p)), add(x, num(q)))
            hint = "The leading coefficient is not 1: try pairs of factors of the first and last terms."
        else:
            a, b = r.randint(1, 4), r.randint(2, 7)
            e = mul(add(mul(num(a), x), num(b)), add(mul(num(a), x), num(-b)))
            hint = "This is a difference of two squares: A^2 - B^2 = (A + B)(A - B)."
    else:
        p, q, s = _nz(r, -4, 4), _nz(r, -4, 4), _nz(r, -4, 4)
        e = mul(x, add(x, num(p)), add(x, num(q))) if r.random() < 0.5 else mul(add(x, num(p)), add(x, num(q)), add(x, num(s)))
        hint = "Take out any common factor first, then factor what is left. Try small whole-number roots."
    expanded = expand(e)
    return {"problem": f"Factor completely: {to_str(expanded)}", "answer": to_str(factor(expanded)), "hint": hint, "kind": "factor", "expr": expanded,
            "steps": _factor_steps(expanded)}


def _p_expand(level: int, r: random.Random) -> dict:
    x = sym("x")
    if level == 1:
        e = mul(add(x, num(_nz(r, -6, 6))), add(x, num(_nz(r, -6, 6))))
        hint = "Multiply each term of the first bracket by each term of the second, then collect like terms."
    elif level == 2:
        if r.random() < 0.5:
            e = pow_(add(mul(num(r.randint(2, 4)), x), num(_nz(r, -5, 5))), num(2))
            hint = "Use (A + B)^2 = A^2 + 2AB + B^2."
        else:
            e = pow_(add(x, num(_nz(r, -3, 3))), num(3))
            hint = "Multiply (x + a) by itself three times, or use the binomial pattern 1, 3, 3, 1."
    else:
        e = mul(add(x, num(_nz(r, -4, 4))), add(pow_(x, num(2)), mul(num(_nz(r, -3, 3)), x), num(_nz(r, -5, 5))))
        hint = "Multiply every term of the bracket by x and by the number, then collect like terms."
    return {"problem": f"Expand and simplify: {to_str(e)}", "answer": to_str(expand(e)), "hint": hint, "kind": "expand", "expr": e, "steps": _expand_steps(e)}


def _p_derivative(level: int, r: random.Random) -> dict:
    a, b, n = r.randint(2, 5), r.randint(1, 6), r.randint(2, 5)
    if level == 1:
        terms = [(_nz(r, -6, 6), r.randint(2, 5)), (_nz(r, -6, 6), 1), (_nz(r, -9, 9), 0)]
        f = to_str(from_poly([Fraction(sum(c for c, k in terms if k == i)) for i in range(0, 6)], "x"))
        hint = "Power rule: the derivative of c*x^n is c*n*x^(n-1); a constant has derivative 0."
    elif level == 2:
        choices = [(f"{a}*x^{n}*sin(x)", "Product rule: (u*v)' = u'*v + u*v'."), (f"x^{n}*e^({a}*x)", "Product rule, and the chain rule for e^(a*x)."),
                   (f"x*ln({a}*x+{b})", "Product rule, and the chain rule for ln(u): (ln u)' = u'/u."), (f"sin({a}*x)*cos(x)", "Product rule with the chain rule for sin(a*x)."),
                   (f"{a}*x^{n}*ln(x)", "Product rule: (u*v)' = u'*v + u*v'."), (f"e^x*cos({a}*x)", "Product rule and the chain rule."),
                   (f"(x^2+{a})^{n}", "Chain rule: (u^n)' = n*u^(n-1)*u'."), (f"sin(x^{n})", "Chain rule: (sin u)' = cos(u)*u'.")]
        f, hint = r.choice(choices)
    else:
        choices = [(f"x/(x^2+{a})", "Quotient rule: (u/v)' = (u'v - uv')/v^2."), (f"sin(x)/x^{n}", "Quotient rule, or write it as sin(x)*x^(-n) and use the product rule."),
                   (f"ln(x^2+{a})", "Chain rule: (ln u)' = u'/u."), (f"atan({a}*x)", "Chain rule: (atan u)' = u'/(1 + u^2)."), ("e^(sin(x))", "Chain rule: (e^u)' = e^u*u'."),
                   (f"sqrt(x^2+{a})", "Chain rule: (sqrt u)' = u'/(2*sqrt(u))."), (f"(x^{n}+{a})/(x-{b})", "Quotient rule."), (f"x^2*e^(-{a}*x)", "Product rule and the chain rule.")]
        f, hint = r.choice(choices)
    e = parse(f)
    return {"problem": f"Differentiate f(x) = {to_str(e)} with respect to x.", "answer": to_str(simplify(diff(e, "x"))), "hint": hint, "kind": "derivative", "expr": e,
            "steps": sym_diff_steps(f)}


def _p_integral(level: int, r: random.Random) -> dict:
    a, b, n = r.randint(2, 5), r.randint(1, 6), r.randint(2, 4)
    if level == 1:
        f = to_str(from_poly([Fraction(_nz(r, -6, 6)), Fraction(_nz(r, -6, 6)), Fraction(_nz(r, -6, 6))], "x"))
        hint = "Reverse power rule: the integral of x^n is x^(n+1)/(n+1)."
    elif level == 2:
        choices = [(f"{a}*cos({b}*x)", "The integral of cos(kx) is sin(kx)/k."), (f"e^({a}*x)", "The integral of e^(kx) is e^(kx)/k."), (f"1/(x+{a})", "The integral of 1/u is ln|u|."),
                   (f"sin({a}*x)+{b}", "Integrate each term: sin(kx) gives -cos(kx)/k and a constant c gives c*x."), (f"{a}*x^{n}+{b}/x", "Powers use the reverse power rule; 1/x gives ln|x|."),
                   (f"{a}*sec(x)^2", "The derivative of tan(x) is sec(x)^2, so the integral of sec(x)^2 is tan(x).")]
        f, hint = r.choice(choices)
    else:
        choices = [("x*e^x", "Integration by parts with u = x and dv = e^x dx."), ("x*cos(x)", "Integration by parts with u = x and dv = cos(x) dx."),
                   (f"{a}*x*e^(x^2)", "Substitution: let u = x^2."), (f"{a}*x/(x^2+{b})", "Substitution: let u = x^2 + b, then du = 2x dx."),
                   (f"1/(x^2+{a * a})", "Look for the arctan pattern: the integral of 1/(x^2 + k^2) is atan(x/k)/k."), ("ln(x)", "Integration by parts with u = ln(x) and dv = dx."),
                   (f"x*sin({a}*x)", "Integration by parts with u = x."), ("1/(x^2-1)", "Partial fractions: 1/(x^2-1) = (1/2)(1/(x-1) - 1/(x+1)).")]
        f, hint = r.choice(choices)
    e = parse(f)
    return {"problem": f"Find the integral of {to_str(e)} with respect to x (you may leave out + C).", "answer": to_str(antiderivative(e, "x")) + " + C", "hint": hint, "kind": "integral",
            "expr": e, "steps": sym_integ_steps(f)}


def _p_limit(level: int, r: random.Random) -> dict:
    a, b = r.randint(2, 5), r.randint(1, 4)
    if level == 1:
        choices = [(f"x^2+{a}*x", str(b), "The function is smooth, so just substitute."), (f"(x^2-{a * a})/(x-{a})", str(a), "Factor the top: x^2 - a^2 = (x - a)(x + a), then cancel (x - a)."),
                   (f"(x^2-{b * b})/(x+{b})", str(-b), "Factor the top and cancel.")]
    elif level == 2:
        choices = [(f"sin({a}*x)/x", "0", "Use the limit sin(u)/u = 1 as u approaches 0, or L'Hopital's rule."), (f"(e^({a}*x)-1)/x", "0", "Use L'Hopital's rule (the form is 0/0)."),
                   (f"(1-cos(x))/x^2", "0", "Use L'Hopital's rule twice.")]
    else:
        choices = [("ln(x)/(x-1)", "1", "The form is 0/0: use L'Hopital's rule."), (f"(x^{a}-1)/(x-1)", "1", "The form is 0/0: use L'Hopital's rule, or factor."),
                   ("tan(x)/x", "0", "Write tan(x) = sin(x)/cos(x), or use L'Hopital's rule."), (f"(sin(x)-x)/x^3", "0", "Apply L'Hopital's rule three times.")]
    f, pt, hint = r.choice(choices)
    e = parse(f)
    value = _limit(e, "x", parse(pt))
    return {"problem": f"Find the limit of {to_str(e)} as x approaches {pt}.", "answer": to_str(simplify(value)), "hint": hint, "kind": "value", "value": float(ev(value).real),
            "steps": _limit_steps(e, "x", parse(pt))}


_MAKERS = {"fractions": _p_fractions, "linear": _p_linear, "quadratic": _p_quadratic, "factor": _p_factor, "expand": _p_expand, "derivative": _p_derivative,
           "integral": _p_integral, "limit": _p_limit}


def make_problem(topic: str, level: int, seed: int) -> dict:
    topic = str(topic).strip().lower()
    if topic not in _MAKERS:
        raise ArgumentError("topic must be one of " + ", ".join(_ORDER))
    if level not in (1, 2, 3):
        raise ArgumentError("level must be 1, 2 or 3")
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0 or seed > 10 ** 9:
        raise ArgumentError("seed must be a whole number from 0 to 1000000000")
    return _MAKERS[topic](level, _rng(topic, level, seed))


# ====================================================================== marking
def _value_of(text: str):
    """Numeric value of an answer typed by a student (whole numbers, fractions, decimals, sqrt, pi, ...)."""
    e = parse(text)
    if free(e):
        raise MathError("an answer with letters is not expected here")
    v = ev(e)
    if isinstance(v, complex):
        raise MathError("the answer should be a real number")
    return v


def _strip_x(part: str) -> str:
    part = part.strip()
    if "=" in part:
        left, right = part.split("=", 1)
        if left.strip().lower() in ("x", "f(x)", "y"):
            return right
        return part
    return part


def _functions_agree(a, b, points=(0.55, 0.9, 1.35, 1.8, 2.3, 2.9)) -> bool:
    good = 0
    for x0 in points:
        try:
            u, w = ev(a, {"x": x0}), ev(b, {"x": x0})
        except CalcError:
            continue
        except (ZeroDivisionError, OverflowError, ValueError):
            continue
        if isinstance(u, complex) or isinstance(w, complex) or not (math.isfinite(u) and math.isfinite(w)):
            continue
        if abs(u - w) > 1e-6 * max(1.0, abs(w)):
            return False
        good += 1
    return good >= 3


def check_answer(topic: str, level: int, seed: int, answer: str) -> dict:
    prob = make_problem(topic, level, seed)
    text = str(answer).strip()
    if not text:
        return {"correct": False, "message": "Type your answer first."}
    kind = prob["kind"]
    try:
        if kind == "value":
            got = _value_of(text)
            want = prob["value"]
            ok = abs(float(got) - float(want)) <= 1e-9 * max(1.0, abs(float(want)))
            if ok and topic == "fractions" and "/" in text:
                pass
            return _mark(ok, "That is the right value." if ok else "Not quite. Check your arithmetic and make sure the fraction is in simplest form.")
        if kind == "roots":
            parts = [p for p in text.replace(" and ", ",").replace(";", ",").split(",") if p.strip()]
            got = sorted(float(_value_of(_strip_x(p))) for p in parts)
            want = sorted(float(v) for v in prob["values"])
            ok = len(got) == len(want) and all(abs(g - w) < 1e-6 for g, w in zip(got, want))
            if ok:
                return _mark(True, "Correct: you found every solution.")
            if len(got) < len(want):
                return _mark(False, f"Not quite. This equation has {len(want)} solution(s); you gave {len(got)}.")
            return _mark(False, "Not quite. Substitute your answer back into the equation to check it.")
        if kind == "integral":                                   # "+ C" is welcome but not needed
            text = re.sub(r"\s*\+\s*[Cc]\s*$", "", text)
        e = parse(_strip_x(text) if "=" in text else text)
        extra = free(e) - {"x"}
        if extra:
            return _mark(False, "Use only the letter x in your answer.")
        if kind == "derivative":
            ok = _functions_agree(e, diff(prob["expr"], "x"))
            return _mark(ok, "Correct: that is the derivative." if ok else "Not quite. Check which rule applies and differentiate each part.")
        if kind == "integral":
            ok = _functions_agree(diff(e, "x"), prob["expr"])
            return _mark(ok, "Correct: differentiating your answer gives the original function." if ok else
                         "Not quite. Differentiate your answer: you should get back the function you integrated.")
        if kind == "expand":
            same = expand(sub(e, prob["expr"])) == ZERO
            done = expand(e) == e
            if same and done:
                return _mark(True, "Correct: fully expanded.")
            if same:
                return _mark(False, "The value is right, but it is not fully expanded yet. Multiply out all the brackets.")
            return _mark(False, "Not quite. Multiply each term of one bracket by each term of the other and collect like terms.")
        if kind == "factor":
            same = expand(sub(e, prob["expr"])) == ZERO
            if same and "(" in text:
                if _fully_factored(e):
                    return _mark(True, "Correct: fully factored.")
                return _mark(False, "These factors multiply to the right thing, but a factor can still be split or has a common factor you can take out.")
            if same:
                return _mark(False, "That equals the expression, but it is not factored. Write it as a product of brackets.")
            return _mark(False, "Not quite. Multiply your factors out: you should get back the original expression.")
    except CalcError as err:
        return {"correct": False, "message": f"I could not read that: {err.detail or err.message}"}
    raise ArgumentError("unknown problem type")


def _fully_factored(e) -> bool:
    """Every bracket is in lowest terms (no common number) and cannot be split with rational roots."""
    for f in (e[1] if e[0] == "*" else (e,)):
        if f[0] == "^":
            f = f[1]
        if f[0] != "+":
            continue
        p = num_poly(f, "x")
        if p is None or len(p) < 2:
            return False
        content, prim = _primitive(p)
        if abs(content) != 1:
            return False
        if len(p) > 2 and rational_roots(p)[0]:
            return False
    return True


def _mark(ok: bool, message: str) -> dict:
    return {"correct": ok, "message": message}


# ====================================================================== registered functions
def _ef(name, desc, args, example, **kw):
    return register(name, CAT_EDU, desc, args, example=example, exact=True, **kw)


def _int(x, what, lo, hi) -> int:
    n = _whole(_S(x), what)
    if not lo <= n <= hi:
        raise ArgumentError(f"{what} must be {lo} to {hi}")
    return n


@_ef("explain", "Show the working: explain('derivative', 'x*sin(x)'). Topics: derivative, integral, solve, factor, expand, limit (write 'sin(x)/x at 0')", 2,
     "explain('factor', 'x^2-5*x+6') => Factor x^2 - 5*x + 6:\nRational root test: any root p/q has p dividing the constant term and q dividing the leading coefficient.\n"
     "Roots found: 2, 3.\nEach root r = p/q gives a factor (q*x - p), so r = 2 gives (x - 2).\nResult: (x - 2)*(x - 3)")
def explain(topic, text):
    if not isinstance(topic, str) or not isinstance(text, str):
        raise ArgumentError("write both the topic and the expression in quotes: explain('derivative', 'x^2')")
    return explain_text(topic, text)


@_ef("practice", "A practice problem: practice('quadratic', level 1 to 3, seed). The same seed gives the same problem. Topics: fractions, linear, quadratic, factor, expand, derivative, integral, limit", (1, 3),
     "practice('linear', 1, 1) => Solve 3*x - 1 = -22.")
def practice(topic, level=1, seed=1):
    return make_problem(topic, _int(level, "level", 1, 3), _int(seed, "seed", 0, 10 ** 9))["problem"]


@_ef("practice_hint", "A hint for a practice problem: practice_hint('linear', 1, 1)", (1, 3), "practice_hint('linear', 1, 1) => Subtract the constant from both sides, then divide by the number in front of x.")
def practice_hint(topic, level=1, seed=1):
    return make_problem(topic, _int(level, "level", 1, 3), _int(seed, "seed", 0, 10 ** 9))["hint"]


@_ef("practice_answer", "The answer to a practice problem: practice_answer('linear', 1, 1)", (1, 3), "practice_answer('linear', 1, 1) => x = -7")
def practice_answer(topic, level=1, seed=1):
    return make_problem(topic, _int(level, "level", 1, 3), _int(seed, "seed", 0, 10 ** 9))["answer"]


@_ef("practice_check", "Mark an answer: practice_check('linear', 1, 1, 'x = -7'). Right answers are accepted in any equivalent form", 4,
     "practice_check('linear', 1, 1, 'x=-7') => Correct: you found every solution.")
def practice_check(topic, level, seed, answer):
    if not isinstance(answer, str):
        raise ArgumentError("write the answer in quotes, for example 'x = 3'")
    return check_answer(topic, _int(level, "level", 1, 3), _int(seed, "seed", 0, 10 ** 9), answer)["message"]


@_ef("practice_solution", "The worked solution to a practice problem: practice_solution('derivative', 1, 1)", (1, 3), "practice_solution('linear', 1, 1) => Move everything to one side: 3*x + 21 = 0.\n"
     "This is a polynomial equation of degree 1 in x.\nRational roots (rational root theorem): -7.\nSolution: x = -7")
def practice_solution(topic, level=1, seed=1):
    return make_problem(topic, _int(level, "level", 1, 3), _int(seed, "seed", 0, 10 ** 9))["steps"]
