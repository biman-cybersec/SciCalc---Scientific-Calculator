"""Sprint 2A: numerical methods and differential equations

Module 21 of 53.  Taken from lines 5976-6284 of the original single-file calculator.py.
Every name used here is imported explicitly from the module that defines it.
"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "lib_numerical"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import ast
import math
import operator

from .errors import ArgumentError, CalcError
from .registry import register
from .lib_regression import _parse_numeric_args

# ==============================================================================
# SPRINT 2 - BATCH 2A: NUMERICAL METHODS & DIFFERENTIAL EQUATIONS (EXPANDED)
# ==============================================================================

CAT_NUMERICAL = "Numerical Methods & ODEs"


def _eval_expr(expr_str, variables):
    """Universal helper evaluator compatible with SciCalc's parser & selftest."""
    if callable(expr_str):
        if "y" in variables:
            return float(expr_str(variables["x"], variables["y"]))  # pyright: ignore[reportArgumentType]
        return float(expr_str(variables["x"]))  # pyright: ignore[reportArgumentType]

    if hasattr(expr_str, "eval") and callable(expr_str.eval):
        return float(expr_str.eval(variables))  # pyright: ignore[reportArgumentType]

    cleaned = str(expr_str).strip().strip("'\"")
    cleaned = cleaned.replace("^", "**").replace("×", "*").replace("÷", "/")
    try:
        return float(_safe_eval(cleaned, variables))
    except Exception:
        raise ValueError("Math ERROR")


_SAFE_FUNCS = {
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "asin": math.asin, "acos": math.acos, "atan": math.atan,
    "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
    "exp": math.exp, "log": math.log, "ln": math.log, "log10": math.log10,
    "sqrt": math.sqrt, "abs": abs,
}
_SAFE_CONSTS = {"pi": math.pi, "e": math.e}
_BIN_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
            ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod}


def _safe_eval(text, variables):
    """Evaluate a plain maths expression by walking its syntax tree. Only numbers, the given variable names,
    pi and e, + - * / ** %, and the listed functions are allowed, so nothing else can run (no attributes,
    no indexing, no comprehensions). All numbers are floats, so a huge power overflows instead of hanging."""
    tree = ast.parse(text, mode="eval")

    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id in variables:
                return float(variables[node.id])
            if node.id in _SAFE_CONSTS:
                return _SAFE_CONSTS[node.id]
            raise ValueError("unknown name")
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            v = walk(node.operand)
            return v if isinstance(node.op, ast.UAdd) else -v
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            return float(_BIN_OPS[type(node.op)](walk(node.left), walk(node.right)))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS
                and not node.keywords and len(node.args) in (1, 2)):
            return float(_SAFE_FUNCS[node.func.id](*[walk(a) for a in node.args]))
        raise ValueError("not allowed")

    return walk(tree)


def _whole(value, what, minimum=1, maximum=200000):
    """An integer argument: 10 and 10.0 are fine, 10.5 is an error (it used to be cut to 10 without a word)."""
    v = float(value)
    if not math.isfinite(v) or v != int(v):
        raise ArgumentError(f"{what} must be a whole number")
    if int(v) < minimum:
        raise ArgumentError(f"{what} must be at least {minimum}")
    if int(v) > maximum:
        raise ArgumentError(f"{what} must be at most {maximum}")
    return int(v)


def _equally_spaced(x_pts):
    """The common step of the x values, or an error: Newton's difference formulas need equal spacing."""
    h = x_pts[1] - x_pts[0]
    if h == 0:
        raise ArgumentError("the x values must be different")
    if any(abs((x_pts[i + 1] - x_pts[i]) - h) > 1e-9 * max(abs(h), 1e-300) for i in range(len(x_pts) - 1)):
        raise ArgumentError("the x values are not equally spaced (use lagrange_interpolation or newton_divided_diff)")
    return h


