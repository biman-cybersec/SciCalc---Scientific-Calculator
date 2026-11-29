"""Checks: educational mode (lib_education.py).  Run alone with  python run_tests.py education"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "--topic", "education"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")


def checks_education_48(check, run, ex):
    """educational mode: explanations, practice problems and marking"""
    from scicalc import lib_education as E

    def text(expr):
        try:
            return run(expr).text
        except Exception as err:
            return getattr(err, "message", type(err).__name__)

    topics = list(E.PRACTICE_TOPICS)

    # every topic, level and many seeds: a problem is made, its own answer is marked correct, and a wrong answer is not
    for t in topics:
        made = fine = wrong = 0
        for level in (1, 2, 3):
            for seed in range(1, 41):
                try:
                    p = E.make_problem(t, level, seed)
                    made += 1
                    good = E.check_answer(t, level, seed, p["answer"])
                    fine += good["correct"]
                    bad = E.check_answer(t, level, seed, "x = 123457" if t in ("linear", "quadratic") else "12345.678")
                    wrong += not bad["correct"]
                except Exception as err:
                    check(f"{t} level {level} seed {seed}", f"{type(err).__name__}: {err}", "a problem")
        check(f"{t}: 120 problems made", made, 120)
        check(f"{t}: the model answer is marked correct", fine, 120)
        check(f"{t}: a wrong answer is marked wrong", wrong, 120)
    check("same seed, same problem", E.make_problem("derivative", 2, 7)["problem"], E.make_problem("derivative", 2, 7)["problem"])
    check("different seeds vary", len({E.make_problem("linear", 1, s)["problem"] for s in range(1, 30)}) > 15, True)
    check("levels differ", E.make_problem("linear", 1, 3)["problem"] != E.make_problem("linear", 3, 3)["problem"], True)

    # equivalent forms of a right answer are accepted
    for t, lv, sd, ans, want in [("linear", 1, 1, "-7", True), ("linear", 1, 1, "x=-7", True), ("linear", 1, 1, " x = -7 ", True), ("linear", 1, 1, "-14/2", True), ("linear", 1, 1, "x=7", False),
                                 ("quadratic", 1, 1, "6, 2", True), ("quadratic", 1, 1, "x=2 and x=6", True), ("quadratic", 1, 1, "2", False), ("quadratic", 1, 1, "2, 6, 7", False),
                                 ("quadratic", 3, 1, "-1+2*sqrt(2), -1-2*sqrt(2)", True), ("quadratic", 3, 1, "1.8284271247, -3.8284271247", True),
                                 ("fractions", 1, 1, "1", True), ("fractions", 1, 1, "2/2", True), ("fractions", 1, 1, "0.5", False), ("fractions", 2, 1, "5/6", True),
                                 ("fractions", 2, 1, "10/12", True), ("derivative", 1, 1, "-20x^3+2", True), ("derivative", 1, 1, "2-20*x^3", True), ("derivative", 1, 1, "-20x^3", False),
                                 ("derivative", 3, 1, "cos(x)/x^5-5*sin(x)/x^6", True), ("derivative", 3, 1, "(x*cos(x)-5*sin(x))/x^6", True),
                                 ("integral", 2, 1, "e^(3x)/3", True), ("integral", 2, 1, "e^(3x)/3 + C", True), ("integral", 2, 1, "e^(3x)/3 + 7", True), ("integral", 2, 1, "3e^(3x)", False),
                                 ("expand", 1, 1, "x^2+4x-5", True), ("expand", 1, 1, "4x+x^2-5", True), ("expand", 1, 1, "(x+5)(x-1)", False), ("expand", 1, 1, "x^2+4x+5", False),
                                 ("factor", 1, 1, "(x-1)(x-2)", True), ("factor", 1, 1, "(x-2)*(x-1)", True), ("factor", 1, 1, "x^2-3x+2", False), ("factor", 1, 1, "(x-1)(x-3)", False),
                                 ("factor", 2, 1, "3(x-1)(x-5)", True), ("factor", 2, 1, "(3x-3)(x-5)", False), ("limit", 1, 1, "10", True), ("limit", 2, 1, "5", True), ("limit", 2, 1, "5.0", True),
                                 ("limit", 1, 1, "9", False)]:
        got = E.check_answer(t, lv, sd, ans)["correct"]
        check(f"{t} {lv} seed {sd}: {ans!r} is {'right' if want else 'wrong'}", got, want)

    # messages
    check("empty answer", E.check_answer("linear", 1, 1, "  ")["message"], "Type your answer first.")
    check("unreadable answer", E.check_answer("derivative", 1, 1, "2+")["message"].startswith("I could not read that"), True)
    check("expand: right value, not expanded", "not fully expanded" in E.check_answer("expand", 1, 1, "(x+5)(x-1)")["message"], True)
    check("factor: right value, not factored", "not factored" in E.check_answer("factor", 1, 1, "x^2-3x+2")["message"], True)
    check("wrong number of solutions", "2 solution" in E.check_answer("quadratic", 1, 1, "2")["message"], True)
    check("letters not allowed in a number answer", E.check_answer("fractions", 1, 1, "a")["correct"], False)

    # explanations
    for topic, expr, want in [("factor", "x^2-5*x+6", "Result: (x - 2)*(x - 3)"), ("factor", "x^2+1", "no rational roots"), ("expand", "(x+2)*(x+3)", "Result: x^2 + 5*x + 6"),
                              ("expand", "(x+1)^2", "(a + b)^2 = a^2 + 2ab + b^2"), ("limit", "sin(x)/x at 0", "Result: 1"), ("limit", "x^2+1 at 3", "Result: 10"),
                              ("derivative", "x^2", "Result: 2*x"), ("integral", "2*x*cos(x^2)", "Substitution"), ("solve", "x^2+x-6=0", "Solution: x = -3, x = 2")]:
        got = E.explain_text(topic, expr)
        check(f"explain {topic} {expr}", want in got, True)
    for expr, want in [("explain('derivative', 'x*sin(x)')", "Product rule"), ("explain('solve', '2*x+4=0')", "Solution: x = -2"), ("explain('limit', 'sin(x)/x')", "Argument ERROR"),
                       ("explain('poetry', 'x')", "Argument ERROR"), ("explain('derivative', '')", "Argument ERROR"), ("explain(1, 2)", "Argument ERROR"), ("explain('derivative', 'x^')", "Syntax ERROR")]:
        check(f"{expr}", want in text(expr), True)

    # calculator functions
    for expr, want in [("practice('quadratic', 1, 1)", "Solve x^2 - 8*x + 12 = 0. Give all the solutions, separated by commas."), ("practice('factor')", "Factor completely: x^2 - 3*x + 2"),
                       ("practice_answer('fractions', 2, 1)", "5/6"), ("practice_hint('derivative', 1, 1)", "Power rule: the derivative of c*x^n is c*n*x^(n-1); a constant has derivative 0."),
                       ("practice_check('linear', 1, 1, 'x=5')", "Not quite. Substitute your answer back into the equation to check it."), ("practice_check('limit', 2, 1, '5')", "That is the right value."),
                       ("practice('linear', 4, 1)", "Argument ERROR"), ("practice('linear', 1, -1)", "Argument ERROR"), ("practice('algebra')", "Argument ERROR"),
                       ("practice_check('linear', 1, 1, 5)", "Argument ERROR"), ("practice_check('linear', 1, 1)", "Argument ERROR")]:
        check(f"{expr}", text(expr), want)
    check("practice solution has the working", "Solution: x = -7" in text("practice_solution('linear', 1, 1)"), True)
