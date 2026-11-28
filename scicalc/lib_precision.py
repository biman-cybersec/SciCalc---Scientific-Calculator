"""Precision and error analysis: high-precision values, error measures, error propagation

Module 46 of 50.  The high-precision engine itself is highprec.py; this module makes it available as functions
(`hp`, `hp_pi`, `hp_e`) and adds the usual tools for judging how good a number is.
"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "lib_precision"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import math
from typing import Any
from decimal import Decimal

from .errors import ArgumentError, MathError
from .registry import register
from .arithmetic import Lst
from .engine import Calculator, _ACTIVE_CALC
from .highprec import MAX_DIGITS, MIN_DIGITS, Unsupported, evaluate as hp_evaluate, format_hp, pi_digits
from .lib_calculus import _make_fn
from .lib_chemistry import _cn
from .lib_lists_matrices import _S
from .lib_powers_rounding import _whole

# ======================================================================================
#  PRECISION AND ERROR ANALYSIS (12)
#  hp(expr [, digits])      value of an expression with up to 1000 digits, as text: hp('sqrt(2)', 40)
#  hp_pi([digits]) hp_e([digits])   pi and e with that many digits (default 30)
#  abs_error, rel_error, pct_error  how far an approximation is from the exact value
#  sig_digits(approx, exact)        how many significant digits are right (at most 16)
#  round_sig(x, n)                  round to n significant digits
#  ulp(x)                           the gap between x and the next floating-point number
#  err_prop1(f, x, dx), err_prop2(f, x, dx, y, dy)   error propagation: {value, error}
#  correct_digits(expr)             how many digits of the calculator's normal answer are right
# ======================================================================================
_PRE = "Precision & Error Analysis"
_DEFAULT_DIGITS = 30


def _pf(name, desc, args, example, **kw):
    return register(name, _PRE, desc, args, example=example, **kw)


def _digits(d, default=_DEFAULT_DIGITS):
    if d is None:
        return default
    d = _whole(_S(d), "digits")
    if not MIN_DIGITS <= d <= MAX_DIGITS:
        raise ArgumentError(f"digits must be {MIN_DIGITS} to {MAX_DIGITS}")
    return d


def _active():
    calc = _ACTIVE_CALC[0]
    return calc if calc is not None else Calculator()


def _text(expr):
    if not isinstance(expr, str):
        raise ArgumentError("this needs an expression in quotes, such as 'sqrt(2)'")
    return expr.strip().strip("'\"")


def _hp_value(expr, digits):
    try:
        return hp_evaluate(_text(expr), _active(), digits)
    except Unsupported as err:
        raise ArgumentError(f"high precision: {err.reason}")


@_pf("hp", "Value of an expression with many digits (16 to 1000, default 30) as text: hp('sqrt(2)', 40)", (1, 2),
     "hp('sqrt(2)', 30) => 1.41421356237309504880168872421", exact=True)
def hp(expr, digits=None):
    n = _digits(digits)
    return format_hp(_hp_value(expr, n), n)


@_pf("hp_pi", "Pi with many digits (16 to 1000, default 30) as text: hp_pi(50)", (0, 1), "hp_pi(30) => 3.14159265358979323846264338328", exact=True)
def hp_pi(digits=None):
    n = _digits(digits)
    return format_hp(pi_digits(n + 5), n)


@_pf("hp_e", "Euler's number e with many digits (16 to 1000, default 30) as text: hp_e(50)", (0, 1), "hp_e(30) => 2.71828182845904523536028747135", exact=True)
def hp_e(digits=None):
    n = _digits(digits)
    return format_hp(_hp_value("e", n + 5), n)


# ---------------------------------------------------------------- error measures
def _real(x, what):
    x = _cn(x)
    if isinstance(x, complex) or not math.isfinite(x):
        raise MathError(f"{what} must be a real number")
    return float(x)


@_pf("abs_error", "Absolute error |approximate - exact|: abs_error(3.14, pi)", 2, "abs_error(3.14, 3.14159) => 0.00159")
def abs_error(approx, exact):
    return abs(_real(approx, "the approximation") - _real(exact, "the exact value"))


@_pf("rel_error", "Relative error |approximate - exact| / |exact|: rel_error(3.14, pi)", 2, "rel_error(9.9, 10) => 0.01")
def rel_error(approx, exact):
    e = _real(exact, "the exact value")
    if e == 0:
        raise MathError("the relative error needs an exact value other than 0")
    return abs(_real(approx, "the approximation") - e) / abs(e)


@_pf("pct_error", "Percentage error 100 |approximate - exact| / |exact|: pct_error(9.9, 10)", 2, "pct_error(9.9, 10) => 1")
def pct_error(approx, exact):
    return 100 * rel_error(approx, exact)


@_pf("sig_digits", "Number of correct significant digits of an approximation (0 to 16): sig_digits(3.14159, pi)", 2, "sig_digits(3.14159, 3.1415926535) => 6")
def sig_digits(approx, exact):
    a, e = _real(approx, "the approximation"), _real(exact, "the exact value")
    if a == e:
        return 16
    if e == 0:
        return 0
    return max(0, min(16, math.floor(-math.log10(abs(a - e) / abs(e)))))


@_pf("round_sig", "Round to n significant digits: round_sig(123456, 3)", 2, "round_sig(123456, 3) => 123000", exact=True)
def round_sig(x, n):
    x = _real(x, "the number")
    n = _whole(_S(n), "n")
    if not 1 <= n <= 15:
        raise MathError("n must be 1 to 15")
    if x == 0:
        return 0
    return float(f"{x:.{n - 1}e}")


@_pf("ulp", "Gap between a number and the next larger floating-point number (unit in the last place): ulp(1)", 1, "ulp(1) => 2.220446049×10^-16")
def ulp(x):
    return math.ulp(_real(x, "the number"))


# ---------------------------------------------------------------- error propagation
def _partial(F, x, y, which):
    """Partial derivative by central differences with one Richardson step (error about h^4)."""
    def central(h):
        if which == 0:
            return (F(x + h, y) - F(x - h, y)) / (2 * h)
        return (F(x, y + h) - F(x, y - h)) / (2 * h)
    h = 1e-3 * max(1.0, abs(x if which == 0 else y))
    return (4 * central(h / 2) - central(h)) / 3


@_pf("err_prop1", "Error propagation for f(x): {f(x), |f'(x)|*dx}: err_prop1('x^2', 3, 0.1)", 3, "err_prop1('x^2', 3, 0.1) => {9, 0.6}", exact=True)
def err_prop1(f, x, dx):
    F = _make_fn(f)
    x, dx = _real(x, "x"), abs(_real(dx, "dx"))
    return Lst((F(x), abs(_partial(F, x, 0.0, 0)) * dx))


@_pf("err_prop2", "Error propagation for f(x, y) (root-sum-square of the partial errors): {f, error}: err_prop2('x*y', 2, 0.1, 3, 0.2)", 5,
     "err_prop2('x*y', 2, 0.1, 3, 0.2) => {6, 0.5}", exact=True)
def err_prop2(f, x, dx, y, dy):
    F = _make_fn(f)
    x, dx, y, dy = _real(x, "x"), abs(_real(dx, "dx")), _real(y, "y"), abs(_real(dy, "dy"))
    return Lst((F(x, y), math.hypot(_partial(F, x, y, 0) * dx, _partial(F, x, y, 1) * dy)))


@_pf("correct_digits", "How many digits of the calculator's normal answer for an expression are right, judged against 60 digits (0 to 15): correct_digits('(1+1e-15)-1')", 1,
     "correct_digits('(1+1e-15)-1') => 0", exact=True)
def correct_digits(expr):
    text = _text(expr)
    base = _active()
    calc = Calculator(base.registry)
    calc.angle = base.angle
    calc.variables.update(base.variables)
    calc.user_functions = base.user_functions
    try:
        normal: Any = calc.evaluate(text).value
        exact = hp_evaluate(text, calc, 60)
    except Unsupported as err:
        raise ArgumentError(f"high precision: {err.reason}")
    if isinstance(normal, bool) or not isinstance(normal, (int, float)) and not hasattr(normal, "numerator"):
        raise MathError("the expression must give a real number")
    got: Any = Decimal(getattr(normal, "numerator")) / Decimal(getattr(normal, "denominator")) if hasattr(normal, "numerator") else Decimal(repr(float(normal)))
    if got == exact:
        return 15
    if exact == 0:
        return 0
    rel = abs((got - exact) / exact)
    return max(0, min(15, math.floor(-math.log10(float(rel)) if rel > 0 else 15)))