@register("root_bisection", CAT_NUMERICAL, "Find root of an expression string within interval [a, b] using Bisection method", args=(3, 5), exact=True, example="root_bisection('x^3 - x - 2', 1, 2) => 1.52137959")
def root_bisection(expr_str, a, b, tol=1e-7, max_iter=100):
    a, b, tol = float(a), float(b), float(tol)
    max_iter = _whole(max_iter, "max_iter")

    if not (math.isfinite(a) and math.isfinite(b) and math.isfinite(tol) and tol > 0 and a != b):
        raise ArgumentError("need a finite interval with a different from b, and tol > 0")
    fa = _eval_expr(expr_str, {"x": a})
    fb = _eval_expr(expr_str, {"x": b})
    if a > b:
        a, b = b, a
        fa, fb = fb, fa
    if fa == 0:
        return a
    if fb == 0:
        return b
    if fa * fb > 0:
        raise ValueError("Math ERROR: Root not bracketed")

    # converge on the width of the bracket (not on how small f looks: f may be tiny everywhere, such as 1e-12*(x-1))
    for _ in range(max_iter):
        c = (a + b) / 2.0
        fc = _eval_expr(expr_str, {"x": c})
        if fc == 0 or (b - a) / 2.0 <= tol * max(1.0, abs(c)):
            return c
        if fa * fc < 0:
            b, fb = c, fc
        else:
            a, fa = c, fc
    raise ValueError("Math ERROR: did not converge within max_iter steps")


@register("root_newton", CAT_NUMERICAL, "Find root using Newton-Raphson method given expression and initial guess x0", args=(2, 4), exact=True, example="root_newton('x^2 - 4', 3) => 2")
def root_newton(expr_str, x0, tol=1e-7, max_iter=100):
    x0, tol = float(x0), float(tol)
    max_iter = _whole(max_iter, "max_iter")
    if not (math.isfinite(x0) and math.isfinite(tol) and tol > 0):
        raise ArgumentError("need a finite start value and tol > 0")

    def f(x_val):
        return _eval_expr(expr_str, {"x": x_val})

    def df(x_val):
        d, d_err = _ridders(expr_str, x_val)
        if d_err > 0.1 * abs(d) and d_err > 1e-6 * max(1.0, abs(f(x_val))):   # the slope is lost in noise: do not divide by it
            raise ValueError("Math ERROR: derivative too uncertain")
        return d

    x = x0
    f_start = abs(f(x0))
    for _ in range(max_iter):
        fx = f(x)
        if fx == 0:
            return x
        dfx = df(x)
        if dfx == 0 or not math.isfinite(dfx):
            raise ValueError("Math ERROR: Derivative zero")
        step = fx / dfx
        x = x - step
        if not math.isfinite(x):
            raise ValueError("Math ERROR: did not converge")
        if abs(step) <= tol * max(1.0, abs(x)):
            # a small step is only convincing if f really is small there compared with where we started
            if abs(f(x)) <= max(f_start, 1e-300) * 1e-3 or abs(f(x)) <= tol:
                return x
    raise ValueError("Math ERROR: did not converge within max_iter steps")


# ---- derivatives and integrals that report how accurate they are ----

_EPS = 2.220446049250313e-16
_DOMAIN_ERRORS = (ValueError, ArithmeticError, CalcError)       # a function that cannot be evaluated at a point (ArithmeticError covers overflow, 1/0 and the calculator's MathError)


def _ridders(expr_str, x):
    return ridders_fn(lambda t: _eval_expr(expr_str, {"x": t}), x)


