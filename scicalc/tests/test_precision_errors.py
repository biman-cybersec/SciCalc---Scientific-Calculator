"""Checks: precision and error analysis (lib_precision.py).  Run alone with  python run_tests.py precision_errors"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "--topic", "precision_errors"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import math


def checks_precision_errors_45(check, run, ex, near):
    """precision and error analysis"""

    def result(expr):
        try:
            return run(expr).text
        except Exception as err:
            return getattr(err, "message", type(err).__name__)

    # ---------------------------------------------------------------- hp, hp_pi, hp_e
    check("hp sqrt 2 (30)", result("hp('sqrt(2)', 30)"), "1.41421356237309504880168872421")
    check("hp default is 30 digits", result("hp('1/3')"), "0." + "3" * 30)
    check("hp 100 digits of pi", result("hp('pi', 100)"), "3.141592653589793238462643383279502884197169399375105820974944592307816406286208998628034825342117068")
    check("hp uses the angle mode", (result("hp('sin(30)', 20)"), result("hp('tan(45)', 20)")), ("0.5", "1"))
    shared = __import__("scicalc.engine", fromlist=["Calculator"]).Calculator()
    run("5->A", shared)
    check("hp uses variables", run("hp('A/3', 20)", shared).text, "1.6666666666666666667")
    check("hp pi 50", result("hp_pi(50)"), "3.1415926535897932384626433832795028841971693993751")
    check("hp pi default", result("hp_pi()"), "3.14159265358979323846264338328")
    check("hp e 50", result("hp_e(50)"), "2.7182818284590452353602874713526624977572470937")
    check("hp e default", result("hp_e()"), "2.71828182845904523536028747135")
    check("hp pi 16 and 1000 digits", (len(result("hp_pi(16)")), len(result("hp_pi(1000)"))), (17, 1001))
    for expr, want in [("hp('foo(2)')", "Argument ERROR"), ("hp('1/0')", "Math ERROR"), ("hp('2+')", "Syntax ERROR"), ("hp('pi', 10)", "Argument ERROR"),
                       ("hp('pi', 5000)", "Argument ERROR"), ("hp(5)", "Argument ERROR"), ("hp('pi', 20.5)", "Math ERROR"), ("hp_pi(3)", "Argument ERROR"),
                       ("hp_e(2000)", "Argument ERROR"), ("hp()", "Argument ERROR"), ("hp('{1,2}')", "Argument ERROR")]:
        check(f"hp error {expr}", result(expr), want)

    # ---------------------------------------------------------------- error measures
    check("abs_error", result("abs_error(3.14, 3.14159)"), "0.00159")
    check("abs_error is symmetric", result("abs_error(5, 8)") == result("abs_error(8, 5)") == "3", True)
    check("rel_error", result("rel_error(9.9, 10)"), "0.01")
    check("rel_error uses |exact|", result("rel_error(-9.9, -10)"), "0.01")
    check("pct_error", result("pct_error(9.9, 10)"), "1")
    check("pct_error of pi by 22/7", round(float(run("pct_error(22/7, pi)").value), 6), 0.040250)
    for expr, want in [("rel_error(1, 0)", "Math ERROR"), ("abs_error(1, i)", "Argument ERROR"), ("abs_error(1)", "Argument ERROR")]:
        check(f"error measure {expr}", result(expr), want)
    for expr, want in [("sig_digits(3.14159, 3.1415926535)", "6"), ("sig_digits(3.14, 3.1415926535)", "3"), ("sig_digits(5, 5)", "16"),
                       ("sig_digits(3, 3.1415926535)", "1"), ("sig_digits(100, 1)", "0"), ("sig_digits(1, 0)", "0"), ("sig_digits(22/7, pi)", "3")]:
        check(f"sig_digits {expr}", result(expr), want)
    for expr, want in [("round_sig(123456, 3)", "123000"), ("round_sig(0.00123456, 2)", "0.0012"), ("round_sig(-98765, 1)", "-100000"),
                       ("round_sig(0, 3)", "0"), ("round_sig(3.14159, 15)", "3.14159"), ("round_sig(5, 0)", "Math ERROR"), ("round_sig(5, 16)", "Math ERROR"),
                       ("round_sig(5, 2.5)", "Math ERROR")]:
        check(f"round_sig {expr}", result(expr), want)
    check("ulp of 1 is 2^-52", abs(float(run("ulp(1)").value) / 2.0 ** -52 - 1) < 1e-12, True)
    check("ulp matches math.ulp", all(abs(float(run(f"ulp({x})").value) - math.ulp(x)) <= 1e-9 * math.ulp(x) for x in (0.1, 1e10, 123.456, 1e-300 * 1e290)), True)

    # ---------------------------------------------------------------- error propagation
    check("err_prop1 x^2", [round(float(v), 8) for v in run("err_prop1('x^2', 3, 0.1)").value], [9.0, 0.6])
    check("err_prop1 x^3", [round(float(v), 8) for v in run("err_prop1('x^3', 2, 0.01)").value], [8.0, 0.12])
    check("err_prop1 error uses |dx|", round(float(run("err_prop1('x^2', 3, -0.1)").value[1]), 8), 0.6)
    check("err_prop1 1/x", [round(float(v), 6) for v in run("err_prop1('1/x', 2, 0.1)").value], [0.5, 0.025])
    check("err_prop2 x*y", [round(float(v), 6) for v in run("err_prop2('x*y', 2, 0.1, 3, 0.2)").value], [6.0, 0.5])
    check("err_prop2 x+y adds in quadrature", [round(float(v), 6) for v in run("err_prop2('x+y', 10, 0.3, 20, 0.4)").value], [30.0, 0.5])
    check("err_prop2 x/y", [round(float(v), 6) for v in run("err_prop2('x/y', 8, 0.1, 2, 0.05)").value], [4.0, round(math.hypot(0.1 / 2, 8 * 0.05 / 4), 6)])
    for expr, want in [("err_prop1('x^', 3, 0.1)", "Math ERROR"), ("err_prop1(5, 3, 0.1)", "Argument ERROR"), ("err_prop2('x*y', 2, 0.1, 3)", "Argument ERROR")]:
        check(f"err_prop {expr}", result(expr)[:len("Math ERROR")] if result(expr).startswith("Math") else result(expr), want)

    # ---------------------------------------------------------------- correct_digits
    check("correct_digits catastrophic cancellation", result("correct_digits('(1+1e-15)-1')"), "0")
    check("correct_digits of exact arithmetic", result("correct_digits('2+3')"), "15")
    check("correct_digits sqrt(2)", int(float(run("correct_digits('sqrt(2)')").value)) >= 14, True)
    check("correct_digits of a rounded value", result("correct_digits('0.1+0.2')"), "15")
    check("correct_digits 1/3", int(float(run("correct_digits('1/3')").value)) >= 14, True)
    check("correct_digits uses the angle mode", int(float(run("correct_digits('sin(30)')").value)) >= 14, True)
    check("correct_digits loses digits in a cancellation", int(float(run("correct_digits('(1+1e-12)-1')").value)) <= 4, True)
    for expr, want in [("correct_digits('foo(2)')", "Syntax ERROR"), ("correct_digits('1/0')", "Math ERROR"), ("correct_digits(5)", "Argument ERROR"),
                       ("correct_digits('{1,2}')", "Argument ERROR")]:
        check(f"correct_digits {expr}", result(expr), want)
    near("covered: sig_digits near", "sig_digits(3.14159, 3.1415926535)", 6)
