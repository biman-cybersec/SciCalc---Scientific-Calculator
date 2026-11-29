"""Symbolic maths functions: derivatives, integrals, simplification, equation solving, series and limits

Module 48 of 53.  The calculator functions of the symbolic engine (symbolic.py).  Expressions are written in quotes,
for example sym_diff('x^2*sin(x)'), and the answer comes back as exact text.  Angles are in radians.
"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "lib_symbolic"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import math
from fractions import Fraction
from typing import Any, Optional

from .errors import ArgumentError, CalcError, MathError
from .registry import register
from .lib_powers_rounding import _whole
from .lib_lists_matrices import _S
from .symbolic import (E_, I_, ONE, PI_, ZERO, add, cancel, diff, div, ev, expand, factor, factor_poly, fn, free, from_poly, is_int, mul, neg, num,
                       num_den, num_poly, p_divmod, parse, poly_coeffs, pow_, rational_roots, simplify, sub, subst, sym, to_str, _rational_form,
                       _primitive, _trim, rebuild, p_gcd)

CAT_SYM = "Symbolic Maths"


# ====================================================================== helpers
class NoAntiderivative(MathError):
    pass


def _var(e, var) -> str:
    """The variable to work with: the one given, the only one in the expression, or x."""
    if var is not None:
        if not isinstance(var, str) or not var.strip().strip("'\"").isidentifier():
            raise ArgumentError("the variable must be a name in quotes, such as 'x'")
        return var.strip().strip("'\"")
    vs = sorted(free(e))
    if len(vs) > 1:
        raise ArgumentError(f"the expression has several variables ({', '.join(vs)}): name the one to use, for example 'x'")
    return vs[0] if vs else "x"


def _wrapped(f):
    """Run a symbolic computation and turn Python errors into calculator errors."""
    def run(*a, **k):
        try:
            return f(*a, **k)
        except CalcError:
            raise
        except RecursionError:
            raise MathError("the expression is too deeply nested")
        except (ZeroDivisionError, OverflowError, ValueError):
            raise MathError("the calculation failed (division by zero or a value that is too large)")
    run.__name__ = f.__name__
    run.__doc__ = f.__doc__
    return run


# ====================================================================== integration
_BUDGET = [0]
_UW = sym("_u")


def _linear(u, v: str):
    """(a, b) when u = a*v + b with a and b free of v."""
    if v not in free(u):
        return None
    pc = poly_coeffs(u, v)
    if pc is None or set(pc) - {0, 1} or 1 not in pc:
        return None
    return pc[1], pc.get(0, ZERO)


def _quadratic(q, v: str):
    pc = poly_coeffs(q, v)
    if pc is None or set(pc) - {0, 1, 2} or 2 not in pc:
        return None
    return pc[2], pc.get(1, ZERO), pc.get(0, ZERO)


def _is_trig_pow(f, name):
    """(arg, exponent) for sin(u)^n style factors."""
    if f[0] == "f" and f[1] == name:
        return f[2], 1
    if f[0] == "^" and f[1][0] == "f" and f[1][1] == name and f[2][0] == "n":
        return f[1][2], f[2][1]
    return None


def _direct(e, v: str, log) -> Optional[Any]:
    x = sym(v)
    if e == x:
        return mul(num(Fraction(1, 2)), pow_(x, num(2)))
    if e[0] == "f":
        name, u = e[1], e[2]
        lin = _linear(u, v)
        if lin is None:
            return None
        a = lin[0]
        table = {
            "sin": lambda: neg(fn("cos", u)),
            "cos": lambda: fn("sin", u),
            "tan": lambda: neg(fn("ln", fn("abs", fn("cos", u)))),
            "sinh": lambda: fn("cosh", u),
            "cosh": lambda: fn("sinh", u),
            "tanh": lambda: fn("ln", fn("cosh", u)),
            "ln": lambda: sub(mul(u, fn("ln", u)), u),
            "atan": lambda: sub(mul(u, fn("atan", u)), mul(num(Fraction(1, 2)), fn("ln", add(pow_(u, num(2)), ONE)))),
            "asin": lambda: add(mul(u, fn("asin", u)), pow_(sub(ONE, pow_(u, num(2))), num(Fraction(1, 2)))),
            "acos": lambda: sub(mul(u, fn("acos", u)), pow_(sub(ONE, pow_(u, num(2))), num(Fraction(1, 2)))),
            "abs": lambda: mul(num(Fraction(1, 2)), u, fn("abs", u)),
        }
        return div(table[name](), a)
    if e[0] != "^":
        return None
    b, ex = e[1], e[2]
    if v not in free(ex):
        lin = _linear(b, v)
        if lin is not None:                                   # (a*x+b)^n
            a = lin[0]
            if ex == num(-1):
                return div(fn("ln", fn("abs", b)), a)
            return div(pow_(b, add(ex, ONE)), mul(add(ex, ONE), a))
        for name in ("sin", "cos", "tan"):                    # powers of trig functions
            t = _is_trig_pow(e, name)
            if t is not None and t[0] is not None and _linear(t[0], v) is not None:
                u, n = t
                a = (_linear(u, v) or (ONE, ZERO))[0]
                if n == 2 and name == "tan":
                    return div(sub(fn("tan", u), u), a)
                if n.denominator == 1 and n >= 2:
                    m = int(n)
                    pw = pow_(fn(name, u), num(m - 1))
                    if name == "sin":
                        first = neg(mul(pw, fn("cos", u)))
                    elif name == "cos":
                        first = mul(pw, fn("sin", u))
                    else:
                        first = div(pw, num(m - 1))
                        return add(div(first, a), neg(integrate(pow_(fn("tan", u), num(m - 2)), v, 1, log)))
                    return add(div(first, mul(num(m), a)), mul(num(Fraction(m - 1, m)), integrate(pow_(fn(name, u), num(m - 2)), v, 1, log)))
                if n == -2 and name == "cos":
                    return div(fn("tan", u), a)
                if n == -2 and name == "sin":
                    return div(neg(div(fn("cos", u), fn("sin", u))), a)
                if n == -1 and name == "cos":
                    return div(fn("ln", fn("abs", add(pow_(fn("cos", u), num(-1)), div(fn("sin", u), fn("cos", u))))), a)
                if n == -1 and name == "sin":
                    return div(fn("ln", fn("abs", fn("tan", div(u, num(2))))), a)
        t = _is_trig_pow(("^", ("f", "cosh", b[2]), ex), "cosh") if b[0] == "f" and b[1] == "cosh" else None
        if t is not None and ex == num(-2) and _linear(b[2], v) is not None:
            return div(fn("tanh", b[2]), (_linear(b[2], v) or (ONE, ZERO))[0])
        q = _quadratic(b, v)                                  # 1/sqrt(quadratic) and sqrt(quadratic)
        if q is not None and all(c[0] == "n" for c in q) and ex in (num(Fraction(-1, 2)), num(Fraction(1, 2))):
            A, B, C = (c[1] for c in q)
            inv = _inv_sqrt_quadratic(A, B, C, v)
            if ex == num(Fraction(-1, 2)):
                return inv
            sq = pow_(b, num(Fraction(1, 2)))
            return add(div(mul(add(mul(num(2 * A), x), num(B)), sq), num(4 * A)), mul(num((4 * A * C - B * B) / (8 * A)), inv))
        return None
    # exponentials: base^(a*x+b)
    lin = _linear(ex, v)
    if lin is not None and v not in free(b):
        a = lin[0]
        if b == E_:
            return div(e, a)
        return div(e, mul(a, fn("ln", b)))
    return None


def _inv_sqrt_quadratic(A: Fraction, B: Fraction, C: Fraction, v: str):
    x = sym(v)
    Q = add(mul(num(A), pow_(x, num(2))), mul(num(B), x), num(C))
    if A > 0:
        sa = pow_(num(A), num(Fraction(1, 2)))
        return div(fn("ln", fn("abs", add(x, num(B / (2 * A)), div(pow_(Q, num(Fraction(1, 2))), sa)))), sa)
    D = B * B - 4 * A * C
    if D <= 0:
        raise NoAntiderivative("no real antiderivative for this square root")
    return mul(pow_(num(-A), num(Fraction(-1, 2))), fn("asin", div(neg(add(mul(num(2 * A), x), num(B))), pow_(num(D), num(Fraction(1, 2))))))


def _exp_trig(e, v: str) -> Optional[Any]:
    """e^(p x + s) * sin(q x + r) and the cosine version."""
    if e[0] != "*" or len(e[1]) != 2:
        return None
    for f1, f2 in (e[1], e[1][::-1]):
        if f1[0] == "^" and f1[1] == E_ and f2[0] == "f" and f2[1] in ("sin", "cos"):
            l1, l2 = _linear(f1[2], v), _linear(f2[2], v)
            if l1 is None or l2 is None:
                continue
            p, q = l1[0], l2[0]
            den = add(pow_(p, num(2)), pow_(q, num(2)))
            if f2[1] == "sin":
                return div(mul(f1, sub(mul(p, f2), mul(q, fn("cos", f2[2])))), den)
            return div(mul(f1, add(mul(p, f2), mul(q, fn("sin", f2[2])))), den)
    return None


def _replace(e, g, w, v: str):
    """Replace g by w inside e, also catching powers of g and sin^2 = 1 - cos^2 style rewrites."""
    if e == g:
        return w
    k = e[0]
    if k in ("n", "s"):
        return e
    if g[0] == "^" and v not in free(g[1]) and k == "^" and e[1] == g[1] and v in free(e[2]):
        r = div(e[2], g[2])
        if r[0] == "n":
            return pow_(w, r)
    if g[0] == "f" and g[1] in ("sin", "cos") and k == "^" and e[1][0] == "f" and e[1][2] == g[2] and e[2][0] == "n":
        other = "cos" if g[1] == "sin" else "sin"
        if e[1][1] == other and e[2][1].denominator == 1 and e[2][1] > 0 and e[2][1] % 2 == 0:
            return pow_(sub(ONE, pow_(w, num(2))), num(e[2][1] / 2))
    return rebuild(e, lambda t: _replace(t, g, w, v))


def _candidates(e, v: str, out: list):
    k = e[0]
    if k in ("n", "s"):
        return
    if k == "f":
        if v in free(e[2]):
            if e[2] != sym(v):
                out.append(e[2])
            out.append(e)
    elif k == "^":
        if v in free(e[1]) and e[1] != sym(v):
            out.append(e[1])
        if v in free(e[2]) and v not in free(e[1]):
            if e[2] != sym(v):
                out.append(e[2])
            out.append(e)                                      # also try the whole power, such as e^x
    for c in (e[1] if k in ("+", "*") else (e[1:] if k == "^" else (e[2],))):
        if isinstance(c, tuple):
            _candidates(c, v, out)


def _usub(e, v: str, depth: int, log) -> Optional[Any]:
    cands: list = []
    _candidates(e, v, cands)
    seen = []
    for g in cands:
        if g in seen:
            continue
        seen.append(g)
        dg = diff(g, v)
        if dg == ZERO:
            continue
        q = _replace(div(e, dg), g, _UW, v)
        if v in free(q):
            q = _replace(expand(div(e, dg)), g, _UW, v)
            if v in free(q):
                continue
        try:
            inner = integrate(q, "_u", depth + 1, None)
        except MathError:
            continue
        if log is not None:
            log.append(f"Substitution u = {to_str(g)}, du = ({to_str(dg)}) d{v}.")
        return subst(inner, _UW, g)
    return None


def _parts(e, v: str, depth: int, log) -> Optional[Any]:
    facs = list(e[1]) if e[0] == "*" else [e]
    x = sym(v)
    order = []
    for f in facs:
        base = f[1] if f[0] == "^" and f[2][0] == "n" and f[2][1].denominator == 1 and f[2][1] > 0 else f
        if base[0] == "f" and base[1] in ("ln", "atan", "asin", "acos"):
            order.append(f)
    for f in facs:
        if f == x or (f[0] == "^" and f[1] == x and is_int(f[2]) and f[2][1] > 0):
            order.append(f)
    for u in order:
        rest = [f for f in facs if f is not u]
        dv = mul(*rest)
        try:
            V = integrate(dv, v, depth + 1, None)
            du = diff(u, v)
            tail = integrate(mul(V, du), v, depth + 1, None)
        except MathError:
            continue
        if log is not None:
            log.append(f"Integration by parts with u = {to_str(u)} and dv = ({to_str(dv)}) d{v}.")
        return sub(mul(u, V), tail)
    return None


def _trig_poly(e, v: str, depth: int, log) -> Optional[Any]:
    """sin^m cos^n with n even: write cos^2 = 1 - sin^2 and integrate term by term."""
    if e[0] != "*":
        return None
    for f in e[1]:
        t = _is_trig_pow(f, "cos")
        if t is not None and t[1].denominator == 1 and t[1] > 0 and t[1] % 2 == 0:
            u = t[0]
            rest = [g for g in e[1] if g is not f]
            new = expand(mul(*rest, pow_(sub(ONE, pow_(fn("sin", u), num(2))), num(t[1] / 2))))
            if new == e:
                return None
            if log is not None:
                log.append("Rewrite cos^2 as 1 - sin^2 and integrate term by term.")
            return integrate(new, v, depth + 1, None)
    return None


# ---------------------------------------------------------------- rational functions
def _solve_linear(rows: list, n: int) -> list:
    """Gauss elimination over fractions; rows are lists of n coefficients plus the right-hand side."""
    m = [r[:] for r in rows]
    piv = []
    r = 0
    for c in range(n):
        p = next((i for i in range(r, len(m)) if m[i][c] != 0), None)
        if p is None:
            continue
        m[r], m[p] = m[p], m[r]
        m[r] = [x / m[r][c] for x in m[r]]
        for i in range(len(m)):
            if i != r and m[i][c] != 0:
                f = m[i][c]
                m[i] = [a - f * b for a, b in zip(m[i], m[r])]
        piv.append(c)
        r += 1
    if len(piv) < n:
        raise NoAntiderivative("partial fractions failed")
    sol = [Fraction(0)] * n
    for i, c in enumerate(piv):
        sol[c] = m[i][n]
    return sol


def _rational(e, v: str, log) -> Optional[Any]:
    rf = _rational_form(e)
    if rf is None or rf[0] != v:
        return None
    _, pn, pd = rf
    if len(pd) < 2:
        return None
    x = sym(v)
    out = ZERO
    if len(pn) >= len(pd):
        q, pn = p_divmod(pn, pd)
        out = add(out, integrate(from_poly(q, v), v, 1, None))
    pn = _trim(pn)
    if not pn:
        return out
    lead = pd[-1]
    pn = [c / lead for c in pn]
    pd = [c / lead for c in pd]
    roots, rest = rational_roots(pd)
    if len(rest) not in (1, 3):
        raise NoAntiderivative("the denominator has factors this integrator cannot split")
    n = len(pd) - 1
    basis = []                                              # (polynomial, kind, data)
    for r, m in roots:
        for k in range(1, m + 1):
            den = [Fraction(1)]
            for _ in range(m - k):
                den = [a for a in den]
            # product of the other factors: pd / (x - r)^k
            quot = pd
            for _ in range(k):
                quot, _rem = p_divmod(quot, [-r, Fraction(1)])
            basis.append((quot, "lin", (r, k)))
    if len(rest) == 3:
        quot, _rem = p_divmod(pd, rest)
        basis.append((quot, "quad0", rest))
        basis.append((p_mul_x(quot), "quad1", rest))
    rows = []
    for j in range(n):
        rows.append([(b[0][j] if j < len(b[0]) else Fraction(0)) for b in basis] + [pn[j] if j < len(pn) else Fraction(0)])
    sol = _solve_linear(rows, len(basis))
    total = out
    quad_c = quad_b = Fraction(0)
    for (poly, kind, data), a in zip(basis, sol):
        if a == 0:
            continue
        if kind == "lin":
            r, k = data
            base = add(x, num(-r))
            total = add(total, mul(num(a), fn("ln", fn("abs", base)) if k == 1 else div(pow_(base, num(1 - k)), num(1 - k))))
        elif kind == "quad0":
            quad_c = a
        else:
            quad_b = a
    if quad_b or quad_c:
        c0, b0 = rest[0], rest[1]
        Q = from_poly(rest, v)
        # (B x + C)/Q  with B = quad_b, C = quad_c
        total = add(total, mul(num(quad_b / 2), fn("ln", Q)))
        K = quad_c - quad_b * b0 / 2
        if K:
            D = 4 * c0 - b0 * b0
            if D <= 0:
                raise NoAntiderivative("the quadratic factor is not irreducible")
            s = pow_(num(D), num(Fraction(1, 2)))
            total = add(total, mul(num(2 * K), pow_(s, num(-1)), fn("atan", div(add(mul(num(2), x), num(b0)), s))))
    if log is not None:
        log.append("Partial fractions.")
    return total


def p_mul_x(p):
    return [Fraction(0)] + list(p)


def integrate(e, v: str, depth: int = 0, log: Optional[list] = None) -> Any:
    _BUDGET[0] += 1
    if _BUDGET[0] > 4000 or depth > 7:
        raise NoAntiderivative("could not find an antiderivative")
    x = sym(v)
    if v not in free(e):
        return mul(e, x)
    if e[0] == "+":
        return add(*[integrate(t, v, depth, log) for t in e[1]])
    if e[0] == "*":
        const = [f for f in e[1] if v not in free(f)]
        if const:
            return mul(*const, integrate(mul(*[f for f in e[1] if v in free(f)]), v, depth, log))
    for attempt in (_direct, _exp_trig_wrap, _rational_wrap, _usub, _parts, _trig_poly):
        r = _direct(e, v, log) if attempt is _direct else attempt(e, v, depth, log)   # type: ignore[call-arg]
        if r is not None:
            return r
    ex = expand(e)
    if ex != e:
        return integrate(ex, v, depth + 1, log)
    raise NoAntiderivative("could not find an antiderivative")


def _exp_trig_wrap(e, v, depth, log):
    return _exp_trig(e, v)


def _rational_wrap(e, v, depth, log):
    return _rational(e, v, log)


def _check(F, e, v: str) -> bool:
    """Differentiate the antiderivative and compare with the integrand at a few points."""
    d = diff(F, v)
    good = 0
    others = {name: 1.37 + 0.21 * i for i, name in enumerate(sorted((free(F) | free(e)) - {v}))}      # other letters get arbitrary values
    for t in (0.37, 1.31, 2.17, -0.61, 3.4, 0.83):
        try:
            a, b = ev(d, {v: t, **others}), ev(e, {v: t, **others})
        except CalcError:
            continue
        except (ZeroDivisionError, OverflowError, ValueError):
            continue
        if isinstance(a, complex) or isinstance(b, complex) or not (math.isfinite(a) and math.isfinite(b)):
            continue
        if abs(a - b) > 1e-6 * max(1.0, abs(b)):
            return False
        good += 1
    return good >= 1


def antiderivative(e, v: str, log: Optional[list] = None) -> Any:
    _BUDGET[0] = 0
    mine: list = []
    F = integrate(e, v, 0, mine)
    F = _tidy(F)
    if not _check(F, e, v):
        raise NoAntiderivative("could not find an antiderivative")
    if log is not None:
        log.extend(mine)
    return F


def _tidy(F):
    try:
        return simplify(F) if len(to_str(F)) < 400 else F
    except CalcError:
        return F


# ====================================================================== equations
def _count(e, v: str) -> int:
    if e == sym(v):
        return 1
    if e[0] in ("n", "s"):
        return 0
    if e[0] == "f":
        return _count(e[2], v)
    return sum(_count(t, v) for t in (e[1] if e[0] in ("+", "*") else e[1:]))


def _isolate(lhs, rhs, v: str) -> list:
    """Solve lhs = rhs when v appears once in lhs, by undoing one operation at a time."""
    if lhs == sym(v):
        return [rhs]
    k = lhs[0]
    if k == "+":
        mine = [t for t in lhs[1] if v in free(t)]
        rest = [t for t in lhs[1] if v not in free(t)]
        return _isolate(mine[0], sub(rhs, add(*rest)), v)
    if k == "*":
        mine = [t for t in lhs[1] if v in free(t)]
        rest = [t for t in lhs[1] if v not in free(t)]
        if len(mine) != 1:
            raise MathError("cannot isolate the unknown")
        return _isolate(mine[0], div(rhs, mul(*rest)), v)
    if k == "^":
        b, ex = lhs[1], lhs[2]
        if v in free(ex):
            if v in free(b):
                raise MathError("cannot isolate the unknown")
            return _isolate(ex, div(fn("ln", rhs), fn("ln", b)), v)
        out = []
        if ex[0] == "n" and ex[1].denominator == 1 and ex[1] % 2 == 0:
            r = pow_(rhs, div(ONE, ex))
            for cand in (r, neg(r)):
                out += _isolate(b, cand, v)
            return out
        return _isolate(b, pow_(rhs, div(ONE, ex)), v)
    name, u = lhs[1], lhs[2]
    if name == "ln":
        return _isolate(u, pow_(E_, rhs), v)
    if name == "sin":
        a = fn("asin", rhs)
        return _isolate(u, a, v) + _isolate(u, sub(PI_, a), v)
    if name == "cos":
        a = fn("acos", rhs)
        return _isolate(u, a, v) + _isolate(u, neg(a), v)
    if name == "tan":
        return _isolate(u, fn("atan", rhs), v)
    if name == "atan":
        return _isolate(u, fn("tan", rhs), v)
    if name == "asin":
        return _isolate(u, fn("sin", rhs), v)
    if name == "acos":
        return _isolate(u, fn("cos", rhs), v)
    if name == "sinh" or name == "cosh" or name == "tanh":
        raise MathError("cannot isolate the unknown")
    if name == "abs":
        return _isolate(u, rhs, v) + _isolate(u, neg(rhs), v)
    raise MathError("cannot isolate the unknown")


def _durand_kerner(p: list) -> list:
    n = len(p) - 1
    c = [float(a) / float(p[-1]) for a in p]
    roots = [(0.4 + 0.9j) ** k for k in range(n)]
    for _ in range(500):
        change = 0.0
        for i in range(n):
            val = sum(c[k] * roots[i] ** k for k in range(n + 1))
            den = 1
            for j in range(n):
                if j != i:
                    den *= roots[i] - roots[j]
            if den == 0:
                den = 1e-12
            step = val / den
            roots[i] -= step
            change = max(change, abs(step))
        if change < 1e-14:
            break
    return roots


def _numeric_scan(f, v: str) -> list:
    """Real roots of f(v) = 0 between -100 and 100 by sign changes and bisection."""
    out = []
    steps = 4000
    prev_x: Any = None
    prev_y: Any = None
    for i in range(steps + 1):
        x = -100 + 200 * i / steps
        try:
            y = ev(f, {v: x})
            y = y.real if isinstance(y, complex) and abs(y.imag) < 1e-12 else y
            if isinstance(y, complex) or not math.isfinite(y):
                raise ValueError
        except (CalcError, ValueError, ZeroDivisionError, OverflowError):
            prev_x, prev_y = None, None
            continue
        if y == 0:
            out.append(x)
        elif prev_y is not None and prev_y * y < 0 and abs(prev_y) + abs(y) < 1e6:
            a, b, fa = float(prev_x), x, float(prev_y)
            for _ in range(80):
                m = (a + b) / 2
                fm: Any = ev(f, {v: m})
                if fa * fm <= 0:
                    b = m
                else:
                    a, fa = m, fm
            r = (a + b) / 2
            try:
                if abs(ev(f, {v: r})) < 1e-6:                # a jump across a pole is not a root
                    out.append(r)
            except (CalcError, ValueError, ZeroDivisionError, OverflowError):
                pass
        prev_x, prev_y = x, y
    return out


def solve_equation(eq: str, v: Optional[str], log: Optional[list] = None):
    """(variable, [solution expressions or floats], exact?)"""
    if not isinstance(eq, str):
        raise ArgumentError("this needs an equation in quotes, such as 'x^2-5x+6=0'")
    text = eq.strip().strip("'\"")
    if text.count("=") > 1:
        raise ArgumentError("an equation has one '=' sign")
    if "=" in text:
        left, right = text.split("=")
        f = sub(parse(left), parse(right))
    else:
        f = parse(text)
    v = _var(f, v)
    if v not in free(f):
        raise MathError(f"the equation does not contain {v}")
    if log is not None:
        log.append(f"Move everything to one side: {to_str(f)} = 0.")
    n, d = num_den(f)
    n = expand(n)
    pc = poly_coeffs(n, v)
    sols: list = []
    exact = True
    if pc is not None:
        deg = max(pc) if pc else -1
        if deg < 1:
            raise MathError("every value of " + v + " is a solution" if deg < 0 else "the equation has no solution")
        if log is not None:
            log.append(f"This is a polynomial equation of degree {deg} in {v}.")
        numeric = num_poly(n, v)
        if numeric is not None:
            roots, rest = rational_roots(numeric)
            for r, m in roots:
                sols.append(num(r))
            if roots and log is not None:
                log.append("Rational roots (rational root theorem): " + ", ".join(to_str(num(r)) for r, _ in roots) + ".")
            if len(rest) == 3:
                sols += _quadratic_roots(rest[2], rest[1], rest[0], log)
            elif len(rest) > 3:
                exact = False
                for z in _durand_kerner(rest):
                    sols.append(z.real if abs(z.imag) < 1e-9 else z)
                if log is not None:
                    log.append("The remaining factor has no simple closed form, so its roots are found numerically.")
        elif deg == 1:
            sols.append(div(neg(pc.get(0, ZERO)), pc[1]))
            if log is not None:
                log.append(f"Linear: {v} = -c0/c1.")
        elif deg == 2:
            sols += _quadratic_roots(pc[2], pc.get(1, ZERO), pc.get(0, ZERO), log)
        else:
            raise MathError("this equation has symbolic coefficients and is of too high a degree to solve exactly")
    elif _count(f, v) == 1:
        if log is not None:
            log.append(f"{v} occurs once, so undo the operations one at a time.")
        sols = _isolate(f, ZERO, v)
    else:
        exact = False
        if log is not None:
            log.append("No algebraic method applies; searching for real roots numerically between -100 and 100.")
        sols = list(_numeric_scan(f, v))
        if not sols:
            raise MathError("no solution found (searched -100 to 100)")
    keep = []
    for s_ in sols:
        if isinstance(s_, tuple):
            try:
                if d != ONE and abs(ev(d, {v: ev(s_)})) < 1e-12:
                    continue
            except (CalcError, ZeroDivisionError, ValueError, OverflowError):
                pass
            if s_ not in keep:
                keep.append(s_)
        else:
            if s_ not in keep:
                keep.append(s_)
    return v, keep, exact


def _quadratic_roots(a, b, c, log) -> list:
    a, b, c = (num(t) if isinstance(t, Fraction) else t for t in (a, b, c))
    D = sub(pow_(b, num(2)), mul(num(4), a, c))
    if log is not None:
        log.append(f"Quadratic a*x^2 + b*x + c with a = {to_str(a)}, b = {to_str(b)}, c = {to_str(c)}.")
        log.append(f"Discriminant D = b^2 - 4ac = {to_str(D)}.")
    if D[0] == "n" and D[1] < 0:
        root = mul(I_, pow_(num(-D[1]), num(Fraction(1, 2))))
        if log is not None:
            log.append("D is negative, so the roots are complex: x = (-b +/- i*sqrt(-D))/(2a).")
    else:
        root = pow_(D, num(Fraction(1, 2)))
        if log is not None:
            log.append("x = (-b +/- sqrt(D))/(2a).")
    two_a = mul(num(2), a)
    out = [div(add(neg(b), root), two_a)]
    if D != ZERO:
        out.append(div(sub(neg(b), root), two_a))
    if D[0] == "n" and D[1] >= 0 and a[0] == "n" and b[0] == "n":     # (-2 + 4*sqrt(2))/2 -> -1 + 2*sqrt(2)
        out = [expand(t) for t in out]
    return out


def _fmt_solutions(v: str, sols: list, exact: bool) -> str:
    if not sols:
        return "no solution"
    parts = []
    for s_ in sols:
        if isinstance(s_, tuple):
            text = to_str(s_)
            if not exact or any(c in text for c in ()):
                pass
            parts.append(f"{v} = {text}")
        elif isinstance(s_, complex):
            parts.append(f"{v} = {_cx(s_)}")
        else:
            parts.append(f"{v} = {_flt(s_)}")
    return ", ".join(parts)


def _flt(x: float) -> str:
    s = f"{x:.10g}"
    return "0" if s in ("-0", "0") else s


def _cx(z: complex) -> str:
    re_, im_ = _flt(z.real), _flt(abs(z.imag))
    return f"{re_}{'-' if z.imag < 0 else '+'}{im_}i" if re_ != "0" else f"{'-' if z.imag < 0 else ''}{im_}i"


# ====================================================================== limits and series
def _limit(e, v: str, point, log: Optional[list] = None, depth: int = 0):
    n, d = num_den(e)
    if depth > 8:
        raise MathError("the limit could not be found")
    try:
        n0, d0 = subst(n, sym(v), point), subst(d, sym(v), point)
    except MathError:
        n0 = d0 = None
    if n0 is not None and d0 != ZERO:
        return div(n0, d0)
    if n0 is not None and n0 == ZERO and d0 == ZERO:
        if log is not None:
            log.append("0/0: apply L'Hopital's rule (differentiate numerator and denominator).")
        return _limit(div(diff(n, v), diff(d, v)), v, point, log, depth + 1)
    if n0 is not None and n0 != ZERO:
        raise MathError("the limit is infinite or does not exist")
    raise MathError("the limit could not be found")


def taylor(e, v: str, a, order: int) -> Any:
    total = ZERO
    d = e
    fact = 1
    for k in range(order + 1):
        c = subst(d, sym(v), a)
        if k:
            fact *= k
        if c != ZERO:
            total = add(total, mul(div(c, num(fact)), pow_(sub(sym(v), a), num(k))))
        d = diff(d, v)
        if d == ZERO:
            break
    return total


# ====================================================================== registered functions
def _sf(name, desc, args, example, **kw):
    return register(name, CAT_SYM, desc, args, example=example, exact=True, **kw)


def _result(e) -> str:
    return to_str(e)


@_sf("sym_diff", "Exact derivative as text (radians): sym_diff('x^2*sin(x)') or sym_diff('x^4', 'x', 2) for the 2nd derivative", (1, 3),
     "sym_diff('x^2*sin(x)') => x^2*cos(x) + 2*x*sin(x)")
@_wrapped
def sym_diff(f, var=None, order=1):
    e = parse(f)
    v = _var(e, var)
    n = _whole(_S(order), "order")
    if not 1 <= n <= 10:
        raise ArgumentError("order must be 1 to 10")
    for _ in range(n):
        e = diff(e, v)
    return _result(simplify(e))


@_sf("sym_diff_steps", "Derivative with the rules used, step by step: sym_diff_steps('x*sin(x)')", (1, 2),
     "sym_diff_steps('x^2') => d/dx of x^2:\nPower rule: d/dx x^n = n*x^(n-1) with n = 2.\nResult: 2*x")
@_wrapped
def sym_diff_steps(f, var=None):
    e = parse(f)
    v = _var(e, var)
    log: list = []
    r = diff(e, v, log)
    return "\n".join([f"d/d{v} of {to_str(e)}:"] + log + [f"Result: {to_str(simplify(r))}"])


@_sf("sym_integ", "Exact indefinite integral as text (no + C): sym_integ('x*e^x'); the variable is optional", (1, 2),
     "sym_integ('x*e^x') => x*e^x - e^x")
@_wrapped
def sym_integ(f, var=None):
    e = parse(f)
    v = _var(e, var)
    return _result(antiderivative(e, v))


@_sf("sym_integ_steps", "Indefinite integral with the methods used: sym_integ_steps('x*cos(x)')", (1, 2),
     "sym_integ_steps('2*x*cos(x^2)') => Integral of 2*x*cos(x^2):\nSubstitution u = x^2, du = (2*x) dx.\nResult: sin(x^2) + C")
@_wrapped
def sym_integ_steps(f, var=None):
    e = parse(f)
    v = _var(e, var)
    log: list = []
    F = antiderivative(e, v, log)
    return "\n".join([f"Integral of {to_str(e)}:"] + log + [f"Result: {to_str(F)} + C"])


@_sf("sym_definite", "Exact definite integral: sym_definite('x^2', 0, 3); limits can be expressions such as 'pi'", (3, 4),
     "sym_definite('x^2', 0, 3) => 9")
@_wrapped
def sym_definite(f, a, b, var=None):
    e = parse(f)
    v = _var(e, var)
    lo = parse(a) if isinstance(a, str) else num(Fraction(str(a)) if not isinstance(a, int) else a)
    hi = parse(b) if isinstance(b, str) else num(Fraction(str(b)) if not isinstance(b, int) else b)
    F = antiderivative(e, v)
    x = sym(v)
    try:
        r = sub(subst(F, x, hi), subst(F, x, lo))
    except MathError:
        raise MathError("the integrand is not defined at an end point (improper integral)")
    for t in (lo, hi):                                      # reject a singularity inside the range
        pass
    try:
        lo_f, hi_f = float(ev(lo).real), float(ev(hi).real)
        lo_f, hi_f = min(lo_f, hi_f), max(lo_f, hi_f)
        for i in range(1, 400):
            val = ev(e, {v: lo_f + (hi_f - lo_f) * i / 400})
            if isinstance(val, complex) and abs(val.imag) > 1e-9 or (not isinstance(val, complex) and not math.isfinite(val)):
                raise MathError("the integrand is not defined everywhere between the limits")
            if not isinstance(val, complex) and abs(val) > 1e8:
                raise MathError("the integral is improper (the integrand blows up between the limits)")
    except (CalcError, ZeroDivisionError, ValueError, OverflowError) as err:
        if isinstance(err, MathError):
            raise
        raise MathError("the integrand is not defined everywhere between the limits")
    return _result(simplify(r))


@_sf("sym_simplify", "Simplify an expression exactly: sym_simplify('(x^2-1)/(x-1)')", 1,
     "sym_simplify('(x^2-1)/(x-1)') => x + 1")
@_wrapped
def sym_simplify(f):
    return _result(simplify(parse(f)))


@_sf("sym_expand", "Multiply out brackets: sym_expand('(x+1)^3')", 1, "sym_expand('(x+1)^3') => x^3 + 3*x^2 + 3*x + 1")
@_wrapped
def sym_expand(f):
    return _result(expand(parse(f)))


@_sf("sym_factor", "Factor an expression: sym_factor('x^2-5x+6') (whole-number roots, common factors, fractions)", 1,
     "sym_factor('x^2-5*x+6') => (x - 2)*(x - 3)")
@_wrapped
def sym_factor(f):
    return _result(factor(parse(f)))


@_sf("sym_solve", "Solve an equation exactly (or numerically when needed): sym_solve('x^2-5x+6=0'); the variable is optional", (1, 2),
     "sym_solve('x^2-5*x+6=0') => x = 2, x = 3")
@_wrapped
def sym_solve(eq, var=None):
    v, sols, exact = solve_equation(eq, var)
    return _fmt_solutions(v, sols, exact)


@_sf("sym_solve_steps", "Solve an equation and show the method: sym_solve_steps('x^2+x-6=0')", (1, 2),
     "sym_solve_steps('2*x+4=0') => Move everything to one side: 2*x + 4 = 0.\nThis is a polynomial equation of degree 1 in x.\nRational roots (rational root theorem): -2.\nSolution: x = -2")
@_wrapped
def sym_solve_steps(eq, var=None):
    log: list = []
    v, sols, exact = solve_equation(eq, var, log)
    return "\n".join(log + ["Solution: " + _fmt_solutions(v, sols, exact)])


@_sf("sym_subs", "Substitute a value or expression for a variable and simplify: sym_subs('x^2+1', 'x', '2*a')", (3, 3),
     "sym_subs('x^2+1', 'x', 3) => 10")
@_wrapped
def sym_subs(f, var, value):
    e = parse(f)
    v = _var(e, var)
    val = parse(value) if isinstance(value, str) else num(Fraction(str(value)) if not isinstance(value, int) else value)
    return _result(simplify(subst(e, sym(v), val)))


@_sf("sym_taylor", "Taylor polynomial of given order around a point: sym_taylor('e^x', 0, 4); optional variable", (3, 4),
     "sym_taylor('e^x', 0, 3) => x^3/6 + x^2/2 + x + 1")
@_wrapped
def sym_taylor(f, point, order, var=None):
    e = parse(f)
    v = _var(e, var)
    n = _whole(_S(order), "order")
    if not 0 <= n <= 20:
        raise ArgumentError("order must be 0 to 20")
    a = parse(point) if isinstance(point, str) else num(Fraction(str(point)) if not isinstance(point, int) else point)
    return _result(taylor(e, v, a, n))


@_sf("sym_limit", "Exact limit at a point (uses L'Hopital's rule): sym_limit('sin(x)/x', 0); optional variable", (2, 3),
     "sym_limit('sin(x)/x', 0) => 1")
@_wrapped
def sym_limit(f, point, var=None):
    e = parse(f)
    v = _var(e, var)
    a = parse(point) if isinstance(point, str) else num(Fraction(str(point)) if not isinstance(point, int) else point)
    return _result(simplify(_limit(e, v, a)))


@_sf("sym_eval", "Numeric value of a symbolic expression with variables given as pairs: sym_eval('x^2+y', 'x', 3, 'y', 1)", (1, None),
     "sym_eval('x^2+y', 'x', 3, 'y', 1) => 10")
def sym_eval(f, *pairs):
    try:
        e = parse(f)
        if len(pairs) % 2:
            raise ArgumentError("give the variables as name, value pairs")
        env = {}
        for i in range(0, len(pairs), 2):
            name = pairs[i]
            if not isinstance(name, str):
                raise ArgumentError("a variable name must be in quotes, such as 'x'")
            env[name.strip().strip("'\"")] = float(_S(pairs[i + 1]))
        r = ev(e, env)
    except CalcError:
        raise
    except (ZeroDivisionError, OverflowError, ValueError):
        raise MathError("the value could not be calculated")
    if isinstance(r, complex):
        return r if abs(r.imag) > 1e-12 else r.real
    return r