def ridders_fn(f, x):
    """Derivative by Ridders' method with an error estimate.

    The right first step depends on the function: a fast wiggle such as sin(1000x) needs a tiny one, and a huge step can
    skip over the wiggles and look deceptively smooth.  So runs from several starting steps are compared.  A run counts
    as trustworthy when its own error estimate is small and another run agrees with it; the answer comes from the smallest
    trustworthy step (the derivative is the limit as the step shrinks), taking the best-estimated run that agrees with it.
    If no run is trustworthy, the error reported is the full spread of the runs, so a wrong derivative never looks precise.
    Returns (derivative, estimated absolute error)."""
    scale = max(1.0, abs(x))
    steps = [r * scale for r in (0.1, 0.01, 1e-3, 1e-4)] + [h for h in (1e-2, 1e-3, 1e-5, 1e-7) if h < 0.1 * scale]
    runs = []                                        # (h0, derivative, error estimate)
    for h0 in steps:
        try:
            runs.append((h0,) + _ridders_from(f, x, h0))
        except _DOMAIN_ERRORS:
            continue
    if not runs:
        raise ValueError("Math ERROR: cannot evaluate the function near x")

    def agree(r1, r2):
        return abs(r1[1] - r2[1]) <= 10.0 * (r1[2] + r2[2]) + 1e-9 * abs(r1[1])

    good = [r for r in runs if r[2] <= 1e-6 * max(1.0, abs(r[1])) and any(o is not r and agree(r, o) for o in runs)]
    if good:
        lead = min(good, key=lambda r: r[0])
        group = [r for r in good if agree(r, lead)]
        best = min(group, key=lambda r: r[2])
        return best[1], max([best[2]] + [abs(r[1] - best[1]) for r in group])
    best = min(runs, key=lambda r: r[2])
    return best[1], max([best[2]] + [abs(r[1] - best[1]) for r in runs])


def _ridders_from(f, x, h):
    """One Ridders run (central differences at steps h, h/1.4, ..., extrapolated like a Neville table)."""
    for _ in range(12):
        try:
            f(x + h)
            f(x - h)
            break
        except _DOMAIN_ERRORS:
            h /= 10.0
    else:
        raise ValueError("Math ERROR: cannot evaluate the function near x")
    con, con2, ntab = 1.4, 1.96, 10
    a = [[0.0] * ntab for _ in range(ntab)]
    a[0][0] = (f(x + h) - f(x - h)) / (2.0 * h)
    best, err = a[0][0], float("inf")
    fmax = max(abs(f(x + h)), abs(f(x - h)), 1e-300)
    h_best = h
    for i in range(1, ntab):
        h /= con
        a[0][i] = (f(x + h) - f(x - h)) / (2.0 * h)
        fac = con2
        for j in range(1, i + 1):
            a[j][i] = (a[j - 1][i] * fac - a[j - 1][i - 1]) / (fac - 1.0)
            fac *= con2
            errt = max(abs(a[j][i] - a[j - 1][i]), abs(a[j][i] - a[j - 1][i - 1]))
            if errt <= err:
                err, best, h_best = errt, a[j][i], h
        if abs(a[i][i] - a[i - 1][i - 1]) >= 2.0 * err:      # the table has started to get worse (rounding noise): stop
            break
    return best, err + 4.0 * _EPS * fmax / h_best            # plus the rounding noise of the function values themselves


@register("num_derivative", CAT_NUMERICAL, "Derivative of an expression in x at a point, by Ridders' extrapolation (about 10 digits; trig in RADIANS, unlike deriv_n which follows the angle mode); num_derivative_error gives the error estimate", args=2, exact=True, example="num_derivative('x^3', 2) => 12")
def num_derivative(expr_str, x):
    return _ridders(expr_str, float(x))[0]


@register("num_derivative_error", CAT_NUMERICAL, "Estimated absolute error of num_derivative(expr, x)", args=2, exact=True, example="num_derivative_error('5', 1) => 6.217248938×10^-14")
def num_derivative_error(expr_str, x):
    return _ridders(expr_str, float(x))[1]


_GK_X = (0.991455371120812639206854697526329, 0.949107912342758524526189684047851, 0.864864423359769072789712788640926,
         0.741531185599394439863864773280788, 0.586087235467691130294144838258730, 0.405845151377397166906606412076961,
         0.207784955007898467600689403773245, 0.0)
