"""Checks: the symbolic engine core (symbolic.py).  Run alone with  python run_tests.py symbolic_core"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "--topic", "symbolic_core"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import random
from typing import Any


def checks_symbolic_core_46(check):
    """symbolic engine: parsing, printing, simplification, derivatives, expansion, factoring"""
    from scicalc import symbolic as S

    P, T = S.parse, S.to_str

    def ex(f):
        try:
            f()
        except Exception as err:
            return type(err).__name__
        return "no error"

    def same(a, b, env, tol=1e-9):
        x, y = S.ev(a, env), S.ev(b, env)
        return abs(x - y) <= tol * max(1.0, abs(y))

    # ---------------------------------------------------------------- canonical form and printing
    for text, want in [("x+x", "2*x"), ("2*x*3", "6*x"), ("x*x", "x^2"), ("sqrt(8)", "2*sqrt(2)"), ("sqrt(2)*sqrt(2)", "2"), ("1/2x", "x/2"),
                       ("(x+1)^2", "(x + 1)^2"), ("x/x^2", "1/x"), ("-x^2+3x-1", "-x^2 + 3*x - 1"), ("2^(3/2)", "2*sqrt(2)"),
                       ("sqrt(1/2)", "sqrt(2)/2"), ("sin(pi/6)", "1/2"), ("cos(pi)", "-1"), ("e^ln(x)", "x"), ("a/b/c", "a/(b*c)"),
                       ("x^-2", "1/x^2"), ("(2x)^2", "4*x^2"), ("sin(-x)", "-sin(x)"), ("3/(2*x^2)", "3/(2*x^2)"), ("x-x", "0"),
                       ("0*x", "0"), ("x^0", "1"), ("2^10", "1024"), ("1/3+1/6", "1/2"), ("ln(e)", "1"), ("ln(8)", "3*ln(2)"),
                       ("asin(1/2)", "pi/6"), ("atan(1)", "pi/4"), ("sin(pi/4)", "sqrt(2)/2"), ("abs(-3)", "3"), ("exp(2)", "e^2"),
                       ("log(100)", "2"), ("x^2*x^3", "x^5"), ("(x^2)^3", "x^6"), ("a*b+b*a", "2*a*b"), ("pi*2", "2*pi"), ("3 x y", "3*x*y"),
                       ("2(x+1)", "2*(x + 1)"), ("x**2", "x^2"), ("1e3", "1000"), (".5x", "x/2"), ("--x", "x")]:
        try:
            got = T(P(text))
        except Exception as err:
            got = type(err).__name__
        check(f"parse and print {text}", got, want)
    # printing and parsing round-trip (the printed text means the same thing)
    env = {"x": 1.7, "a": 2.3, "b": 0.6, "c": 1.9}
    for text in ["(x+1)^3/(2x-1)", "sqrt(x)*sin(x^2)/3", "x^-2+3/(x*2)", "e^(-x)*x^(1/3)", "-2x/(x^2+1)^2", "a^x*ln(x)", "a*b/(c*x)", "(a+b)^(1/3)",
                 "x^x", "1/(1+1/x)", "tan(x)/cos(2x)", "atan(x/a)", "-(x+1)/(x-3)", "2^(x+1)", "x/(2*3*a)"]:
        e = P(text)
        check(f"round trip {text}", same(e, P(T(e)), env), True)

    # ---------------------------------------------------------------- numeric evaluation
    for text, want in [("2+3*4", 14), ("sin(pi/2)", 1), ("sqrt(16)", 4), ("e^1", 2.718281828459045), ("ln(10)", 2.302585092994046), ("2^0.5", 1.4142135623730951),
                       ("atan(1)*4", 3.141592653589793), ("cosh(0)", 1), ("abs(-2.5)", 2.5), ("1/3", 0.3333333333333333)]:
        check(f"ev {text}", abs(S.ev(P(text)) - want) < 1e-12, True)
    check("ev unknown variable", ex(lambda: S.ev(P("x+1"))), "MathError")

    # ---------------------------------------------------------------- derivatives (exact text) and numeric checks
    for text, want in [("x^3", "3*x^2"), ("sin(x)", "cos(x)"), ("cos(x)", "-sin(x)"), ("e^(2x)", "2*e^(2*x)"), ("ln(x)", "1/x"), ("1/x", "-1/x^2"),
                       ("sqrt(x)", "1/(2*sqrt(x))"), ("x^x", "x^x*(ln(x) + 1)"), ("2^x", "2^x*ln(2)"), ("tan(x)", "1/cos(x)^2"),
                       ("atan(x)", "1/(x^2 + 1)"), ("5", "0"), ("x", "1"), ("ln(x^2+1)", "2*x/(x^2 + 1)"), ("sin(x)^2", "2*cos(x)*sin(x)")]:
        check(f"d/dx {text}", T(S.diff(P(text), "x")), want)
    check("derivative with respect to another variable", T(S.diff(P("x*y^2"), "y")), "2*x*y")
    check("constant in the variable", T(S.diff(P("a*b"), "x")), "0")
    random.seed(7)
    pool = ["x^3-2x", "sin(x)*cos(x)", "e^x*x^2", "ln(x)/x", "sqrt(x^2+1)", "atan(x)*x", "sinh(x)/cosh(x)", "x^2/(x+1)", "tan(2x)", "asin(x/3)", "acos(x/4)",
            "(x^2+1)^(1/3)", "2^x*x", "x^(x+1)", "ln(sin(x)+2)", "abs(x)*x", "tanh(x)^2", "1/(x^2+x+1)", "e^(sin(x))", "x*atan(x)^2", "cosh(2x)", "sin(x)^3*cos(x)^2"]
    for text in pool:
        e = P(text)
        d = S.diff(e, "x")
        ok = True
        for _ in range(4):
            x0 = random.uniform(0.3, 1.8)
            h = 1e-5
            num_d = (S.ev(e, {"x": x0 + h}) - S.ev(e, {"x": x0 - h})) / (2 * h)
            if abs(num_d - S.ev(d, {"x": x0})) > 1e-6 * max(1.0, abs(num_d)):
                ok = False
        check(f"derivative of {text} matches the numeric slope", ok, True)

    # ---------------------------------------------------------------- expand, factor, simplify, cancel
    for text, want in [("(x+1)^3", "x^3 + 3*x^2 + 3*x + 1"), ("(x+1)*(x-1)", "x^2 - 1"), ("(a+b)^2", "a^2 + 2*a*b + b^2"), ("(x-2)^2", "x^2 - 4*x + 4"),
                       ("2(x+3)", "2*x + 6"), ("(x+1)/x", "1 + 1/x"), ("(a+b)*(a-b)", "a^2 - b^2")]:
        check(f"expand {text}", T(S.expand(P(text))), want)
    for text, want in [("x^2-5x+6", "(x - 2)*(x - 3)"), ("2x^2+x-1", "(2*x - 1)*(x + 1)"), ("x^3-x", "x*(x + 1)*(x - 1)"), ("x^2+2x+1", "(x + 1)^2"),
                       ("4x^2-9", "(2*x + 3)*(2*x - 3)"), ("x^3-6x^2+11x-6", "(x - 1)*(x - 2)*(x - 3)"), ("12x^3-12x", "12*x*(x + 1)*(x - 1)"),
                       ("-x^2+1", "-(x + 1)*(x - 1)"), ("(x^2-1)/(x-1)", "x + 1"), ("x^2+1", "x^2 + 1"), ("6*x^2*y+9*x*y", "3*x*y*(2*x + 3)"),
                       ("6x^2-5x+1", "(2*x - 1)*(3*x - 1)"), ("5", "5")]:
        check(f"factor {text}", T(S.factor(P(text))), want)
    for text, want in [("(x^2-1)/(x-1)", "x + 1"), ("sin(x)^2+cos(x)^2", "1"), ("1-sin(x)^2", "cos(x)^2"), ("sin(x)/cos(x)", "tan(x)"), ("(x+1)^2-x^2", "2*x + 1"),
                       ("(x^2+2x+1)/(x+1)", "x + 1"), ("x/x", "1"), ("1-cos(x)^2", "sin(x)^2"), ("3*sin(x)^2+3*cos(x)^2", "3")]:
        check(f"simplify {text}", T(S.simplify(P(text))), want)
    for text in ["(x+1)^3-x^3", "(x^2-4)/(x+2)", "1/x+1/(x+1)", "(a+b)^3", "sin(x)^2*cos(x)^2+sin(x)^4"]:
        e = P(text)
        env = {"x": 1.3, "a": 0.7, "b": 2.1}
        check(f"simplify keeps the value of {text}", same(e, S.simplify(e), env), True)
        check(f"expand keeps the value of {text}", same(e, S.expand(e), env), True)
        check(f"factor keeps the value of {text}", same(e, S.factor(e), env), True)

    # ---------------------------------------------------------------- polynomial helpers
    check("polynomial coefficients", [str(c) for c in S.num_poly(P("3x^2-2x+5"), "x") or []], ["5", "-2", "3"])
    check("not a polynomial", S.num_poly(P("sin(x)"), "x"), None)
    check("rational roots", S.rational_roots(S.num_poly(P("x^3-6x^2+11x-6"), "x") or [])[0], [(1, 1), (2, 1), (3, 1)])
    check("polynomial gcd", [str(c) for c in S.p_gcd(S.num_poly(P("x^2-1"), "x") or [], S.num_poly(P("x^2+2x+1"), "x") or [])], ["1", "1"])

    # ---------------------------------------------------------------- errors
    for text, want in [("", "CalcSyntaxError"), ("2+", "CalcSyntaxError"), ("(x", "CalcSyntaxError"), ("foo(2)", "CalcSyntaxError"), ("x $ 2", "CalcSyntaxError"),
                       ("1/0", "MathError"), ("ln(0)", "MathError"), ("ln(-1)", "MathError"), ("0^-1", "MathError"), ("2^100000", "MathError")]:
        check(f"parse error {text!r}", ex(lambda t=text: P(t)), want)
    check("not text", ex(lambda: P(5)), "ArgumentError")
