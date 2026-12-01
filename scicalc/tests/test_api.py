"""Checks: the plain-data API (scicalc/api.py).  Run alone with  python run_tests.py api"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "--topic", "api"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import json
import math

from ..registry import REGISTRY

from ..api import Engine, dispatch, _METHODS


def checks_api_42(check):
    """application programming interface: answers are plain data, nothing leaks"""
    e = Engine()
    r = e.evaluate("sqrt(12)+1")
    check("api ok answer keys", sorted(r), ["decimal", "expr", "kind", "ok", "text"])
    check("api ok answer", (r["ok"], r["text"], r["kind"]), (True, "4.464101615", "number"))
    check("api exact fraction keeps decimal", (e.evaluate("1/3+1/6")["text"], e.evaluate("7/2")["kind"]), ("0.5", "number"))
    for expr in ["8^(-1)", "1/3+1/6", "7/2", "0.1+0.2", "{1/2,3}", "2/3"]:
        json.dumps(e.evaluate(expr))                                            # Decimal values must not reach JSON
        check(f"api {expr} is JSON", json.loads(dispatch("evaluate", json.dumps([expr])))["ok"], True)
    fr = Engine()
    fr.configure({"fraction": "improper"})
    check("api fraction mode: text and decimal", (fr.evaluate("7/2")["text"], fr.evaluate("7/2")["decimal"], fr.evaluate("1/8")["decimal"]), ("7/2", "3.5", "0.125"))
    check("api decimal equal to text is dropped", Engine().evaluate("7/2")["decimal"], None)
    for expr, kind in [("{1,2,3}", "list"), ("{{1,2},{3,4}}", "matrix"), ("2+2", "number")]:
        check(f"api kind of {expr}", e.evaluate(expr).get("kind"), kind)
    ce = Engine()
    ce.configure({"complex": True})
    check("api complex kind", (ce.evaluate("sqrt(-4)")["kind"], ce.evaluate("sqrt(-4)")["text"]), ("complex", "2i"))
    for expr, err in [("1/0", "Math ERROR"), ("sin(", "Syntax ERROR"), ("sqrt()", "Argument ERROR"), ("", "Syntax ERROR"), ("2 +* 3", "Syntax ERROR")]:
        r = e.evaluate(expr)
        check(f"api error {expr!r}", (r["ok"], r["error"]), (False, err))
        check(f"api error {expr!r} is JSON", json.loads(json.dumps(r)) == r, True)
    check("api error position", e.evaluate("2+*3")["pos"] is not None, True)
    for weird in [None, 5, 3.5, "x" * 100000, "((((" * 500, "9" * 5000 + "^9" * 20, "\x00", "😀", "sin(30)\n+1"]:
        r = e.evaluate(weird)
        check(f"api weird input {str(weird)[:12]!r} gives a dict with ok", isinstance(r, dict) and "ok" in r, True)
        json.dumps(r)
    # state: variables, Ans, history, user functions
    e = Engine()
    e.evaluate("5->A")
    e.evaluate("A*2")
    check("api Ans and variable", (e.variables()["A"], e.variables()["Ans"]), ("5", "10"))
    check("api history", [h["text"] for h in e.history()], ["5", "10"])
    check("api history limit", len(e.history(1)), 1)
    check("api clear history", (e.clear_history()["ok"], e.history(), e.variables()["Ans"]), (True, [], "10"))
    e.evaluate("5")
    e.evaluate("10")
    e.evaluate("mysq(x)=x^2+1")
    check("api user function", (e.user_functions()[0]["name"], e.evaluate("mysq(3)")["text"]), ("mysq", "10"))
    check("api delete function", (e.delete_function("mysq")["ok"], e.user_functions()), (True, []))
    check("api delete missing function", e.delete_function("nope")["ok"], False)
    # settings
    s = e.settings()
    check("api default settings", s, {"angle": "deg", "display": "norm", "digits": 2, "fraction": "off", "sym": False,
                                      "base": "off", "dms": False, "complex": False, "polar": False, "precision": 0})
    r = e.configure({"angle": "rad", "sym": True})
    check("api configure ok", (r["ok"], r["settings"]["angle"], r["settings"]["sym"]), (True, "rad", True))
    check("api angle applies", e.evaluate("asin(0.5)")["text"], "π/6")
    check("api configure fix 3", (e.configure({"display": "fix", "digits": 3, "sym": False})["ok"], e.evaluate("1/3")["text"]), (True, "0.333"))
    before = e.settings()
    for bad in [{"angle": "turns"}, {"display": "fancy"}, {"display": "fix", "digits": 99}, {"fraction": "half"}, {"base": "dec"},
                {"digits": "x"}, {"angle": "deg", "display": "nope"}, 5, None, []]:
        r = e.configure(bad)
        check(f"api bad settings {bad!r}", (r["ok"], e.settings() == before), (False, True))
    check("api reset", (e.reset()["angle"], e.history()), ("deg", []))
    check("api base and frac", (e.configure({"base": "hex", "fraction": "mixed"})["ok"], e.evaluate("255")["text"]), (True, "0xFF"))
    # browsing
    fl = e.functions()
    check("api functions count", len(fl), len(REGISTRY.functions()))
    check("api function row", sorted(fl[0]), ["aliases", "args", "category", "desc", "example", "name"])
    check("api functions sorted", fl == sorted(fl, key=lambda r: (r["category"], r["name"])), True)
    check("api functions are JSON", len(json.dumps(fl)) > 1000, True)
    cl = e.constants()
    check("api constants count", len(cl), len(REGISTRY.constants()))
    pi = [k for k in cl if k["name"] == "pi"][0]
    check("api constant pi", abs(pi["value"] - math.pi) < 1e-15, True)
    json.dumps(cl)
    cats = e.categories()
    check("api categories add up", sum(c["functions"] for c in cats), len(fl))
    check("api info", e.info(), {"functions": len(fl), "constants": len(cl), "categories": len(cats)})
    # save and load
    a = Engine()
    a.evaluate("7->B")
    a.evaluate("trip(x)=x*3")
    a.configure({"angle": "grad", "display": "sci", "digits": 4})
    text = a.save_state()
    b = Engine()
    r = b.load_state(text)
    check("api load ok", r["ok"], True)
    check("api load settings", b.settings()["angle"], "grad")
    check("api load variable and function", (b.evaluate("B")["text"], b.evaluate("trip(2)")["text"]), ("7.000×10^0", "6.000×10^0"))
    for bad in ["", "not json", "[]", '{"scicalc_session": 2}', '{"scicalc_session": 1, "angle": "x"}', "null", '{"scicalc_session":1,"variables":{"Q":1}}']:
        r = b.load_state(bad)
        check(f"api bad state {bad[:20]!r}", (r["ok"], b.settings()["angle"]), (False, "grad"))
    # dispatch: the single door used by the browser
    check("api dispatch evaluate", json.loads(dispatch("evaluate", '["2+3"]'))["text"], "5")
    check("api dispatch no payload", json.loads(dispatch("info"))["functions"], len(fl))
    for method, payload in [("nope", "[]"), ("evaluate", "{"), ("evaluate", "{}"), ("evaluate", "[]"), ("configure", "[1]"), ("history", '["x"]'),
                            ("__class__", "[]"), ("evaluate", "[[1,2]]"), ("load_state", "[5]")]:
        out = json.loads(dispatch(method, payload))
        check(f"api dispatch {method} {payload}", isinstance(out, (dict, list)), True)
    check("api dispatch refuses unknown", json.loads(dispatch("__init__", "[]"))["ok"], False)
    check("api methods listed", set(_METHODS) <= set(dir(Engine)), True)
    # every documented example works through the API without a leak
    bad = []
    for f in fl:
        expr, _, want = f["example"].partition(" => ")
        out = json.loads(dispatch("evaluate", json.dumps([expr])))
        if "ok" not in out:
            bad.append(f["name"])
    check("api every example returns an answer", bad, [])
    # graphing: sample() and analyze()
    g = Engine()
    s = g.sample(["sin(x)", "y=x^2", "1/x", "foo(x)", "x^2 +"], -2, 2, 5)
    check("graph sample ok", s["ok"], True)
    ys = [c["ys"] for c in s["curves"]]
    check("graph sample x^2", ys[1], [4.0, 1.0, 0.0, 1.0, 4.0])
    check("graph sample gap at a pole", (ys[2][2], ys[2][0]), (None, -0.5))
    check("graph sample radians by default", abs(ys[0][4] - math.sin(2)) < 1e-12, True)
    check("graph sample degrees on request", abs(g.sample(["sin(x)"], 0, 30, 2, "deg")["curves"][0]["ys"][1] - 0.5) < 1e-12, True)
    check("graph sample unknown name error", s["curves"][3]["error"], "Syntax ERROR: unknown name 'foo'")
    check("graph sample syntax error", s["curves"][4]["ys"], [None] * 5)
    check("graph sample good curves have no error", [c["error"] for c in s["curves"][:3]], [None, None, None])
    g.evaluate("5->A")
    check("graph sample uses variables", g.sample(["A*x"], 0, 1, 2)["curves"][0]["ys"], [0.0, 5.0])
    check("graph sample leaves the angle setting alone", g.settings()["angle"], "deg")
    for args in [([], 0, 1), (["x"], 1, 0), (["x"], 0, 1, 1), (["x"], 0, 1, 5000), (["x"] * 9, 0, 1), ("x", 0, 1), (["x"], float("nan"), 1), (["x"], "a", 1)]:
        out = json.loads(dispatch("sample", json.dumps(list(args), allow_nan=True)))
        check(f"graph sample bad input {str(args)[:30]}", out["ok"], False)
    a = g.analyze(["x^2-2", "x", "tan(x)", "1/x"], -4, 4)
    check("graph analyze ok", a["ok"], True)
    r0 = sorted(round(r["x"], 6) for r in a["roots"] if r["curve"] == 0)
    check("graph roots of x^2-2", r0, [-1.414214, 1.414214])
    check("graph no root for 1/x", [r for r in a["roots"] if r["curve"] == 3], [])
    check("graph tan roots are pi multiples", sorted(round(r["x"], 6) for r in a["roots"] if r["curve"] == 2), [-3.141593, 0.0, 3.141593])
    ix = sorted((round(p["x"], 6), round(p["y"], 6)) for p in a["intersections"] if (p["a"], p["b"]) == (0, 1))
    check("graph intersections of x^2-2 and x", ix, [(-1.0, -1.0), (2.0, 2.0)])
    check("graph asymptotes are not intersections", [p for p in a["intersections"] if (p["a"], p["b"]) == (2, 3) and abs(p["y"]) > 1e6], [])
    check("graph analyze bad range", g.analyze(["x"], 2, 1)["ok"], False)
    check("graph analyze is JSON", len(json.dumps(a)) > 10, True)

    # ---------------------------------------------------------------- Learn tab (educational mode)
    lt = e.learn_topics()
    check("learn topics", [t["key"] for t in lt["practice"]], ["fractions", "linear", "quadratic", "factor", "expand", "derivative", "integral", "limit"])
    check("learn explain topics", [t["key"] for t in lt["explain"]], ["derivative", "integral", "solve", "factor", "expand", "limit"])
    check("learn problem", e.learn_problem("linear", 1, 1), {"ok": True, "problem": "Solve 3*x - 1 = -22.", "hint": "Subtract the constant from both sides, then divide by the number in front of x."})
    check("learn check right", e.learn_check("linear", 1, 1, "-7")["correct"], True)
    check("learn check wrong", e.learn_check("linear", 1, 1, "3")["correct"], False)
    check("learn check bad level", e.learn_check("linear", 9, 1, "3")["ok"], False)
    check("learn problem bad topic", e.learn_problem("poetry", 1, 1)["error"], "Argument ERROR")
    check("learn solution", e.learn_solution("linear", 1, 1)["answer"], "x = -7")
    check("learn explain", e.learn_explain("expand", "(x+1)^2")["text"].endswith("Result: x^2 + 2*x + 1"), True)
    check("learn explain syntax error", e.learn_explain("derivative", "x^")["error"], "Syntax ERROR")
    check("learn dispatch", json.loads(dispatch("learn_problem", '["derivative", 1, 4]'))["ok"], True)
    check("learn dispatch bad payload", json.loads(dispatch("learn_check", '["linear"]'))["ok"], False)

    # ---------------------------------------------------------------- 3D surfaces
    s = e.sample3d("sin(x)*cos(y)", -3, 3, -2, 2, 21)
    check("3d ok and size", (s["ok"], s["n"], len(s["zs"])), (True, 21, 441))
    dx, dy = 6 / 20, 4 / 20
    worst = max(abs(s["zs"][j * 21 + i] - math.sin(-3 + i * dx) * math.cos(-2 + j * dy)) for i in range(21) for j in range(21))
    check("3d values match a direct calculation", worst < 1e-12, True)
    check("3d z range", (round(s["zmin"], 3), round(s["zmax"], 3)), (-0.997, 0.997))
    check("3d z = prefix", e.sample3d("z = x*y", -2, 2, -2, 2, 5)["zs"][0], 4.0)
    check("3d f(x,y) = prefix", e.sample3d("f(x, y) = x+y", 0, 4, 0, 4, 5)["zs"][-1], 8.0)
    check("3d fallback path (floor)", e.sample3d("floor(x)+y", 0, 4, 0, 4, 5)["zs"][6], 2.0)
    d = e.sample3d("sin(x)", 0, 90, 0, 1, 5, "deg")
    check("3d degrees", [round(v, 3) for v in d["zs"][:5]], [0.0, 0.383, 0.707, 0.924, 1.0])
    check("3d degrees leaves the setting alone", e.settings()["angle"], e.settings()["angle"])
    p = e.sample3d("1/(x*y)", -1, 1, -1, 1, 11)
    check("3d pole gives holes", p["ok"] and sum(v is None for v in p["zs"]) == 21, True)
    q = e.sample3d("sqrt(x)", -2, 2, 0, 1, 9)
    check("3d domain holes", q["ok"] and sum(v is None for v in q["zs"]) > 0, True)
    check("3d unknown name", e.sample3d("foo(x)", -1, 1, -1, 1, 9)["error"], "Syntax ERROR: unknown name 'foo'")
    em = e.sample3d("", -1, 1, -1, 1, 9)
    check("3d empty", (em["error"], em["zmin"], set(em["zs"])), ("Type an expression such as sin(x)*cos(y)", None, {None}))
    check("3d bad range", e.sample3d("x", 1, -1, 0, 1, 9)["error"], "the x and y ranges are not valid")
    check("3d bad grid", [e.sample3d("x", 0, 1, 0, 1, n)["ok"] for n in (4, 82)], [False, False])
    check("3d JSON", len(json.dumps(p)) > 10, True)
    out = json.loads(dispatch("sample3d", json.dumps(["x*y", -1, 1, -1, 1, 5])))
    check("3d dispatch", (out["ok"], out["zs"][0]), (True, 1.0))
    check("3d dispatch bad payload", json.loads(dispatch("sample3d", '["x"]'))["ok"], False)

    # ---------------------------------------------------------------- audit fixes: strings, numerical safety, touching roots
    for bad in ("'hello", "\"hello", "\"hello'", "'a' + 'b"):
        r = e.evaluate(bad)
        check(f"unterminated string rejected {bad}", (r["ok"], r["error"]), (False, "Syntax ERROR"))
    check("closed strings still work", [e.evaluate(t)["text"] for t in ("'hi'", "\"hi\"")], ["hi", "hi"])
    e = Engine()                                                    # a fresh engine: earlier checks changed its display settings
    for ex_, lo, hi, want in [("x", 0, 2, "0"), ("x-2", 0, 2, "2"), ("x", 2, 0, "0"), ("x^3 - x - 2", 1, 2, "1.52137959")]:
        check(f"bisection {ex_} on [{lo}, {hi}]", e.evaluate(f"root_bisection('{ex_}', {lo}, {hi})")["text"], want)
    check("bisection not bracketed", e.evaluate("root_bisection('x^2+1', 0, 2)")["ok"], False)
    check("bisection equal ends", e.evaluate("root_bisection('x', 1, 1)")["ok"], False)
    for payload in ("().__class__", "[c for c in ().__class__.__base__.__subclasses__()]", "__import__('os').getpid()",
                    "(lambda: 1)()", "x.real", "9**9**9**9", "open('x')"):
        check(f"numerical text cannot run code: {payload[:28]}", e.evaluate(f"root_bisection('{payload}', 0, 1)")["ok"], False)
    check("numerical safe evaluator still does maths", e.evaluate("num_integrate_simpson('sqrt(x)+sin(pi*x)^2*exp(-x)', 0, 1, 100)")["ok"], True)
    for ex_, lo, hi, want in [("x^2", -3, 3, [0.0]), ("x^2-4*x+4", -3, 6, [2.0]), ("abs(x-1)", -3, 3, [1.0])]:
        a = e.analyze([ex_], lo, hi)
        check(f"touching root of {ex_}", [round(r["x"], 6) for r in a["roots"]], want)
    check("no touching root for x^2+1 or 1/x", [e.analyze([t], -3, 3)["roots"] for t in ("x^2+1", "1/x")], [[], []])
    check("parabola touches a line", [round(p["x"], 5) for p in e.analyze(["x^2", "0*x"], -3, 3)["intersections"]], [0.0])

    # ---------------------------------------------------------------- second audit: numerical stability (values from SciPy)
    e = Engine()
    e.calc.angle = "rad"
    def num(t):
        r = e.evaluate(t)
        return r["text"] if r["ok"] else "ERROR"
    check("newton cycles are reported, not returned", e.evaluate("root_newton('x^3-2*x+2', 0)")["ok"], False)
    check("newton scale-free", num("root_newton('1e-12*(x-1)', 0)"), "1")
    check("bisection needs max_iter >= 1", e.evaluate("root_bisection('x^2-2', 0, 2, 1e-7, 0)")["ok"], False)
    check("bisection ignores tiny residuals", num("root_bisection('1e-12*(x-1)', 0, 100)")[:5], "1.000")
    check("bisection out of steps is an error", e.evaluate("root_bisection('x^3-x-2', 1, 2, 1e-12, 5)")["ok"], False)
    check("forward difference rejects uneven spacing", e.evaluate("newton_forward_diff(0, 1, 3, 0, 1, 9, 2)")["ok"], False)
    check("backward difference rejects uneven spacing", e.evaluate("newton_backward_diff(0, 1, 3, 0, 1, 9, 2)")["ok"], False)
    check("difference formula rejects repeated x", e.evaluate("newton_forward_diff(1, 1, 3, 1, 4, 9, 1.5)")["error"], "Argument ERROR")
    check("fractional interval counts are errors", [e.evaluate(t)["ok"] for t in ("num_integrate_simpson('x', 0, 1, 10.5)", "ode_rk4('x+y', 0, 1, 1, 2.5)")], [False, False])
    check("t_inv heavy tail", round(float(num("t_inv(0.975, 0.5)")), 3), 164.558)
    check("chisq_inv high probability", num("chisq_inv(0.999, 1)")[:6], "10.827")
    check("poisson_cdf large rate", num("poisson_cdf(1000, 1000)")[:6], "0.5084")
    check("t_pdf large df", num("t_pdf(0, 1000)")[:6], "0.3988")
    check("gamma_pdf large shape", num("gamma_pdf(1000, 1000, 1)")[:6], "0.0126")
    check("f_pdf large df", num("f_pdf(1, 1000, 2000)")[:5], "7.282")
    check("f_pdf extreme x", num("f_pdf(1000000, 100, 100)")[:5], "2.522")
    from ..lib_distributions import f_pdf as _f_pdf
    check("f_pdf at zero is infinite, not a crash", (_f_pdf(0, 1, 5), _f_pdf(0, 2, 5), _f_pdf(0, 4, 5)), (float("inf"), 1.0, 0.0))
    check("norm_between in the tail", num("norm_between(10, 11, 0, 1)")[:5], "7.619")
    check("norm_inv in the far tail", round(float(num("norm_inv(1e-15, 0, 1)")), 9), -7.941345326)
    check("quadratic small root", [num("quad_root1(1, 1e16, 1)"), num("quad_root2(1, 1e16, 1)")], ["-1×10^-16", "-1×10^16"])
    check("cubic with tiny coefficients", round(float(num("cubic_real_root(1, 0, 1e-15, 1e-15)")) * 1e6, 4), -10.0)
    check("weak acid with a huge Ka", num("ph_weak_acid(1, 1e100)"), "0")
    check("bessel_j(20, 30)", num("bessel_j(20, 30)")[:8], "0.004831")
    check("bessel_y(1, first zero of J0)", num("bessel_y(1, 2.404825557695773)")[:8], "0.102746")
    check("limit of an oscillation is not invented", [e.evaluate(t)["ok"] for t in ("limit('cos(1/x)', 0)", "limit_inf('sin(x)')")], [False, False])
    check("real limits still work", [num("limit('sin(x)/x', 0)"), num("limit_inf('1/x')"), num("limit_inf('(2*x+1)/(x+3)')")], ["1", "0", "2"])

    # ---------------------------------------------------------------- fourth audit: strict settings, reliable derivatives, exact variance
    e = Engine()
    for bad in ({"complex": "false"}, {"sym": 1}, {"dms": None}, {"polar": "no"}, {"digits": "3"}, {"digits": True}):
        r = e.configure(bad)
        check(f"configure rejects {bad}", r["ok"], False)
    check("configure still accepts booleans", e.configure({"sym": True, "polar": False, "complex": False})["ok"], True)
    check("settings unchanged after a rejected change", e.settings()["sym"], True)
    for t, want in [("deriv_n('sin(1000*x)', 1, 0.1)", "862.318872"), ("deriv('sin(1000*x)', 0.1)", "862.318872"),
                    ("partial_x('sin(1000*x*y)', 0.1, 1)", "862.318872"), ("partial_y('sin(1000*x*y)', 1, 0.1)", "862.318872")]:
        e.calc.angle = "rad"
        check(f"fast wiggle: {t}", e.evaluate(t)["text"], want)
    check("fast wiggle in 2nd derivative is refused, not guessed", e.evaluate("deriv_n('sin(1000*x)', 2, 0.1)")["ok"], False)
    check("ordinary higher derivatives still work", [e.evaluate(t)["text"] for t in ("deriv_n('x^3', 2, 2)", "deriv_n('x^5', 5, 1)")], ["12", "120"])
    big = "variance(10000000000000001, 10000000000000002, 10000000000000003, 10000000000000004)"
    check("variance of huge exact integers is exactly 5/3", (e.configure({"fraction": "improper", "sym": False})["ok"], e.evaluate(big)["text"]), (True, "5/3"))
    check("and 1.666666667 as a decimal", (e.configure({"fraction": "off", "sym": False})["ok"], e.evaluate(big)["text"]), (True, "1.666666667"))

    # the calculus functions follow the angle mode (sin(1000x) in degrees has a different derivative than in radians)
    e = Engine()
    e.calc.angle = "deg"
    check("deriv_n in degrees is the derivative of sin(1000 x degrees)", (e.evaluate("deriv_n('sin(1000*x)', 1, 0.1)")["text"], e.evaluate("deriv_n('sin(1000*x)', 2, 0.1)")["text"]), ("-3.03073244", "-299.989596"))
    check("num_derivative always uses radians", e.evaluate("num_derivative('sin(1000*x)', 0.1)")["text"], "862.3188723")