_GK_WK = (0.022935322010529224963732008058970, 0.063092092629978553290700663189204, 0.104790010322250183839876322541518,
          0.140653259715525918745189590510238, 0.169004726639267902826583426598550, 0.190350578064785409913256402421014,
          0.204432940075298892414161999234649, 0.209482141084727828012999174891714)
_GK_WG = (0.129484966168869693270611432679082, 0.279705391489276667901467771423780, 0.381830050505118944950369775488975,
          0.417959183673469387755102040816327)


def _gk15(f, a, b):
    """Gauss-Kronrod 7/15 rule on [a, b]: returns (integral estimate, error estimate), as in QUADPACK."""
    c, hl = 0.5 * (a + b), 0.5 * (b - a)
    fc = f(c)
    resk = _GK_WK[7] * fc
    resg = _GK_WG[3] * fc
    resabs = abs(resk)
    vals = []
    for j in range(7):
        dx = hl * _GK_X[j]
        f1, f2 = f(c - dx), f(c + dx)
        vals.append((f1, f2))
        resk += _GK_WK[j] * (f1 + f2)
        resabs += _GK_WK[j] * (abs(f1) + abs(f2))
        if j % 2 == 1:
            resg += _GK_WG[j // 2] * (f1 + f2)
    reskh = resk * 0.5
    resasc = _GK_WK[7] * abs(fc - reskh) + sum(_GK_WK[j] * (abs(vals[j][0] - reskh) + abs(vals[j][1] - reskh)) for j in range(7))
    result, resabs, resasc = resk * hl, resabs * abs(hl), resasc * abs(hl)
    err = abs((resk - resg) * hl)
    if resasc != 0.0 and err != 0.0:
        err = resasc * min(1.0, (200.0 * err / resasc) ** 1.5)
    if resabs > 2.2250738585072014e-308 / (50.0 * _EPS):
        err = max(50.0 * _EPS * resabs, err)
    return result, err


def _adaptive(expr_str, a, b, rtol, atol, limit=200):
    """Adaptive Gauss-Kronrod integration: keep splitting the interval with the biggest error until the total error is
    within max(atol, rtol * |integral|).  Returns (integral, estimated absolute error)."""
    a, b, rtol, atol = float(a), float(b), float(rtol), float(atol)
    if not (math.isfinite(a) and math.isfinite(b) and math.isfinite(rtol) and math.isfinite(atol) and rtol >= 0 and atol >= 0 and (rtol > 0 or atol > 0)):
        raise ArgumentError("need finite limits and tolerances (rtol or atol above 0)")
    if a == b:
        return 0.0, 0.0

    def f(t):
        return _eval_expr(expr_str, {"x": t})

    parts = [(a, b) + _gk15(f, a, b)]
    while True:
        total = math.fsum(p[2] for p in parts)
        err = math.fsum(p[3] for p in parts)
        if err <= max(atol, rtol * abs(total)):
            return total, err
        if len(parts) >= limit:
            raise ValueError("Math ERROR: did not converge (the function may have a singularity or jump inside the interval)")
        worst = max(range(len(parts)), key=lambda i: parts[i][3])
        lo, hi, _, _ = parts.pop(worst)
        mid = 0.5 * (lo + hi)
        if mid <= lo or mid >= hi:
            raise ValueError("Math ERROR: did not converge (interval cannot be split further)")
        parts.append((lo, mid) + _gk15(f, lo, mid))
        parts.append((mid, hi) + _gk15(f, mid, hi))


@register("num_integrate_adaptive", CAT_NUMERICAL, "Adaptive Gauss-Kronrod integral of an expression in x from a to b: (expr, a, b, rtol=1e-10, atol=1e-12); stops with an error if it cannot reach the tolerance", args=(3, 5), exact=True, example="num_integrate_adaptive('x^2', 0, 3) => 9")
def num_integrate_adaptive(expr_str, a, b, rtol=1e-10, atol=1e-12):
    return _adaptive(expr_str, a, b, rtol, atol)[0]


@register("num_integrate_error", CAT_NUMERICAL, "Estimated absolute error of num_integrate_adaptive(expr, a, b, rtol, atol)", args=(3, 5), exact=True, example="num_integrate_error('x', 2, 2) => 0")
def num_integrate_error(expr_str, a, b, rtol=1e-10, atol=1e-12):
    return _adaptive(expr_str, a, b, rtol, atol)[1]


@register("num_simpson_error", CAT_NUMERICAL, "Error estimate of Simpson's rule with n intervals: |S(n) - S(n/2)| / 15 (needs n divisible by 4)", args=(3, 4), exact=True, example="num_simpson_error('x^4', 0, 1, 4) => 0.0005208333333")
def num_simpson_error(expr_str, a, b, n=100):
    n = _whole(n, "n")
    if n % 4 != 0:
        raise ArgumentError("n must be a multiple of 4")
    return abs(num_integrate_simpson(expr_str, a, b, n) - num_integrate_simpson(expr_str, a, b, n // 2)) / 15.0


@register("num_integrate_trap", CAT_NUMERICAL, "Numerical integration using Trapezoidal rule given expression, start a, end b, and intervals n", args=(3, 4), exact=True, example="num_integrate_trap('x^2', 0, 3, 100) => 9.00045")
def num_integrate_trap(expr_str, a, b, n=100):
    a, b, n = float(a), float(b), _whole(n, "n")
    h = (b - a) / n
    s = 0.5 * (_eval_expr(expr_str, {"x": a}) + _eval_expr(expr_str, {"x": b}))
    for i in range(1, n):
        s += _eval_expr(expr_str, {"x": a + i * h})
    return s * h


@register("num_integrate_simpson", CAT_NUMERICAL, "Numerical integration using Simpson's 1/3 rule given expression, start a, end b, and even intervals n", args=(3, 4), exact=True, example="num_integrate_simpson('x^2', 0, 3, 100) => 9")
def num_integrate_simpson(expr_str, a, b, n=100):
    a, b, n = float(a), float(b), _whole(n, "n")
    if n % 2 != 0:
        raise ArgumentError("n must be even")
    h = (b - a) / n
    s = _eval_expr(expr_str, {"x": a}) + _eval_expr(expr_str, {"x": b})
    for i in range(1, n):
        val = _eval_expr(expr_str, {"x": a + i * h})
        s += 4 * val if i % 2 != 0 else 2 * val
    return s * (h / 3.0)


@register("num_integrate_simpson38", CAT_NUMERICAL, "Numerical integration using Simpson's 3/8 rule given expression, start a, end b, and intervals n (multiple of 3)", args=(3, 4), exact=True, example="num_integrate_simpson38('x^2', 0, 3, 99) => 9")
def num_integrate_simpson38(expr_str, a, b, n=99):
    a, b, n = float(a), float(b), _whole(n, "n")
    if n % 3 != 0:
        raise ArgumentError("n must be a multiple of 3")
    h = (b - a) / n
    s = _eval_expr(expr_str, {"x": a}) + _eval_expr(expr_str, {"x": b})
    for i in range(1, n):
        val = _eval_expr(expr_str, {"x": a + i * h})
        s += 2 * val if i % 3 == 0 else 3 * val
    return s * (3.0 * h / 8.0)


@register("gauss_legendre_2", CAT_NUMERICAL, "Gauss-Legendre 2-point quadrature for numerical integration", args=(2, 3), exact=True, example="gauss_legendre_2('x^2', 0, 3) => 9")
def gauss_legendre_2(expr_str, a, b):
    a, b = float(a), float(b)
    c1 = 0.5 * (b - a)
    c2 = 0.5 * (b + a)
    x1 = -1.0 / math.sqrt(3.0)
    x2 = 1.0 / math.sqrt(3.0)
    val1 = _eval_expr(expr_str, {"x": c1 * x1 + c2})
    val2 = _eval_expr(expr_str, {"x": c1 * x2 + c2})
    return c1 * (val1 + val2)


@register("gauss_legendre_3", CAT_NUMERICAL, "Gauss-Legendre 3-point quadrature for numerical integration", args=(2, 3), exact=True, example="gauss_legendre_3('x^3', 0, 2) => 4")
def gauss_legendre_3(expr_str, a, b):
    a, b = float(a), float(b)
    c1 = 0.5 * (b - a)
    c2 = 0.5 * (b + a)
    x_nodes = [-math.sqrt(3.0 / 5.0), 0.0, math.sqrt(3.0 / 5.0)]
    weights = [5.0 / 9.0, 8.0 / 9.0, 5.0 / 9.0]
    s = sum(w * _eval_expr(expr_str, {"x": c1 * x + c2}) for x, w in zip(x_nodes, weights))
    return c1 * s


@register("lagrange_interpolation", CAT_NUMERICAL, "Lagrange interpolation to evaluate polynomial at target x given x points, y points, and target x", args=(3, 99), example="lagrange_interpolation(1, 2, 3, 1, 4, 9, 2.5) => 6.25")
def lagrange_interpolation(*args):
    flat = _parse_numeric_args(args)
    if len(flat) < 3:
        raise ValueError("Math ERROR")
    x_val = flat[-1]
    rem = flat[:-1]
    half = len(rem) // 2
    x_pts, y_pts = rem[:half], rem[half:]

    n = len(x_pts)
    if n != len(y_pts) or n == 0:
        raise ValueError("Math ERROR")

    total = 0.0
    for i in range(n):
        term = y_pts[i]
        for j in range(n):
            if i != j:
                if x_pts[i] == x_pts[j]:
                    raise ValueError("Math ERROR")
                term *= (x_val - x_pts[j]) / (x_pts[i] - x_pts[j])
        total += term
    return total


@register("newton_divided_diff", CAT_NUMERICAL, "Newton's divided difference interpolation polynomial evaluated at target x", args=(3, 99), example="newton_divided_diff(1, 2, 3, 1, 4, 9, 2.5) => 6.25")
def newton_divided_diff(*args):
    flat = _parse_numeric_args(args)
    if len(flat) < 3:
        raise ValueError("Math ERROR")
    x_val = flat[-1]
    rem = flat[:-1]
    half = len(rem) // 2
    x_pts, y_pts = rem[:half], rem[half:]

    n = len(x_pts)
    if n != len(y_pts) or n == 0:
        raise ValueError("Math ERROR")

    coef = list(y_pts)
    for j in range(1, n):
        for i in range(n - 1, j - 1, -1):
            den = x_pts[i] - x_pts[i - j]
            if den == 0:
                raise ValueError("Math ERROR")
            coef[i] = (coef[i] - coef[i - 1]) / den

    result = coef[n - 1]
    for k in range(n - 2, -1, -1):
        result = coef[k] + (x_val - x_pts[k]) * result
    return result


@register("newton_forward_diff", CAT_NUMERICAL, "Newton's forward difference interpolation for equally spaced points", args=(3, 99), example="newton_forward_diff(1, 2, 3, 1, 4, 9, 1.5) => 2.25")
def newton_forward_diff(*args):
    flat = _parse_numeric_args(args)
    if len(flat) < 3:
        raise ValueError("Math ERROR")
    x_val = flat[-1]
    rem = flat[:-1]
    half = len(rem) // 2
    x_pts, y_pts = rem[:half], rem[half:]

    n = len(x_pts)
    if n != len(y_pts) or n < 2:
        raise ValueError("Math ERROR")

    h = _equally_spaced(x_pts)
    u = (x_val - x_pts[0]) / h

    diff_table = [[0.0] * n for _ in range(n)]
    for i in range(n):
        diff_table[i][0] = y_pts[i]

    for j in range(1, n):
        for i in range(n - j):
            diff_table[i][j] = diff_table[i + 1][j - 1] - diff_table[i][j - 1]

    def u_cal(u_val, k):
        temp = 1.0
        for i in range(k):
            temp *= (u_val - i)
        return temp

    sum_val = diff_table[0][0]
    factorial = 1.0
    for i in range(1, n):
        factorial *= i
        sum_val += (u_cal(u, i) * diff_table[0][i]) / factorial
    return sum_val


@register("newton_backward_diff", CAT_NUMERICAL, "Newton's backward difference interpolation for equally spaced points", args=(3, 99), example="newton_backward_diff(1, 2, 3, 1, 4, 9, 2.5) => 6.25")
def newton_backward_diff(*args):
    flat = _parse_numeric_args(args)
    if len(flat) < 3:
        raise ValueError("Math ERROR")
    x_val = flat[-1]
    rem = flat[:-1]
    half = len(rem) // 2
    x_pts, y_pts = rem[:half], rem[half:]

    n = len(x_pts)
    if n != len(y_pts) or n < 2:
        raise ValueError("Math ERROR")

    h = _equally_spaced(x_pts)
    u = (x_val - x_pts[n - 1]) / h

    diff_table = [[0.0] * n for _ in range(n)]
    for i in range(n):
        diff_table[i][0] = y_pts[i]

    for j in range(1, n):
        for i in range(n - 1, j - 1, -1):
            diff_table[i][j] = diff_table[i][j - 1] - diff_table[i - 1][j - 1]

    def u_cal_back(u_val, k):
        temp = 1.0
        for i in range(k):
            temp *= (u_val + i)
        return temp

    sum_val = diff_table[n - 1][0]
    factorial = 1.0
    for i in range(1, n):
        factorial *= i
        sum_val += (u_cal_back(u, i) * diff_table[n - 1][i]) / factorial
    return sum_val


@register("ode_euler", CAT_NUMERICAL, "Solve ODE dy/dx = f(x, y) using Euler's method given expression string, x0, y0, target x, and step count n", args=(4, 5), exact=True, example="ode_euler('x + y', 0, 1, 1, 10) => 3.18748492")
def ode_euler(expr_str, x0, y0, x_target, n=100):
    x0, y0, x_target, n = float(x0), float(y0), float(x_target), _whole(n, "n")
    h = (x_target - x0) / n
    x, y = x0, y0
    for _ in range(n):
        y += h * _eval_expr(expr_str, {"x": x, "y": y})
        x += h
    return y


@register("ode_rk4", CAT_NUMERICAL, "Solve ODE dy/dx = f(x, y) using 4th-order Runge-Kutta method", args=(4, 5), exact=True, example="ode_rk4('x + y', 0, 1, 1, 10) => 3.436559488")
def ode_rk4(expr_str, x0, y0, x_target, n=100):
    x0, y0, x_target, n = float(x0), float(y0), float(x_target), _whole(n, "n")
    h = (x_target - x0) / n
    x, y = x0, y0
    for _ in range(n):
        k1 = h * _eval_expr(expr_str, {"x": x, "y": y})
        k2 = h * _eval_expr(expr_str, {"x": x + 0.5 * h, "y": y + 0.5 * k1})
        k3 = h * _eval_expr(expr_str, {"x": x + 0.5 * h, "y": y + 0.5 * k2})
        k4 = h * _eval_expr(expr_str, {"x": x + h, "y": y + k3})
        y += (k1 + 2 * k2 + 2 * k3 + k4) / 6.0
        x += h
    return y


# Global registry dictionary
