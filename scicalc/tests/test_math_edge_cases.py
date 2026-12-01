"""Checks: awkward inputs that once gave wrong answers (huge parameters, extreme tails, cancellation, oscillation).
Reference values were computed with SciPy and are written in here, so the test needs nothing installed.
Run alone with  python run_tests.py math_edge_cases"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "--topic", "math_edge_cases"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")


def checks_math_edge_cases_49(check, run):
    """reference values for hard inputs: distributions, Bessel functions, root finders, quadratics, cubics, limits"""
    import math
    from scicalc import lib_algebra as A, lib_distributions as D, lib_numerical as N, lib_special_functions as S
    from scicalc.errors import CalcError

    def close(label, got, want, rel=1e-8):
        got = float(got)
        check(label, abs(got - want) <= rel * max(abs(want), 1e-300), True)

    def fails(label, fn, *args):
        try:
            fn(*args)
            check(label, "returned a value", "an error")
        except (CalcError, ValueError):
            check(label, "an error", "an error")

    # probability densities and counts with huge parameters (they used to overflow or underflow)
    close("chisq_pdf(1000, 1000)", D.chisq_pdf(1000, 1000), 0.00891913393475)
    close("beta_pdf(0.5, 1000, 1000)", D.beta_pdf(0.5, 1000, 1000), 35.6780222917)
    close("binom_pmf(5000, 10000, 0.5)", D.binom_pmf(5000, 10000, 0.5), 0.00797864613938, 1e-9)
    close("binom_cdf(5000, 10000, 0.5)", D.binom_cdf(5000, 10000, 0.5), 0.50398932307, 1e-9)
    close("hypergeom_pmf big", D.hypergeom_pmf(500, 10000, 5000, 1000), 0.0265894299613, 1e-8)
    close("hypergeom_cdf big", D.hypergeom_cdf(500, 10000, 5000, 1000), 0.513294714981, 1e-8)
    close("poisson_cdf(1000, 1000)", D.poisson_cdf(1000, 1000), 0.508409367169, 1e-9)
    close("t_pdf(0, 1000)", D.t_pdf(0, 1000), 0.398843, 1e-5)
    close("gamma_pdf(1000, 1000, 1)", D.gamma_pdf(1000, 1000, 1), 0.012615, 1e-3)
    check("f_pdf at 0", (D.f_pdf(0, 1, 5), D.f_pdf(0, 2, 5), D.f_pdf(0, 4, 5)), (float("inf"), 1.0, 0.0))

    # counts must be whole numbers
    fails("binom_pmf(1.9, 5, 0.5)", D.binom_pmf, 1.9, 5, 0.5)
    fails("binom_cdf(1, 5.5, 0.5)", D.binom_cdf, 1, 5.5, 0.5)
    fails("poisson_cdf(1.9, 2)", D.poisson_cdf, 1.9, 2)
    fails("geom_pmf(1.5, 0.5)", D.geom_pmf, 1.5, 0.5)
    fails("hypergeom_pmf(1.9, 10.9, 5.9, 4.9)", D.hypergeom_pmf, 1.9, 10.9, 5.9, 4.9)
    check("5.0 counts as a whole number", D.binom_pmf(3.0, 5.0, 0.5), 0.3125)

    # inverse distributions with heavy tails, high probabilities and extreme probabilities
    close("t_inv(0.975, 0.5)", D.t_inv(0.975, 0.5), 164.55767348)
    close("t_inv(0.9, 1.5)", D.t_inv(0.9, 1.5), 2.19639841757)
    close("t_inv(0.025, 3)", D.t_inv(0.025, 3), -3.18244630528)
    close("chisq_inv(0.999, 1)", D.chisq_inv(0.999, 1), 10.8275661707)
    close("chisq_inv(0.5, 50)", D.chisq_inv(0.5, 50), 49.334936734)
    close("norm_inv(1e-15)", D.norm_inv(1e-15), -7.94134532617, 1e-11)
    close("norm_inv(1e-100)", D.norm_inv(1e-100), -21.273453561, 1e-10)
    close("norm_inv(0.975)", D.norm_inv(0.975), 1.95996398454, 1e-10)
    close("norm_between(10, 11)", D.norm_between(10, 11), 7.6196619582e-24, 1e-8)
    close("norm_between(-11, -10)", D.norm_between(-11, -10), 7.6196619582e-24, 1e-8)

    # Bessel functions: large order, zeros of J0, large argument
    close("J20(30)", S.bessel_j(20, 30), 0.0048310199934, 1e-9)
    close("J0(100)", S.bessel_j(0, 100), 0.0199858503042, 1e-9)
    close("J5(0.5)", S.bessel_j(5, 0.5), 8.05362724136e-06, 1e-9)
    close("J50(40)", S.bessel_j(50, 40), 0.000681852435318, 1e-9)
    close("J2(6000)", S.bessel_j(2, 6000), -0.00347144970168, 1e-8)
    close("Y0(1)", S.bessel_y(0, 1), 0.0882569642157, 1e-9)
    close("Y1 at the first zero of J0", S.bessel_y(1, 2.404825557695773), 0.102746682438, 1e-9)
    close("Y1(20)", S.bessel_y(1, 20), -0.165511614363, 1e-9)
    close("Y3(0.5)", S.bessel_y(3, 0.5), -42.0594943047, 1e-9)

    # root finders
    fails("newton cycle", N.root_newton, "x^3-2*x+2", 0)
    close("newton scale-free", N.root_newton("1e-12*(x-1)", 0), 1.0)
    fails("bisection with no steps", N.root_bisection, "x^2-2", 0, 2, 1e-7, 0)
    close("bisection small function", N.root_bisection("1e-12*(x-1)", 0, 100), 1.0, 1e-6)
    check("bisection endpoint root", (N.root_bisection("x", 0, 2), N.root_bisection("x-2", 0, 2)), (0.0, 2.0))

    # cancellation in quadratics and cubics
    check("quadratic small root", (A.quad_root1(1, 1e16, 1), A.quad_root2(1, 1e16, 1)), (-1e-16, -1e16))
    for co in [(1, -6, 11, -6), (1, 0, 1e-15, 1e-15), (-2.5e-8, -2e6, -2e-8, -2.9), (1, -3, 3, -1), (3.5e-11, 1.5e6, -1.85, 2.79)]:
        r = A.cubic_real_root(*co)
        f = sum(c * r ** (3 - i) for i, c in enumerate(co))
        size = sum(abs(c) * abs(r) ** (3 - i) for i, c in enumerate(co))
        check(f"cubic {co} has a root", abs(f) <= 1e-9 * size, True)
    check("cubic with three real roots gives the largest", round(A.cubic_real_root(1, -6, 11, -6), 9), 3.0)
    fails("cubic with a = 0", A.cubic_real_root, 0, 1, 2, 3)

    # limits that do not exist are not invented
    from scicalc import lib_calculus as C
    fails("limit of cos(1/x) at 0", C.limit, "cos(1/x)", 0)
    fails("limit of sin(x) at infinity", C.limit_inf, "sin(x)")
    close("limit of (exp(x)-1)/x at 0", C.limit("(exp(x)-1)/x", 0), 1.0)
    close("limit of 1/x at infinity", C.limit_inf("1/x"), 0.0)
    close("limit of (1+1/x)^x at infinity", C.limit_inf("(1+1/x)^x"), math.e, 1e-7)

    # statistics: sums of floats are added with fsum, so large offsets and cancelling values do not lose digits
    from fractions import Fraction
    from scicalc import lib_finance_stats_basic as F, lib_regression as G, lib_inference as I

    close("mean keeps a small value between huge ones", float(str(F.mean_(1e16, 1.0, -1e16))), 1 / 3, 1e-12)
    check("mean through the calculator", run("mean(1e16, 1, -1e16)").text, "0.3333333333")
    big = [1e9 + 0.1 * k for k in range(10)]
    exact_mean = sum(Fraction(v) for v in big) / 10
    exact_var = sum((Fraction(v) - exact_mean) ** 2 for v in big) / 9
    close("variance with a large offset", F.variance_(*big), float(exact_var), 1e-9)
    close("population variance with a large offset", F.population_variance(*big), float(exact_var * 9 / 10), 1e-9)
    close("stdev with a large offset", F.stdev_(*big), float(exact_var) ** 0.5, 1e-9)
    close("variance of 1e12+1 .. 1e12+4", F.variance_(1e12 + 1, 1e12 + 2, 1e12 + 3, 1e12 + 4), 1.6666666666667, 1e-12)
    close("mean of 1e12+1 .. 1e12+4", F.mean_(1e12 + 1, 1e12 + 2, 1e12 + 3, 1e12 + 4), 1000000000002.5, 1e-15)
    xs = [1e9 + i for i in range(8)]
    ys = [3 * v + 0.5 * (i % 3) for i, v in enumerate(xs)]
    fx, fy = [Fraction(v) for v in xs], [Fraction(v) for v in ys]
    mx, my = sum(fx) / 8, sum(fy) / 8
    exact_cov = sum((a - mx) * (b - my) for a, b in zip(fx, fy)) / 7
    close("covariance with a large offset", G.covariance(*xs, *ys), float(exact_cov), 1e-9)
    close("population covariance with a large offset", I.cov_pop(*xs, *ys), float(exact_cov * 7 / 8), 1e-9)
    check("exact numbers stay exact", run("mean(1, 2, 4)").text, "2.333333333")

    # integrals and derivatives report their own accuracy
    import math
    check("adaptive integral of x^2", run("num_integrate_adaptive('x^2', 0, 3)").text, "9")
    close("adaptive integral of sin on [0, pi]", N.num_integrate_adaptive("sin(x)", 0, math.pi), 2.0, 1e-12)
    close("adaptive integral of sqrt(x) (singular slope at 0)", N.num_integrate_adaptive("sqrt(x)", 0, 1), 2 / 3, 1e-9)
    close("adaptive integral of a fast oscillation", N.num_integrate_adaptive("sin(50*x)", 0, 10), (1 - math.cos(500)) / 50, 1e-8)
    close("adaptive integral of a Gaussian", N.num_integrate_adaptive("exp(-x^2)", -5, 5), math.sqrt(math.pi) * math.erf(5), 1e-8)
    for expr, a, b, true in [("sqrt(x)", 0, 1, 2 / 3), ("exp(-x^2)", -5, 5, math.sqrt(math.pi) * math.erf(5)), ("abs(x-0.3)", 0, 1, 0.29)]:
        got, err = N._adaptive(expr, a, b, 1e-10, 1e-12)
        check(f"error estimate of {expr} covers the real error", abs(got - true) <= err, True)
    fails("adaptive integral of 1/x on (0, 1] does not converge", N.num_integrate_adaptive, "1/x", 0, 1)
    fails("adaptive integral needs a tolerance", N.num_integrate_adaptive, "x", 0, 1, 0, 0)
    check("zero-width interval", run("num_integrate_error('x', 2, 2)").text, "0")
    check("Simpson error estimate", run("num_simpson_error('x^4', 0, 1, 4)").text, "0.0005208333333")
    fails("Simpson error estimate needs n divisible by 4", N.num_simpson_error, "x", 0, 1, 6)
    for expr, x, true in [("x^3", 2, 12.0), ("sin(x)", 1, math.cos(1)), ("exp(x)", 10, math.exp(10)), ("x^2", 1e6, 2e6),
                          ("sin(1000*x)", 0.3, 1000 * math.cos(300)), ("sin(x)", 1e8, math.cos(1e8)), ("x^3", 1e-5, 3e-10),
                          ("exp(x)", -50, math.exp(-50)), ("sin(1e6*x)", 0.2, 1e6 * math.cos(2e5))]:
        got, err = N._ridders(expr, x)
        check(f"derivative of {expr} at {x}: error estimate covers the real error", abs(got - true) <= max(3 * err, 1e-12 * abs(true)), True)
    check("derivative through the calculator", run("num_derivative('x^3', 2)").text, "12")
    check("derivative error through the calculator", run("num_derivative_error('5', 1)").text, "6.217248938×10^-14")
    check("newton at a big scale", run("root_newton('x^2-2e10', 1e5)").text, "141421.3562")

