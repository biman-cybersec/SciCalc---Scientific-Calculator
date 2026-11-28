"""Checks: high-precision arithmetic (highprec.py).  Run alone with  python run_tests.py high_precision"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "--topic", "high_precision"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import json
import math
import random

from ..api import Engine
from ..engine import Calculator
from ..errors import CalcError
from .. import highprec


def checks_high_precision_43(check, run, text, ex):
    """high-precision arithmetic"""
    calc = Calculator()

    def hp(expr, digits=40, angle="rad"):
        calc.angle = angle
        try:
            return highprec.format_hp(highprec.evaluate(expr, calc, digits), digits)
        except CalcError as err:
            return err.message
        except highprec.Unsupported:
            return "unsupported"

    # ---------------------------------------------------------------- known digits
    check("hp pi 50", hp("pi", 50), "3.1415926535897932384626433832795028841971693993751")
    check("hp e 50", hp("e", 50), "2.7182818284590452353602874713526624977572470937")
    check("hp sqrt 2 50", hp("sqrt(2)", 50), "1.4142135623730950488016887242096980785696718753769")
    check("hp ln 2 40", hp("ln(2)"), "0.6931471805599453094172321214581765680755")
    check("hp golden ratio 30", hp("phi", 30), "1.61803398874989484820458683437")
    check("hp tau", hp("tau", 30), "6.28318530717958647692528676656")
    check("hp pi 1000 digits ends like the known value", hp("pi", 1000)[-8:], "16420199")
    check("hp pi 1000 digits long", len(hp("pi", 1000)), 1001)
    check("hp 1/7", hp("1/7", 30), "0.142857142857142857142857142857")
    check("hp 1/3 50 digits", hp("1/3", 50), "0." + "3" * 50)
    check("hp 2^100 exact", hp("2^100", 40), "1267650600228229401496703205376")
    check("hp 2^100 in 20 digits is scientific", hp("2^100", 20), "1.2676506002282294015×10^30")
    check("hp 30! exact", hp("30!", 40), "265252859812191058636308480000000")
    check("hp 0.1+0.2 is exactly 0.3", hp("0.1+0.2"), "0.3")
    check("hp keeps 40 typed digits", hp("3.141592653589793238462643383279502884197*1", 40), "3.141592653589793238462643383279502884197")
    check("hp tiny answer", hp("1e-30/3", 20), "3.3333333333333333333×10^-31")
    check("hp huge answer", hp("10^40*7", 20), "7×10^40")
    check("hp cancellation is exact", hp("(1+1e-15)-1"), "1×10^-15")
    check("hp 2^0.5 = sqrt 2", hp("2^0.5", 40), hp("sqrt(2)", 40))
    check("hp cube root", hp("cbrt(27)"), "3")
    check("hp cube root of a negative", hp("cbrt(-8)"), "-2")
    check("hp log 1000", hp("log(1000)"), "3")
    check("hp log2 1024", hp("log2(1024)"), "10")
    check("hp logb", hp("logb(81, 3)"), "4")
    check("hp factorial 25", hp("fact(25)", 40), "15511210043330985984000000")
    check("hp nCr 50 25", hp("ncr(50, 25)", 40), "126410606437752")
    check("hp nPr 10 3", hp("npr(10, 3)"), "720")
    check("hp round half up", hp("round(2.675, 2)"), "2.68")
    check("hp floor ceil", (hp("floor(-2.5)"), hp("ceil(-2.5)")), ("-3", "-2"))
    check("hp abs sign", (hp("abs(-7.5)"), hp("sign(-3)"), hp("sign(0)")), ("7.5", "-1", "0"))
    check("hp max min", (hp("max(3, 9, 4)"), hp("min(3, 9, 4)")), ("9", "3"))

    # ---------------------------------------------------------------- the expression language
    for expr, want in [("3+4*2", "11"), ("(3+4)*2", "14"), ("2^3^2", "512"), ("-2^2", "-4"), ("2^-2", "0.25"), ("200*15%", "30"),
                       ("5!", "120"), ("3(4+5)", "27"), ("2(3)(4)", "24"), ("10/4", "2.5"), ("1.5e3", "1500"), ("2e3", "2000"),
                       ("--3", "3"), ("+3", "3"), ("7 - -2", "9"), ("sq(12)", "144"), ("inv(8)", "0.125"), ("pow(2, 10)", "1024"),
                       ("2 pi/pi", "2"), ("e^1/e", "1")]:
        check(f"hp expression {expr}", hp(expr), want)
    c2 = Calculator()
    c2.variables["A"] = 2.5
    c2.ans = 4
    check("hp variable A", highprec.format_hp(highprec.evaluate("A*4", c2, 20), 20), "10")
    check("hp variable x is X", highprec.format_hp(highprec.evaluate("x+1", c2, 20), 20), "1")
    check("hp Ans", highprec.format_hp(highprec.evaluate("Ans/8", c2, 20), 20), "0.5")
    check("hp trailing equals sign", hp("2+3="), "5")

    # ---------------------------------------------------------------- errors and fallbacks
    for expr, want in [("1/0", "Math ERROR"), ("sqrt(-1)", "Math ERROR"), ("ln(0)", "Math ERROR"), ("ln(-1)", "Math ERROR"),
                       ("0^0", "Math ERROR"), ("(-8)^0.5", "Math ERROR"), ("asin(2)", "Math ERROR"), ("(-1)!", "Math ERROR"),
                       ("2.5!", "Math ERROR"), ("ncr(3, 5)", "Math ERROR"), ("inv(0)", "Math ERROR"), ("0^-1", "Math ERROR"),
                       ("2+", "Syntax ERROR"), ("(2+3", "Syntax ERROR"), ("2 +* 3", "Syntax ERROR"), ("", "Syntax ERROR"),
                       ("sqrt()", "Syntax ERROR"), ("sin(1, 2)", "Syntax ERROR"),
                       ("foo(2)", "unsupported"), ("{1, 2}", "unsupported"), ("5->A", "unsupported"), ("'a'", "unsupported"),
                       ("2 mod 3", "unsupported"), ("G", "unsupported"), ("2^2000000", "Math ERROR")]:
        check(f"hp error {expr!r}", hp(expr), want)
    try:
        highprec.evaluate("1", calc, 5)
        got = "no error"
    except ValueError:
        got = "ValueError"
    check("hp too few digits", got, "ValueError")
    try:
        highprec.evaluate("1", calc, 5000)
        got = "no error"
    except ValueError:
        got = "ValueError"
    check("hp too many digits", got, "ValueError")

    # ---------------------------------------------------------------- angle modes
    for expr, want in [("sin(30)", "0.5"), ("cos(60)", "0.5"), ("tan(45)", "1"), ("sin(90)", "1"), ("cos(90)", "0"), ("sin(180)", "0"),
                       ("cos(180)", "-1"), ("sin(270)", "-1"), ("sin(-90)", "-1"), ("sin(390)", "0.5"), ("cos(3600)", "1"),
                       ("asin(0.5)", "30"), ("acos(0.5)", "60"), ("atan(1)", "45"), ("tan(90)", "Math ERROR"), ("tan(270)", "Math ERROR")]:
        check(f"hp degrees {expr}", hp(expr, 40, "deg"), want)
    for expr, want in [("sin(0)", "0"), ("sin(100)", "1"), ("cos(200)", "-1"), ("cos(100)", "0"), ("atan(1)", "50"), ("tan(100)", "Math ERROR")]:
        check(f"hp gradians {expr}", hp(expr, 40, "grad"), want)
    calc.angle = "rad"
    check("hp radians sin(pi) is tiny", abs(float(highprec.evaluate("sin(pi)", calc, 40))) < 1e-35, True)
    check("hp radians cos(pi)", hp("cos(pi)", 30), "-1")
    check("hp sin of a huge argument", abs(float(highprec.evaluate("sin(1e20)", calc, 30)) - math.sin(1e20)) < 1e-15, True)

    # ---------------------------------------------------------------- against the float functions of Python
    rnd = random.Random(2024)
    bad = 0
    funcs = {"sin": math.sin, "cos": math.cos, "tan": math.tan, "atan": math.atan, "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
             "exp": math.exp, "ln": math.log, "sqrt": math.sqrt, "log": math.log10, "log2": math.log2}
    calc.angle = "rad"
    for _ in range(150):
        x = rnd.uniform(0.05, 12)
        for name, f in funcs.items():
            want = f(x)
            got = float(highprec.evaluate(f"{name}({highprec.Decimal(x)})", calc, 30))        # the exact value of the double
            if abs(got - want) > 1e-14 * max(1.0, abs(want)):
                bad += 1
        s = rnd.uniform(-0.99, 0.99)
        for name, f in (("asin", math.asin), ("acos", math.acos), ("atan", math.atan)):
            calc.angle = "rad"
            if abs(float(highprec.evaluate(f"{name}({highprec.Decimal(s)})", calc, 30)) - f(s)) > 1e-14:
                bad += 1
    check("hp functions agree with Python's math module (150 random points)", bad, 0)
    bad = 0
    for _ in range(100):
        a, b = rnd.uniform(-50, 50), rnd.uniform(0.1, 50)
        for op, f in (("+", lambda p, q: p + q), ("-", lambda p, q: p - q), ("*", lambda p, q: p * q), ("/", lambda p, q: p / q)):
            got = float(highprec.evaluate(f"({a!r}){op}({b!r})", calc, 30))
            if abs(got - f(a, b)) > 1e-13 * max(1.0, abs(f(a, b))):
                bad += 1
        if abs(float(highprec.evaluate(f"{b!r}^{a / 10!r}", calc, 30)) - b ** (a / 10)) > 1e-12 * max(1.0, b ** (a / 10)):
            bad += 1
    check("hp arithmetic and powers agree with floats (100 random pairs)", bad, 0)

    # ---------------------------------------------------------------- identities at 150 digits
    for expr, want in [("sin(0.7)^2+cos(0.7)^2", "1"), ("exp(ln(12345.678))", "12345.678"), ("atan(tan(0.9))", "0.9"),
                       ("sinh(2)^2-cosh(2)^2", "-1"), ("sqrt(2)^2", "2"), ("asin(sin(0.3))", "0.3"), ("sin(2*0.4)-2*sin(0.4)*cos(0.4)", "0"),
                       ("4*atan(1)-pi", "0"), ("ln(exp(37.25))", "37.25"), ("cosh(0.001)-1-sinh(0.0005)^2*2", "0")]:
        calc.angle = "rad"
        d = highprec.evaluate(expr, calc, 150)
        check(f"hp identity {expr} (to 140 digits)", abs(d - highprec.Decimal(want)) < highprec.Decimal(10) ** -140, True)

    # ---------------------------------------------------------------- the API setting
    e = Engine()
    check("api default precision", e.settings()["precision"], 0)
    check("api set precision", e.configure({"precision": 40})["settings"]["precision"], 40)
    r = e.evaluate("sqrt(2)")
    check("api precise answer", (r["text"], r["digits"], r["kind"]), ("1.41421356237309504880168872420969807857", 40, "number"))
    check("api precise answer has no fallback note", "note" in r, False)
    check("api Ans keeps full precision", e.evaluate("Ans^2")["text"], "2")
    check("api typed digits are kept exactly", e.evaluate("sqrt(2)-1.4142135623730951")["text"].startswith("-5.1198"), True)
    r = e.evaluate("{1, 2}")
    check("api fallback gives a note", (r["ok"], r["text"], r["note"].startswith("Calculated with normal precision")), (True, "{1, 2}", True))
    check("api fallback result has no digits field", "digits" in r, False)
    e.evaluate("5->A")
    check("api assignment still works", e.evaluate("A*2")["text"], "10")
    check("api precise error", (e.evaluate("1/0")["ok"], e.evaluate("1/0")["error"]), (False, "Math ERROR"))
    check("api precise syntax error", e.evaluate("2+")["error"], "Syntax ERROR")
    e.evaluate("1/3")
    check("api history has the long text", e.history()[-1], {"expr": "1/3", "text": "0." + "3" * 40})
    state = e.save_state()
    e2 = Engine()
    check("api saved precision loads", e2.load_state(state)["settings"]["precision"], 40)
    check("api loaded engine works precisely", e2.evaluate("1/3")["text"], "0." + "3" * 40)
    for bad_value in (5, 1001, -1, 2.5, "50", True, None):
        check(f"api rejects precision {bad_value!r}", e.configure({"precision": bad_value})["ok"], False)
    check("api precision unchanged after bad values", e.settings()["precision"], 40)
    check("api precision off", e.configure({"precision": 0})["settings"]["precision"], 0)
    check("api normal answer again", e.evaluate("sqrt(2)")["text"], "1.414213562")
    e.configure({"precision": 16})
    check("api minimum precision 16", e.evaluate("1/3")["text"], "0." + "3" * 16)
    e.configure({"precision": 1000})
    check("api maximum precision 1000", len(e.evaluate("pi")["text"]), 1001)
    check("api reset turns precision off", e.reset()["precision"], 0)
    bad_state = json.loads(state)
    bad_state["precision"] = 7
    check("api refuses a saved session with a bad precision", Engine().load_state(json.dumps(bad_state))["ok"], False)
    e.configure({"precision": 30, "angle": "deg"})
    check("api precise degrees", e.evaluate("sin(30)")["text"], "0.5")
    check("api precise tan(90) error", e.evaluate("tan(90)")["error"], "Math ERROR")
    check("hp covers hp functions", run("hp('sqrt(2)', 20)").text, "1.4142135623730950488")
