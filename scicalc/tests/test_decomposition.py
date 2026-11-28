"""Checks: matrix decompositions (lib_decomp.py).  Run alone with  python run_tests.py decomposition"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "--topic", "decomposition"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import math
import random

from ..arithmetic import Mat

from typing import Any


def checks_decomposition_44(check, run, ex):
    """matrix decompositions"""

    def lit(M):
        return "{" + ", ".join("{" + ", ".join(repr(v) for v in row) + "}" for row in M) + "}"

    def val(expr) -> Any:
        v = run(expr).value
        return [[float(x) for x in row] for row in v] if isinstance(v, Mat) else [float(x) for x in v]

    def prod(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]

    def tr(A):
        return [list(r) for r in zip(*A)]

    def close(A, B, tol=1e-8):
        return len(A) == len(B) and all(len(r) == len(s) and all(abs(x - y) <= tol * max(1.0, abs(y)) for x, y in zip(r, s)) for r, s in zip(A, B))

    def det(M) -> Any:                                              # Laplace expansion: independent of the LU code
        n = len(M)
        if n == 1:
            return M[0][0]
        return sum((-1) ** j * M[0][j] * det([r[:j] + r[j + 1:] for r in M[1:]]) for j in range(n))

    ident = lambda n: [[float(i == j) for j in range(n)] for i in range(n)]      # noqa: E731

    # ---------------------------------------------------------------- known answers
    ex("lu_l known", "lu_l({{4, 3}, {2, 1}})", Mat(((1, 0), (0.5, 1))))
    ex("lu_u known", "lu_u({{4, 3}, {2, 1}})", Mat(((4, 3), (0, -0.5))))
    ex("lu_p swaps rows", "lu_p({{2, 1}, {4, 3}})", Mat(((0, 1), (1, 0))))
    ex("qr_q known", "qr_q({{3, 0}, {4, 5}})", Mat(((0.6, -0.8), (0.8, 0.6))))
    ex("qr_r known", "qr_r({{3, 0}, {4, 5}})", Mat(((5, 4), (0, 3))))
    check("chol known entries", [[round(x, 9) for x in r] for r in val("chol({{4, 2}, {2, 3}})")], [[2.0, 0.0], [1.0, 1.414213562]])
    ex("eigvals symmetric", "eigvals({{2, 1}, {1, 2}})", (1, 3))
    check("eigvals {{1,2},{3,4}}", [round(x, 9) for x in val("eigvals({{1, 2}, {3, 4}})")], [-0.372281323, 5.372281323])
    check("eigvals of a rotation are complex", [(complex(z).real, complex(z).imag) for z in run("eigvals({{0, -1}, {1, 0}})").value], [(0.0, -1.0), (0.0, 1.0)])
    ex("eigvals repeated (Jordan block)", "eigvals({{2, 1}, {0, 2}})", (2, 2))
    ex("eigvals 1 x 1", "eigvals({{5}})", (5,))
    ex("eigvals triangular", "eigvals({{1, 2, 3}, {0, 4, 5}, {0, 0, 6}})", (1, 4, 6))
    check("eigvec 1 of {{2,1},{1,2}}", [round(x, 9) for x in val("eigvec({{2, 1}, {1, 2}}, 1)")], [0.707106781, -0.707106781])
    check("eigvec 2 of {{2,1},{1,2}}", [round(x, 9) for x in val("eigvec({{2, 1}, {1, 2}}, 2)")], [0.707106781, 0.707106781])
    check("eigvec of a Jordan block", [round(x, 9) for x in val("eigvec({{2, 1}, {0, 2}}, 1)")], [1.0, 0.0])
    check("svd_vals known", val("svd_vals({{3, 0}, {0, 4}})"), [4.0, 3.0])
    check("svd_vals 2 x 3", [round(x, 9) for x in val("svd_vals({{1, 2, 3}, {4, 5, 6}})")], [9.508032001, 0.772869636])
    check("svd_vals of zeros", val("svd_vals({{0, 0}, {0, 0}})"), [0.0, 0.0])
    check("cond known", round(float(run("cond({{1, 2}, {3, 4}})").value), 9), 14.933034374)
    check("cond of the identity", float(run("cond({{1, 0}, {0, 1}})").value), 1.0)
    check("cond of an ill-conditioned matrix", round(float(run("cond({{1, 1}, {1, 1.0000001}})").value) / 4e7, 6), 1.0)

    # ---------------------------------------------------------------- the defining properties on random matrices
    rnd = random.Random(77)
    bad = {"lu": 0, "qr": 0, "chol": 0, "eig": 0, "eigvec": 0, "svd": 0, "gen": 0}
    for _ in range(120):
        n = rnd.randint(2, 6)
        A = [[round(rnd.uniform(-9, 9), 2) for _ in range(n)] for _ in range(n)]
        L, U, P = (val(f"{f}({lit(A)})") for f in ("lu_l", "lu_u", "lu_p"))
        if not (close(prod(P, A), prod(L, U)) and all(abs(L[i][j]) < 1e-12 for i in range(n) for j in range(i + 1, n)) and all(abs(L[i][i] - 1) < 1e-12 for i in range(n))
                and all(abs(U[i][j]) < 1e-12 for i in range(n) for j in range(i))):
            bad["lu"] += 1
        m = rnd.randint(2, 6)
        B = [[round(rnd.uniform(-9, 9), 2) for _ in range(n)] for _ in range(m)]
        Q, R = val(f"qr_q({lit(B)})"), val(f"qr_r({lit(B)})")
        if not (close(prod(Q, R), B) and close(prod(tr(Q), Q), ident(m)) and all(abs(R[i][j]) < 1e-12 for i in range(m) for j in range(min(i, n))) and all(R[i][i] >= -1e-12 for i in range(min(m, n)))):
            bad["qr"] += 1
        S = prod(A, tr(A))
        S = [[round(S[i][j] + (0.5 if i == j else 0), 4) for j in range(n)] for i in range(n)]
        S = [[(S[i][j] + S[j][i]) / 2 for j in range(n)] for i in range(n)]
        C = val(f"chol({lit(S)})")
        if not close(prod(C, tr(C)), S, 1e-7):
            bad["chol"] += 1
        ev = val(f"eigvals({lit(S)})")
        if not (ev == sorted(ev) and abs(sum(ev) - sum(S[i][i] for i in range(n))) < 1e-6 * max(1, abs(sum(ev))) and abs(math.prod(ev) - det(S)) < 1e-6 * max(1.0, abs(det(S)))):
            bad["eig"] += 1
        for k in range(1, n + 1):
            v = val(f"eigvec({lit(S)}, {k})")
            Sv = [sum(S[i][j] * v[j] for j in range(n)) for i in range(n)]
            if not (abs(math.sqrt(sum(t * t for t in v)) - 1) < 1e-6 and all(abs(Sv[i] - ev[k - 1] * v[i]) < 1e-6 * max(1.0, abs(ev[k - 1])) for i in range(n))):
                bad["eigvec"] += 1
                break
        sv = val(f"svd_vals({lit(B)})")
        frob = sum(x * x for r in B for x in r)
        if not (sv == sorted(sv, reverse=True) and abs(sum(s * s for s in sv) - frob) < 1e-8 * frob and (m != n or abs(math.prod(sv) - abs(det(B))) < 1e-6 * max(1.0, abs(det(B))))):
            bad["svd"] += 1
        g = list(run(f"eigvals({lit(A)})").value)
        if not (len(g) == n and abs(sum(complex(z) for z in g) - sum(A[i][i] for i in range(n))) < 1e-6 * max(1.0, sum(abs(A[i][i]) for i in range(n)))
                and abs(math.prod(complex(z) for z in g) - det(A)) < 1e-5 * max(1.0, abs(det(A)))):
            bad["gen"] += 1
        for k, z in enumerate(g, 1):
            if isinstance(z, complex):
                continue
            v = val(f"eigvec({lit(A)}, {k})")
            Av = [sum(A[i][j] * v[j] for j in range(n)) for i in range(n)]
            if any(abs(Av[i] - z * v[i]) > 1e-5 * max(1.0, abs(z)) for i in range(n)):
                bad["eigvec"] += 1
                break
    for key, count in bad.items():
        check(f"decomposition property check: {key} (120 random matrices)", count, 0)

    # ---------------------------------------------------------------- special cases
    ex("lu of a singular matrix", "lu_u({{1, 2}, {2, 4}})", Mat(((2, 4), (0, 0))))
    ex("qr of the zero matrix", "qr_r({{0, 0}, {0, 0}})", Mat(((0, 0), (0, 0))))
    ex("lu of the identity", "lu_l({{1, 0}, {0, 1}})", Mat(((1, 0), (0, 1))))
    check("cond of a rectangular matrix", round(float(run("cond({{1, 2, 3}, {4, 5, 6}})").value), 4), round(9.508032001 / 0.772869636, 4))

    # ---------------------------------------------------------------- errors
    for expr, want in [("lu_l({{1, 2, 3}, {4, 5, 6}})", "Math ERROR"), ("eigvals({{1, 2, 3}, {4, 5, 6}})", "Math ERROR"),
                       ("chol({{1, 2}, {3, 4}})", "Math ERROR"), ("chol({{1, 2}, {2, 1}})", "Math ERROR"), ("chol({{0, 0}, {0, 0}})", "Math ERROR"),
                       ("cond({{1, 2}, {2, 4}})", "Math ERROR"), ("eigvec({{1, 2}, {3, 4}}, 3)", "Math ERROR"), ("eigvec({{1, 2}, {3, 4}}, 0)", "Math ERROR"),
                       ("eigvec({{0, -1}, {1, 0}}, 1)", "Math ERROR"), ("lu_l({1, 2})", "Argument ERROR"), ("qr_q(5)", "Argument ERROR"),
                       ("svd_vals({{1, i}, {2, 3}})", "Argument ERROR"), ("eigvals({{1, 2}, {3, 4}}, 2)", "Argument ERROR"), ("eigvec({{1, 2}, {3, 4}})", "Argument ERROR"),
                       ("eigvec({{1, 2}, {3, 4}}, 1.5)", "Math ERROR")]:
        try:
            got = run(expr).text
        except Exception as err:
            got = getattr(err, "message", type(err).__name__)
        check(f"decomposition error {expr}", got, want)
    big = "{" + ", ".join("{1}" for _ in range(31)) + "}"
    try:
        run(f"svd_vals({big})")
        got = "no error"
    except Exception as err:
        got = getattr(err, "message", "?")
    check("matrix size limit (30 x 30)", got, "Math ERROR")
    nonsym = "{" + ", ".join("{" + ", ".join(str((i * 7 + j * 3) % 5 + (j > i)) for j in range(11)) + "}" for i in range(11)) + "}"
    try:
        run(f"eigvals({nonsym})")
        got = "no error"
    except Exception as err:
        got = getattr(err, "message", "?")
    check("eigenvalues of a non-symmetric 11 x 11 matrix are refused", got, "Math ERROR")
