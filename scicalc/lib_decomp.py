"""Matrix decompositions: LU, QR, Cholesky, eigenvalues and eigenvectors, singular values, condition number

Module 45 of 50.  Pure Python, no extra libraries.  Matrices are typed {{1, 2}, {3, 4}} and every answer comes back
as a real matrix or list that the calculator can use in further calculations.
"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "lib_decomp"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import math
from fractions import Fraction

from .errors import ArgumentError, MathError
from .registry import register
from .arithmetic import Lst, Mat
from .lib_vectors_matrices import _fr
from .lib_lists_matrices import _M, _S
from .lib_powers_rounding import _whole
from .lib_equations_tables import _clean_roots, _roots_of

# ======================================================================================
#  MATRIX DECOMPOSITIONS (10)
#  lu_l, lu_u, lu_p   P A = L U with partial pivoting (square matrix, up to 30 x 30)
#  qr_q, qr_r         A = Q R with Q orthogonal and R upper triangular (diagonal of R not negative)
#  chol               A = L L^T for a symmetric positive-definite matrix
#  eigvals            eigenvalues (real and complex) of a square matrix: symmetric up to 30 x 30,
#                     other matrices up to 10 x 10 (from the exact characteristic polynomial)
#  eigvec             the k-th unit eigenvector (real eigenvalues)
#  svd_vals           singular values, largest first (one-sided Jacobi: small values stay accurate)
#  cond               2-norm condition number = largest / smallest singular value
# ======================================================================================
_DEC = "Matrix Decompositions"
_LIMIT = 30
_TINY = 1e-12


def _mf(name, desc, args, example):
    return register(name, _DEC, desc, args, exact=True, lists=True, example=example)


def _rows(M, square=False):
    """The matrix as rows of floats (real numbers only, at most 30 x 30)."""
    M = _M(M)
    if len(M) > _LIMIT or len(M[0]) > _LIMIT:
        raise MathError(f"the matrix can be at most {_LIMIT} x {_LIMIT}")
    if square and len(M) != len(M[0]):
        raise MathError("this needs a square matrix")
    out = []
    for row in M:
        r = []
        for v in row:
            if isinstance(v, complex):
                raise ArgumentError("matrix decompositions need real numbers")
            r.append(float(v))
        out.append(r)
    return out


def _clean(rows):
    """A Mat from float rows with rounding noise (1e-17 and the like) set to zero."""
    scale = max((abs(v) for r in rows for v in r), default=0.0)
    cut = _TINY * max(scale, 1.0)
    return Mat(tuple(0 if abs(v) < cut else v for v in r) for r in rows)


def _is_symmetric(A):
    n = len(A)
    scale = max((abs(v) for r in A for v in r), default=1.0) or 1.0
    return all(abs(A[i][j] - A[j][i]) <= 1e-12 * scale for i in range(n) for j in range(i))


# ---------------------------------------------------------------- LU
def _lu(A):
    n = len(A)
    U = [r[:] for r in A]
    L = [[0.0] * n for _ in range(n)]
    perm = list(range(n))
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(U[i][k]))
        if p != k:
            U[k], U[p] = U[p], U[k]
            L[k], L[p] = L[p], L[k]
            perm[k], perm[p] = perm[p], perm[k]
        if U[k][k] != 0:
            for i in range(k + 1, n):
                f = U[i][k] / U[k][k]
                L[i][k] = f
                for j in range(k, n):
                    U[i][j] -= f * U[k][j]
    for i in range(n):
        L[i][i] = 1.0
    P = [[1.0 if perm[i] == j else 0.0 for j in range(n)] for i in range(n)]
    return L, U, P


@_mf("lu_l", "L of the LU decomposition P A = L U (unit lower triangular, partial pivoting): lu_l({{4, 3}, {2, 1}})", 1, "lu_l({{4, 3}, {2, 1}}) => {{1, 0}, {0.5, 1}}")
def lu_l(M):
    return _clean(_lu(_rows(M, True))[0])


@_mf("lu_u", "U of the LU decomposition P A = L U (upper triangular): lu_u({{4, 3}, {2, 1}})", 1, "lu_u({{4, 3}, {2, 1}}) => {{4, 3}, {0, -0.5}}")
def lu_u(M):
    return _clean(_lu(_rows(M, True))[1])


@_mf("lu_p", "Permutation matrix P of the LU decomposition P A = L U: lu_p({{2, 1}, {4, 3}})", 1, "lu_p({{2, 1}, {4, 3}}) => {{0, 1}, {1, 0}}")
def lu_p(M):
    return _clean(_lu(_rows(M, True))[2])


# ---------------------------------------------------------------- QR (Householder)
def _qr(A):
    m, n = len(A), len(A[0])
    R = [r[:] for r in A]
    Q = [[1.0 if i == j else 0.0 for j in range(m)] for i in range(m)]
    for k in range(min(m - 1, n)):
        x = [R[i][k] for i in range(k, m)]
        norm = math.sqrt(sum(v * v for v in x))
        if norm == 0:
            continue
        alpha = -norm if x[0] > 0 else norm
        v = x[:]
        v[0] -= alpha
        vn = math.sqrt(sum(t * t for t in v))
        if vn == 0:
            continue
        v = [t / vn for t in v]
        for j in range(n):                                   # R = H R
            d = sum(v[i] * R[k + i][j] for i in range(m - k))
            for i in range(m - k):
                R[k + i][j] -= 2 * v[i] * d
        for i in range(m):                                   # Q = Q H
            d = sum(Q[i][k + t] * v[t] for t in range(m - k))
            for t in range(m - k):
                Q[i][k + t] -= 2 * d * v[t]
    for k in range(min(m, n)):                               # make the diagonal of R not negative
        if R[k][k] < 0:
            R[k] = [-t for t in R[k]]
            for i in range(m):
                Q[i][k] = -Q[i][k]
    for i in range(m):
        for j in range(min(i, n)):
            R[i][j] = 0.0                                    # below the diagonal is zero by construction
    return Q, R


@_mf("qr_q", "Q of the QR decomposition A = Q R (orthogonal Q, Householder): qr_q({{3, 0}, {4, 5}})", 1, "qr_q({{3, 0}, {4, 5}}) => {{0.6, -0.8}, {0.8, 0.6}}")
def qr_q(M):
    return _clean(_qr(_rows(M))[0])


@_mf("qr_r", "R of the QR decomposition A = Q R (upper triangular, diagonal not negative): qr_r({{3, 0}, {4, 5}})", 1, "qr_r({{3, 0}, {4, 5}}) => {{5, 4}, {0, 3}}")
def qr_r(M):
    return _clean(_qr(_rows(M))[1])


# ---------------------------------------------------------------- Cholesky
@_mf("chol", "Cholesky factor L (lower triangular) with A = L L^T for a symmetric positive-definite matrix: chol({{4, 2}, {2, 3}})", 1, "chol({{4, 2}, {2, 3}}) => {{2, 0}, {1, 1.414213562}}")
def chol(M):
    A = _rows(M, True)
    if not _is_symmetric(A):
        raise MathError("the matrix must be symmetric")
    n = len(A)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = A[i][j] - sum(L[i][k] * L[j][k] for k in range(j))
            if i == j:
                if s <= 1e-14 * max(1.0, abs(A[i][i])):
                    raise MathError("the matrix is not positive definite")
                L[i][i] = math.sqrt(s)
            else:
                L[i][j] = s / L[j][j]
    return _clean(L)


# ---------------------------------------------------------------- eigenvalues, eigenvectors
def _jacobi(A):
    """Eigenvalues and eigenvectors (as columns) of a real symmetric matrix by Jacobi rotations."""
    n = len(A)
    a = [r[:] for r in A]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _ in range(100):
        off = sum(a[i][j] ** 2 for i in range(n) for j in range(i))
        if off < 1e-30 * max(1.0, sum(a[i][i] ** 2 for i in range(n))):
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(a[p][q]) < 1e-300:
                    continue
                theta = (a[q][q] - a[p][p]) / (2 * a[p][q])
                t = math.copysign(1.0, theta) / (abs(theta) + math.sqrt(theta * theta + 1))
                c = 1 / math.sqrt(t * t + 1)
                s = t * c
                for k in range(n):
                    akp, akq = a[k][p], a[k][q]
                    a[k][p], a[k][q] = c * akp - s * akq, s * akp + c * akq
                for k in range(n):
                    apk, aqk = a[p][k], a[q][k]
                    a[p][k], a[q][k] = c * apk - s * aqk, s * apk + c * aqk
                for k in range(n):
                    vkp, vkq = v[k][p], v[k][q]
                    v[k][p], v[k][q] = c * vkp - s * vkq, s * vkp + c * vkq
    return [a[i][i] for i in range(n)], v


def _charpoly(A):
    """Coefficients (highest power first) of det(x I - A), exactly, by the Faddeev-LeVerrier method."""
    n = len(A)
    Q = [[_fr(v) for v in row] for row in A]
    ident = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    coef: list = [Fraction(1)]
    Mk = [[Fraction(0)] * n for _ in range(n)]
    for k in range(1, n + 1):
        AM = [[sum(Q[i][t] * Mk[t][j] for t in range(n)) for j in range(n)] for i in range(n)]
        Mk = [[AM[i][j] + coef[-1] * ident[i][j] for j in range(n)] for i in range(n)]
        AMk = [[sum(Q[i][t] * Mk[t][j] for t in range(n)) for j in range(n)] for i in range(n)]
        coef.append(-sum((AMk[i][i] for i in range(n)), Fraction(0)) / k)
    return coef


def _eigen(A):
    """All eigenvalues, real ones first in ascending order, then complex ones."""
    n = len(A)
    if n == 1:
        return [A[0][0]]
    if _is_symmetric(A):
        vals, _ = _jacobi(A)
        return sorted(vals)
    if n > 10:
        raise MathError("eigenvalues of a non-symmetric matrix are limited to 10 x 10 (symmetric matrices go up to 30 x 30)")
    return _clean_roots(_roots_of([float(c) for c in _charpoly(A)]))


def _tidy(z):
    return complex(z) if isinstance(z, complex) else z


@_mf("eigvals", "Eigenvalues of a square matrix (real ones ascending, then complex ones): eigvals({{2, 1}, {1, 2}})", 1, "eigvals({{2, 1}, {1, 2}}) => {1, 3}")
def eigvals(M):
    A = _rows(M, True)
    return Lst(_tidy(z) for z in _eigen(A))


def _solve(A, b):
    """Gaussian elimination with partial pivoting (a nearly singular matrix is fine: this is used for inverse iteration)."""
    n = len(A)
    M = [A[i][:] + [b[i]] for i in range(n)]
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(M[i][k]))
        M[k], M[p] = M[p], M[k]
        if abs(M[k][k]) < 1e-300:
            M[k][k] = 1e-300
        for i in range(k + 1, n):
            f = M[i][k] / M[k][k]
            for j in range(k, n + 1):
                M[i][j] -= f * M[k][j]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    return x


def _unit(v):
    norm = math.sqrt(sum(t * t for t in v))
    v = [t / norm for t in v]
    for t in v:
        if abs(t) > 1e-9:
            if t < 0:
                v = [-q for q in v]
            break
    return v


@_mf("eigvec", "The k-th unit eigenvector (same order as eigvals; real eigenvalues only; first non-zero entry positive): eigvec({{2, 1}, {1, 2}}, 2)", 2, "eigvec({{2, 1}, {1, 2}}, 2) => {0.7071067812, 0.7071067812}")
def eigvec(M, k):
    A = _rows(M, True)
    n = len(A)
    k = _whole(_S(k), "k")
    if not 1 <= k <= n:
        raise MathError(f"k must be between 1 and {n}")
    if _is_symmetric(A):
        vals, vecs = _jacobi(A)
        order = sorted(range(n), key=lambda i: vals[i])
        col = order[k - 1]
        return Lst(_snap(t) for t in _unit([vecs[i][col] for i in range(n)]))
    lam = _eigen(A)[k - 1]
    if isinstance(lam, complex):
        raise MathError("this eigenvalue is complex; only real eigenvectors are available")
    shifted = [[A[i][j] - (lam + 1e-10 * max(1.0, abs(lam)) if i == j else 0.0) for j in range(n)] for i in range(n)]
    x = [1.0 + 0.1 * i for i in range(n)]
    for _ in range(4):
        x = _solve(shifted, x)
        norm = math.sqrt(sum(t * t for t in x))
        x = [t / norm for t in x]
    return Lst(_snap(t) for t in _unit(x))


def _snap(t):
    return 0 if abs(t) < 1e-10 else t


# ---------------------------------------------------------------- singular values
def _singular(A):
    """Singular values (largest first) by one-sided Jacobi rotations."""
    m, n = len(A), len(A[0])
    cols = [[A[i][j] for i in range(m)] for j in range(n)]
    for _ in range(60):
        rotated = False
        for p in range(n - 1):
            for q in range(p + 1, n):
                alpha = sum(t * t for t in cols[p])
                beta = sum(t * t for t in cols[q])
                gamma = sum(a * b for a, b in zip(cols[p], cols[q]))
                if abs(gamma) <= 1e-15 * math.sqrt(alpha * beta) or gamma == 0:
                    continue
                rotated = True
                zeta = (beta - alpha) / (2 * gamma)
                t = math.copysign(1.0, zeta) / (abs(zeta) + math.sqrt(1 + zeta * zeta))
                c = 1 / math.sqrt(1 + t * t)
                s = c * t
                cp, cq = cols[p], cols[q]
                cols[p] = [c * a - s * b for a, b in zip(cp, cq)]
                cols[q] = [s * a + c * b for a, b in zip(cp, cq)]
        if not rotated:
            break
    return sorted((math.sqrt(sum(t * t for t in c)) for c in cols), reverse=True)


@_mf("svd_vals", "Singular values of a matrix, largest first: svd_vals({{3, 0}, {0, 4}})", 1, "svd_vals({{3, 0}, {0, 4}}) => {4, 3}")
def svd_vals(M):
    A = _rows(M)
    if len(A) < len(A[0]):                                   # use the transpose: same singular values, fewer columns
        A = [list(r) for r in zip(*A)]
    return Lst(0 if s < _TINY * max(1.0, max(abs(v) for r in A for v in r)) else s for s in _singular(A))


@_mf("cond", "2-norm condition number (largest / smallest singular value; large = results lose digits): cond({{1, 2}, {3, 4}})", 1, "cond({{1, 2}, {3, 4}}) => 14.93303437")
def cond(M):
    s = svd_vals(M)
    if s[-1] == 0:
        raise MathError("the matrix is singular, its condition number is infinite")
    return s[0] / s[-1]
