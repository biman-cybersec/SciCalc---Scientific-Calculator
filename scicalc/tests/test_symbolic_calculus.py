"""Checks: symbolic maths functions (lib_symbolic.py).  Run alone with  python run_tests.py symbolic_calculus"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "--topic", "symbolic_calculus"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import math


def checks_symbolic_calculus_47(check, run, ex):
    """symbolic maths: derivatives, integrals, equations, limits, series"""
    from scicalc import symbolic as S

    def text(expr):
        try:
            return run(expr).text
        except Exception as err:
            return getattr(err, "message", type(err).__name__)

    # ---------------------------------------------------------------- derivatives
    for expr, want in [("sym_diff('x^2*sin(x)')", "x^2*cos(x) + 2*x*sin(x)"), ("sym_diff('x^4', 'x', 2)", "12*x^2"), ("sym_diff('e^(3x)')", "3*e^(3*x)"),
                       ("sym_diff('ln(x)/x')", "-ln(x)/x^2 + 1/x^2"), ("sym_diff('x*y', 'y')", "x"), ("sym_diff('sin(x)', 'x', 4)", "sin(x)"),
                       ("sym_diff('x^3', 'x', 4)", "0"), ("sym_diff('a*x^2+b*x+c', 'x')", "2*a*x + b"), ("sym_diff('1/(1+x^2)')", "-2*x/(x^2 + 1)^2"),
                       ("sym_diff('sqrt(1-x^2)')", "-x/sqrt(-x^2 + 1)"), ("sym_diff('x^2')", "2*x")]:
        check(f"{expr}", text(expr), want)
    check("steps for a product", text("sym_diff_steps('x*sin(x)')").split("\n")[0], "d/dx of x*sin(x):")
    check("steps end with the result", text("sym_diff_steps('x^2')").split("\n")[-1], "Result: 2*x")

    # ---------------------------------------------------------------- integrals: exact text
    for expr, want in [("sym_integ('x^2')", "x^3/3"), ("sym_integ('1/x')", "ln(abs(x))"), ("sym_integ('x*e^x')", "x*e^x - e^x"), ("sym_integ('sin(3x)')", "-cos(3*x)/3"),
                       ("sym_integ('ln(x)')", "x*ln(x) - x"), ("sym_integ('1/(x^2+1)')", "atan(x)"), ("sym_integ('1/(x^2+4)')", "atan(x/2)/2"),
                       ("sym_integ('2*x*cos(x^2)')", "sin(x^2)"), ("sym_integ('x/(x^2+1)')", "ln(x^2 + 1)/2"), ("sym_integ('tan(x)')", "-ln(abs(cos(x)))"),
                       ("sym_integ('sec(x)^2')", "tan(x)"), ("sym_integ('1/sqrt(1-x^2)')", "asin(x)"), ("sym_integ('2^x')", "2^x/ln(2)"),
                       ("sym_integ('x^3/(x^2+1)')", "x^2/2 - ln(x^2 + 1)/2"), ("sym_integ('e^x/(1+e^(2x))')", "atan(e^x)"), ("sym_integ('cos(x)/sin(x)')", "ln(abs(sin(x)))"),
                       ("sym_integ('sin(x)*cos(x)')", "-cos(x)^2/2"), ("sym_integ('x^2/(x^2+1)')", "x - atan(x)"), ("sym_integ('x*sin(x)')", "-x*cos(x) + sin(x)"),
                       ("sym_integ('x^2*atan(x)')", "x^3*atan(x)/3 - x^2/6 + ln(x^2 + 1)/6"), ("sym_integ('1/(x^2-1)')", "ln(abs(x - 1))/2 - ln(abs(x + 1))/2"),
                       ("sym_integ('a*x+b', 'x')", "a*x^2/2 + b*x"), ("sym_integ('5')", "5*x")]:
        check(f"{expr}", text(expr), want)
    for expr in ["sym_integ('e^(x^2)')", "sym_integ('sin(x)/x')", "sym_integ('x^x')"]:
        check(f"{expr} has no elementary antiderivative", text(expr), "Math ERROR")

    # every antiderivative differentiates back to the integrand (checked at several points), and definite integrals match a numeric rule
    integrands = ["x^3-2x+1", "sin(x)^2", "cos(x)^3", "sin(x)^2*cos(x)^2", "x*e^(2x)", "x^2*e^(-x)", "e^x*sin(x)", "e^x*cos(2x)", "x*ln(x)", "ln(x)^2", "x^2*sin(x)",
                  "1/(x^2+2x+5)", "1/(x*(x+1))", "1/(x^2*(x+1))", "(x+3)/(x^2-x-2)", "x^4/(x^2+1)", "sqrt(x)*(x+1)", "x*sqrt(x+1)", "1/sqrt(x^2+4)", "sqrt(4-x^2)",
                  "sin(x)/(1+cos(x)^2)", "e^x/(e^x+1)", "1/(x*ln(x))", "atan(x)", "x*atan(x)", "asin(x)", "tan(x)^2", "cos(x)*e^(sin(x))", "sin(x)^3*cos(x)^2",
                  "(2x+1)/(x^2+x+1)", "1/(1+e^x)", "x*e^(x^2)", "sinh(x)*cosh(x)", "1/cosh(x)^2", "abs(x)", "3^x*x"]
    done = 0
    for f in integrands:
        e = S.parse(f)
        try:
            F = __import__("scicalc.lib_symbolic", fromlist=["antiderivative"]).antiderivative(e, "x")
        except Exception as err:
            check(f"integrate {f}", type(err).__name__ + ": " + str(err), "an antiderivative")
            continue
        d = S.diff(F, "x")
        worst = 0.0
        for x0 in (0.4, 0.9, 1.6, 2.3):
            try:
                a, b = S.ev(d, {"x": x0}), S.ev(e, {"x": x0})
                worst = max(worst, abs(a - b) / max(1.0, abs(b)))
            except Exception:
                pass
        check(f"integral of {f} differentiates back", worst < 1e-7, True)
        done += 1
    check("all integrands were integrated", done, len(integrands))
    for f, a, b in [("x^2", 0, 3), ("sin(x)", 0, "pi"), ("e^x", 0, 1), ("1/(1+x^2)", 0, 1), ("x*e^x", 0, 2), ("1/x", 1, 2), ("sqrt(x)", 0, 4), ("x*ln(x)", 1, 3),
                    ("cos(x)^2", 0, "pi"), ("1/(x^2+1)", -1, 1)]:
        got = text(f"sym_definite('{f}', '{a}', '{b}')")
        hi = math.pi if b == "pi" else float(b)
        lo = float(a)
        n_ = 4000
        fx = S.parse(f)
        h = (hi - lo) / n_
        num_ = (S.ev(fx, {"x": lo}) + S.ev(fx, {"x": hi}) + sum((4 if i % 2 else 2) * S.ev(fx, {"x": lo + i * h}) for i in range(1, n_))) * h / 3
        val = S.ev(S.parse(got))
        check(f"definite integral of {f} from {a} to {b} ({got})", abs(val - num_) < 1e-4 * max(1.0, abs(num_)), True)
    for expr, want in [("sym_definite('x^2', 0, 3)", "9"), ("sym_definite('sin(x)', 0, 'pi')", "2"), ("sym_definite('1/x', 1, 'e')", "1"),
                       ("sym_definite('1/x', -1, 1)", "Math ERROR"), ("sym_definite('1/x^2', -1, 1)", "Math ERROR"), ("sym_definite('e^x', 0, 1)", "-1 + e"),
                       ("sym_definite('cos(x)', 0, 'pi/2')", "1")]:
        check(f"{expr}", text(expr), want)
    check("integral steps name the method", text("sym_integ_steps('2*x*cos(x^2)')"), "Integral of 2*x*cos(x^2):\nSubstitution u = x^2, du = (2*x) dx.\nResult: sin(x^2) + C")
    check("integral steps: by parts", "Integration by parts" in text("sym_integ_steps('x*e^x')"), True)
    check("integral steps: partial fractions", "Partial fractions" in text("sym_integ_steps('1/(x^2-1)')"), True)

    # ---------------------------------------------------------------- simplify, expand, factor
    for expr, want in [("sym_simplify('(x^2-1)/(x-1)')", "x + 1"), ("sym_simplify('sin(x)^2+cos(x)^2')", "1"), ("sym_expand('(x+1)^3')", "x^3 + 3*x^2 + 3*x + 1"),
                       ("sym_expand('(a+b)*(a-b)')", "a^2 - b^2"), ("sym_factor('x^2-5*x+6')", "(x - 2)*(x - 3)"), ("sym_factor('x^3-x')", "x*(x + 1)*(x - 1)"),
                       ("sym_simplify('x+x+x')", "3*x"), ("sym_simplify('2*sin(x)^2+2*cos(x)^2')", "2"), ("sym_factor('7')", "7"),
                       ("sym_expand('(x+y+z)^2')", "x^2 + 2*x*y + 2*x*z + y^2 + 2*y*z + z^2"), ("sym_simplify('(x+1)^2-(x-1)^2')", "4*x"),
                       ("sym_subs('x^2+1', 'x', 3)", "10"), ("sym_subs('x^2+y', 'x', '2*y')", "4*y^2 + y"), ("sym_subs('sin(x)', 'x', 'pi/6')", "1/2")]:
        check(f"{expr}", text(expr), want)

    # ---------------------------------------------------------------- equations
    for expr, want in [("sym_solve('x^2-5*x+6=0')", "x = 2, x = 3"), ("sym_solve('x^2+x+1=0')", "x = (-1 + i*sqrt(3))/2, x = (-1 - i*sqrt(3))/2"),
                       ("sym_solve('x^2-2=0')", "x = sqrt(2), x = -sqrt(2)"), ("sym_solve('2*x+4=0')", "x = -2"), ("sym_solve('2^x=8')", "x = 3"),
                       ("sym_solve('sin(x)=1/2')", "x = pi/6, x = 5*pi/6"), ("sym_solve('ln(x)=2')", "x = e^2"), ("sym_solve('sqrt(x)=3')", "x = 9"),
                       ("sym_solve('abs(x-1)=2')", "x = 3, x = -1"), ("sym_solve('(x^2-1)/(x-1)=0')", "x = -1"), ("sym_solve('x^3-6*x^2+11*x-6=0')", "x = 1, x = 2, x = 3"),
                       ("sym_solve('a*x+b=0', 'x')", "x = -b/a"), ("sym_solve('x^2=9')", "x = -3, x = 3"), ("sym_solve('x^2+4=0')", "x = 2*i, x = -2*i"),
                       ("sym_solve('x^2=0')", "x = 0"), ("sym_solve('cos(x)=x')", "x = 0.7390851332"), ("sym_solve('x^4-5*x^2+4=0')", "x = 1, x = -1, x = 2, x = -2")]:
        got = text(expr)
        if "x^4" in expr:
            check(f"{expr}", sorted(got.split(", ")), sorted(want.split(", ")))
        else:
            check(f"{expr}", got, want)
    got = text("sym_solve('x^2+b*x+c=0', 'x')")
    check("symbolic quadratic formula", got.startswith("x = ") and "sqrt(b^2 - 4*c)" in got, True)
    for eq in ["x^3-2*x-5=0", "x^5-x-1=0", "cos(x)=x", "e^x=3*x", "x*ln(x)=2"]:
        r = text(f"sym_solve('{eq}')")
        ok = True
        left, right = eq.split("=")
        for part in r.split(", x = "):
            part = part.replace("x = ", "")
            if "i" in part:
                continue
            try:
                xv = float(part)
            except ValueError:
                ok = False
                continue
            f = S.parse(left)
            g = S.parse(right)
            ok = ok and abs(S.ev(f, {"x": xv}) - S.ev(g, {"x": xv})) < 1e-6 * max(1.0, abs(xv))
        check(f"solutions of {eq} satisfy it ({r})", ok, True)
    check("solve steps mention the discriminant", "Discriminant D = b^2 - 4ac = -3." in text("sym_solve_steps('x^2+x+1=0')"), True)
    check("solve steps end with the solution", text("sym_solve_steps('2*x+4=0')").split("\n")[-1], "Solution: x = -2")
    for expr, want in [("sym_solve('x+1=x+2')", "Math ERROR"), ("sym_solve('x=x')", "Math ERROR"), ("sym_solve('y+1=0')", "y = -1"), ("sym_solve('a*x+b=0')", "Argument ERROR"),
                       ("sym_solve('3=4', 'x')", "Math ERROR"), ("sym_solve('x==1')", "Argument ERROR"), ("sym_solve('x^2+1=0 +')", "Syntax ERROR")]:
        check(f"{expr}", text(expr), want)

    # ---------------------------------------------------------------- limits, Taylor series, evaluation
    for expr, want in [("sym_limit('sin(x)/x', 0)", "1"), ("sym_limit('(x^2-1)/(x-1)', 1)", "2"), ("sym_limit('(1-cos(x))/x^2', 0)", "1/2"), ("sym_limit('(e^x-1)/x', 0)", "1"),
                       ("sym_limit('x^2+1', 3)", "10"), ("sym_limit('ln(x)/(x-1)', 1)", "1"), ("sym_limit('1/x', 0)", "Math ERROR"),
                       ("sym_taylor('e^x', 0, 3)", "x^3/6 + x^2/2 + x + 1"), ("sym_taylor('sin(x)', 0, 5)", "x^5/120 - x^3/6 + x"), ("sym_taylor('cos(x)', 0, 4)", "x^4/24 - x^2/2 + 1"),
                       ("sym_taylor('1/(1-x)', 0, 3)", "x^3 + x^2 + x + 1"), ("sym_taylor('x^2', 1, 2)", "(x - 1)^2 + 2*(x - 1) + 1")]:
        check(f"{expr}", text(expr), want)
    for f, a in [("e^x", 0), ("sin(x)", 0), ("cos(x)", 0), ("ln(x+1)", 0), ("atan(x)", 0)]:
        t = S.parse(text(f"sym_taylor('{f}', {a}, 7)"))
        e = S.parse(f)
        check(f"Taylor polynomial of {f} is close near {a}", abs(S.ev(t, {"x": 0.1}) - S.ev(e, {"x": 0.1})) < 1e-8, True)
    for expr, want in [("sym_eval('x^2+y', 'x', 3, 'y', 1)", "10"), ("sym_eval('sqrt(x)', 'x', 2)", "1.414213562"), ("sym_eval('2*pi')", "6.283185307"),
                       ("sym_eval('x', 'x')", "Argument ERROR"), ("sym_eval('x+1')", "Math ERROR")]:
        check(f"{expr}", text(expr), want)

    # ---------------------------------------------------------------- argument errors
    for expr, want in [("sym_diff('x^2', 'x', 0)", "Argument ERROR"), ("sym_diff('x^2', 'x', 11)", "Argument ERROR"), ("sym_diff('x*y')", "Argument ERROR"), ("sym_diff(5)", "Argument ERROR"),
                       ("sym_diff('x^')", "Syntax ERROR"), ("sym_diff('foo(x)')", "Syntax ERROR"), ("sym_integ('1/0')", "Math ERROR"), ("sym_taylor('e^x', 0, 21)", "Argument ERROR"),
                       ("sym_diff('x^2', 5)", "Argument ERROR"), ("sym_factor('')", "Syntax ERROR")]:
        check(f"{expr}", text(expr), want)
    check("capital letters are ordinary symbols", text("sym_diff('A*x', 'x')") == "A", True)
