"""Symbolic maths core: expression trees, parser, printer, simplification, derivatives, expansion and factoring

Module 47 of 52.  A small computer-algebra engine written for SciCalc (no outside libraries).  Expressions are
immutable tuples that are always kept in a canonical form by the constructors `add`, `mul`, `pow_` and `fn`:

    ("n", Fraction)            exact number
    ("s", "x")                 symbol (e, pi and i are the constants)
    ("+", (terms...))          sum         ("*", (factors...))   product
    ("^", base, exponent)      power       ("f", "sin", arg)     function call

All angles are radians.  The functions in lib_symbolic.py turn this engine into calculator functions.
"""

if __name__ == "__main__":      # run directly (e.g. VS Code "Run Python File"): test this file instead of failing on its relative imports
    import os
    import runpy
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    while not os.path.exists(os.path.join(_root, "run_tests.py")):
        _root = os.path.dirname(_root)
    sys.path.insert(0, _root)
    sys.argv = ["run_tests.py", "symbolic"]
    runpy.run_path(os.path.join(_root, "run_tests.py"), run_name="__main__")

import cmath
import math
import re
from fractions import Fraction
from functools import lru_cache
from math import gcd
from typing import Any, Optional

from .errors import ArgumentError, CalcSyntaxError, MathError

ZERO: Any = ("n", Fraction(0))
ONE: Any = ("n", Fraction(1))
CONSTANTS = ("e", "pi", "i")
MAX_POWER = 400          # integer powers of exact numbers and expansions stay below this
MAX_TERMS = 4000         # expansion limit


def num(x) -> Any:
    return ("n", Fraction(x))


def sym(name: str) -> Any:
    return ("s", name)


E_: Any = sym("e")
PI_: Any = sym("pi")
I_: Any = sym("i")
_RANK = {"n": 0, "s": 1, "f": 2, "^": 3, "*": 4, "+": 5}


@lru_cache(maxsize=None)
def skey(e):
    return (_RANK[e[0]], repr(e))


@lru_cache(maxsize=None)
def free(e) -> frozenset:
    """The variables (symbols other than e, pi, i) that occur in an expression."""
    k = e[0]
    if k == "n":
        return frozenset()
    if k == "s":
        return frozenset() if e[1] in CONSTANTS else frozenset((e[1],))
    if k == "f":
        return free(e[2])
    if k == "^":
        return free(e[1]) | free(e[2])
    out: frozenset = frozenset()
    for t in e[1]:
        out |= free(t)
    return out


def is_num(e) -> bool:
    return e[0] == "n"


def is_int(e) -> bool:
    return e[0] == "n" and e[1].denominator == 1


# ====================================================================== constructors
def _raw_mul(items) -> Any:
    items = list(items)
    if not items:
        return ONE
    return items[0] if len(items) == 1 else ("*", tuple(items))


def _split_coeff(t) -> Any:
    if t[0] == "*" and t[1][0][0] == "n":
        return t[1][0][1], _raw_mul(t[1][1:])
    return Fraction(1), t


def add(*terms) -> Any:
    const = Fraction(0)
    coll: dict = {}
    stack = list(terms)
    while stack:
        t = stack.pop()
        k = t[0]
        if k == "n":
            const += t[1]
        elif k == "+":
            stack.extend(t[1])
        else:
            c, rest = _split_coeff(t)
            coll[rest] = coll.get(rest, 0) + c
    out = []
    for rest, c in coll.items():
        if c == 0:
            continue
        out.append(rest if c == 1 else mul(num(c), rest))
    if const != 0:
        out.append(num(const))
    if not out:
        return ZERO
    if len(out) == 1:
        return out[0]
    return ("+", tuple(sorted(out, key=skey)))


def _factorize(n: int) -> Optional[dict]:
    if n > 10 ** 12:
        return None
    out: dict = {}
    d = 2
    while d * d <= n:
        while n % d == 0:
            out[d] = out.get(d, 0) + 1
            n //= d
        d += 1 if d == 2 else 2
    if n > 1:
        out[n] = out.get(n, 0) + 1
    return out


def _num_pow(b: Fraction, ex: Fraction) -> Any:
    if ex.denominator == 1:
        n = int(ex)
        if b == 0 and n < 0:
            raise MathError("division by zero")
        if abs(n) > MAX_POWER and abs(b) not in (0, 1):
            raise MathError("the exponent is too large for exact arithmetic")
        return num(b ** n)
    node = ("^", num(b), num(ex))
    if b < 0:
        return node
    if b == 0:
        return ZERO
    fn_, fd_ = _factorize(b.numerator), _factorize(b.denominator)
    if fn_ is None or fd_ is None:
        return node
    primes: dict = dict(fn_)
    for p, k in fd_.items():
        primes[p] = primes.get(p, 0) - k
    coef = Fraction(1)
    nodes = []
    for p, k in primes.items():
        t = k * ex
        whole = math.floor(t)
        frac = t - whole
        coef *= Fraction(p) ** whole
        if frac:
            nodes.append(("^", num(p), num(frac)))
    if coef == 1 and len(nodes) == 1:
        return nodes[0]
    return mul(num(coef), *nodes)


def pow_(b, ex) -> Any:
    if ex == ZERO:
        return ONE
    if ex == ONE:
        return b
    if b == ONE:
        return ONE
    if b[0] == "n" and ex[0] == "n":
        return _num_pow(b[1], ex[1])
    if b == ZERO and ex[0] == "n":
        if ex[1] < 0:
            raise MathError("division by zero")
        return ZERO
    if b == E_ and ex[0] == "f" and ex[1] == "ln":
        return ex[2]
    if ex[0] == "n" and ex[1].denominator == 1:
        if b[0] == "*":
            return mul(*[pow_(f, ex) for f in b[1]])
        if b[0] == "^":
            return pow_(b[1], mul(b[2], ex))
    if b[0] == "*" and b[1][0][0] == "n" and b[1][0][1] > 0 and ex[0] == "n":
        return mul(pow_(b[1][0], ex), pow_(_raw_mul(b[1][1:]), ex))
    if b[0] == "^" and ex[0] == "n" and b[2][0] == "n" and b[2][1] > 0 and b[2][1].denominator > 1 and ex[1] > 0:
        # (x^(1/2))^(1/3) = x^(1/6) is valid for the real values where x^(1/2) exists
        return pow_(b[1], mul(b[2], ex))
    return ("^", b, ex)


def mul(*factors) -> Any:
    coef = Fraction(1)
    powers: dict = {}
    stack = list(factors)
    while stack:
        f = stack.pop()
        k = f[0]
        if k == "n":
            coef *= f[1]
            if coef == 0:
                return ZERO
        elif k == "*":
            stack.extend(f[1])
        else:
            if k == "^":
                b, ex = f[1], f[2]
            else:
                b, ex = f, ONE
            powers.setdefault(b, []).append(ex)
    items = []
    again = False
    for b, exs in powers.items():
        p = pow_(b, add(*exs))
        if p[0] in ("n", "*"):
            again = True
        items.append(p)
    if again:
        return mul(num(coef), *items)      # some powers collapsed into numbers or products: flatten once more
    items.sort(key=skey)
    if not items:
        return num(coef)
    if coef != 1:
        items.insert(0, num(coef))
    return _raw_mul(items)


def neg(e) -> Any:
    return mul(num(-1), e)


def sub(a, b) -> Any:
    return add(a, neg(b))


def div(a, b) -> Any:
    return mul(a, pow_(b, num(-1)))


# ---- exact values of sin and cos at rational multiples of pi
def _sin_pi(c: Fraction) -> Optional[Any]:
    c = c % 2
    if c > 1:
        r = _sin_pi(c - 1)
        return None if r is None else neg(r)
    if c > Fraction(1, 2):
        return _sin_pi(1 - c)
    table = {Fraction(0): ZERO, Fraction(1, 6): num(Fraction(1, 2)), Fraction(1, 4): mul(num(Fraction(1, 2)), pow_(num(2), num(Fraction(1, 2)))),
             Fraction(1, 3): mul(num(Fraction(1, 2)), pow_(num(3), num(Fraction(1, 2)))), Fraction(1, 2): ONE}
    return table.get(c)


def _pi_multiple(arg) -> Optional[Fraction]:
    if arg == ZERO:
        return Fraction(0)
    if arg == PI_:
        return Fraction(1)
    if arg[0] == "*" and len(arg[1]) == 2 and arg[1][0][0] == "n" and arg[1][1] == PI_:
        return arg[1][0][1]
    return None


_ODD = {"sin", "tan", "asin", "atan", "sinh", "tanh"}
_EVEN = {"cos", "cosh"}
FUNCTIONS = ("sin", "cos", "tan", "asin", "acos", "atan", "sinh", "cosh", "tanh", "ln", "abs")


def fn(name: str, arg) -> Any:
    if name in _ODD or name in _EVEN:
        if arg[0] == "n" and arg[1] < 0 or (arg[0] == "*" and arg[1][0][0] == "n" and arg[1][0][1] < 0):
            inner = fn(name, neg(arg))
            return neg(inner) if name in _ODD else inner
    if name in ("sin", "cos", "tan"):
        c = _pi_multiple(arg)
        if c is not None:
            if name == "sin":
                r = _sin_pi(c)
            elif name == "cos":
                r = _sin_pi(c + Fraction(1, 2))
            else:
                s_, c_ = _sin_pi(c), _sin_pi(c + Fraction(1, 2))
                r = None if s_ is None or c_ is None or c_ == ZERO else div(s_, c_)
            if r is not None:
                return r
    if arg == ZERO:
        if name in ("sin", "tan", "asin", "atan", "sinh", "tanh"):
            return ZERO
        if name in ("cos", "cosh"):
            return ONE
        if name == "acos":
            return mul(num(Fraction(1, 2)), PI_)
        if name == "ln":
            raise MathError("ln(0) is not defined")
    if name == "ln":
        if arg == ONE:
            return ZERO
        if arg == E_:
            return ONE
        if arg[0] == "^" and arg[1] == E_:
            return arg[2]
        if arg[0] == "n" and arg[1] < 0:
            raise MathError("ln of a negative number is not real")
        if arg[0] == "n" and arg[1].denominator == 1 and arg[1] > 3:      # ln(100) = 2*ln(10), ln(8) = 3*ln(2)
            n_ = int(arg[1])
            for k_ in range(n_.bit_length(), 1, -1):
                r_ = round(n_ ** (1.0 / k_))
                if r_ > 1 and r_ ** k_ == n_:
                    return mul(num(k_), fn("ln", num(r_)))
        if arg[0] == "n":                                  # ln(1/4) = -2*ln(2)
            fnum, fden = _factorize(arg[1].numerator), _factorize(arg[1].denominator)
            if fnum is not None and fden is not None:
                tot = dict(fnum)
                for p_, k_ in fden.items():
                    tot[p_] = tot.get(p_, 0) - k_
                if len(tot) == 1:
                    (p_, k_), = tot.items()
                    if k_ not in (0, 1):
                        return mul(num(k_), ("f", "ln", num(p_)))
    if name == "abs":
        if arg == E_ or arg == PI_ or (arg[0] == "^" and arg[1] == E_):
            return arg
        if arg[0] == "n":
            return num(abs(arg[1]))
        if arg[0] == "f" and arg[1] == "abs":
            return arg
        if arg[0] == "*" and arg[1][0][0] == "n" and arg[1][0][1] < 0:
            return fn("abs", neg(arg))
        if arg[0] == "^" and arg[2][0] == "n" and arg[2][1].denominator == 1 and arg[2][1] % 2 == 0:
            return arg
    if name in ("asin", "acos", "atan") and arg[0] != "s":
        hit = _inverse_trig(name, arg)
        if hit is not None:
            return hit
    return ("f", name, arg)


def _inverse_trig(name, arg):
    """Exact asin/acos/atan at the usual special values (multiples of pi/12 are not covered)."""
    if name == "asin":
        if arg[0] == "n" and arg[1] < 0:
            return neg(_inverse_trig("asin", neg(arg)) or fn("asin", neg(arg)))
        for c in (Fraction(0), Fraction(1, 6), Fraction(1, 4), Fraction(1, 3), Fraction(1, 2)):
            if _sin_pi(c) == arg:
                return mul(num(c), PI_)
    elif name == "acos":
        for c in (Fraction(0), Fraction(1, 6), Fraction(1, 4), Fraction(1, 3), Fraction(1, 2), Fraction(2, 3), Fraction(3, 4), Fraction(5, 6), Fraction(1)):
            if _sin_pi(c + Fraction(1, 2)) == arg:
                return mul(num(c), PI_)
    else:
        if arg[0] == "n" and arg[1] < 0:
            return neg(_inverse_trig("atan", neg(arg)) or fn("atan", neg(arg)))
        for c in (Fraction(0), Fraction(1, 6), Fraction(1, 4), Fraction(1, 3)):
            sn, cs = _sin_pi(c), _sin_pi(c + Fraction(1, 2))
            if sn is not None and cs is not None and cs != ZERO and div(sn, cs) == arg:
                return mul(num(c), PI_)
    return None


def rebuild(e, f) -> Any:
    """Apply f to every direct child and rebuild the expression through the constructors."""
    k = e[0]
    if k in ("n", "s"):
        return e
    if k == "+":
        return add(*[f(t) for t in e[1]])
    if k == "*":
        return mul(*[f(t) for t in e[1]])
    if k == "^":
        return pow_(f(e[1]), f(e[2]))
    return fn(e[1], f(e[2]))


def subst(e, old, new) -> Any:
    if e == old:
        return new
    if e[0] in ("n", "s"):
        return e
    return rebuild(e, lambda t: subst(t, old, new))


# ====================================================================== parser
_TOKEN = re.compile(r"\s*(?:(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)|([A-Za-z_π][A-Za-z_0-9]*)|(\*\*|[-+*/^(),]))")

_FUNC_NAMES = {"sin", "cos", "tan", "sec", "csc", "cot", "asin", "acos", "atan", "arcsin", "arccos", "arctan", "sinh", "cosh", "tanh", "sech", "csch", "coth",
               "ln", "log", "log10", "log2", "exp", "sqrt", "cbrt", "abs"}


def _tokenize(text: str) -> list:
    out = []
    pos = 0
    text = text.strip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise CalcSyntaxError(f"unexpected character '{text[pos:].strip()[:1]}' in the expression")
        pos = m.end()
        if m.group(1) is not None:
            out.append(("num", m.group(1)))
        elif m.group(2) is not None:
            out.append(("name", m.group(2)))
        else:
            out.append(("op", "^" if m.group(3) == "**" else m.group(3)))
    return out


class _Parser:
    def __init__(self, text: str):
        self.toks = _tokenize(text)
        self.i = 0

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def take(self):
        t = self.peek()
        self.i += 1
        return t

    def expect(self, op):
        if self.take() != ("op", op):
            raise CalcSyntaxError(f"expected '{op}'")

    def parse(self):
        if not self.toks:
            raise CalcSyntaxError("the expression is empty")
        e = self.expr()
        if self.i < len(self.toks):
            raise CalcSyntaxError(f"unexpected '{self.peek()[1]}'")
        return e

    def expr(self):
        terms = [self.term()]
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            t = self.term()
            terms.append(t if op == "+" else neg(t))
        return add(*terms) if len(terms) > 1 else terms[0]

    def term(self):
        f = self.unary()
        while True:
            t = self.peek()
            if t == ("op", "*"):
                self.take()
                f = mul(f, self.unary())
            elif t == ("op", "/"):
                self.take()
                f = div(f, self.unary())
            elif t[0] in ("num", "name") or t == ("op", "("):
                f = mul(f, self.power())          # implicit multiplication: 2x, x(x+1), 3sin(x)
            else:
                return f

    def unary(self):
        t = self.peek()
        if t == ("op", "-"):
            self.take()
            return neg(self.unary())
        if t == ("op", "+"):
            self.take()
            return self.unary()
        return self.power()

    def power(self):
        base = self.atom()
        if self.peek() == ("op", "^"):
            self.take()
            return pow_(base, self.unary())
        return base

    def atom(self):
        t_: Any = self.take()
        kind, val = t_
        if kind == "num":
            return num(Fraction(val))
        if kind == "op" and val == "(":
            e = self.expr()
            self.expect(")")
            return e
        if kind == "name":
            if val == "π":
                val = "pi"
            val = str(val)
            low = val.lower()
            if low in _FUNC_NAMES and self.peek() == ("op", "("):
                self.take()
                args = [self.expr()]
                while self.peek() == ("op", ","):
                    self.take()
                    args.append(self.expr())
                self.expect(")")
                return _call(low, args)
            if len(val) > 1 and self.peek() == ("op", "(") and val not in CONSTANTS:
                raise CalcSyntaxError(f"unknown function '{val}'")
            return sym(val)
        raise CalcSyntaxError("the expression is incomplete" if kind is None else f"unexpected '{val}'")


def _call(name, args) -> Any:
    if name == "log" and len(args) == 2:
        return div(fn("ln", args[0]), fn("ln", args[1]))
    if len(args) != 1:
        raise CalcSyntaxError(f"{name} takes one argument")
    x = args[0]
    if name == "sqrt":
        return pow_(x, num(Fraction(1, 2)))
    if name == "cbrt":
        return pow_(x, num(Fraction(1, 3)))
    if name == "exp":
        return pow_(E_, x)
    if name in ("log", "log10"):
        return div(fn("ln", x), fn("ln", num(10)))
    if name == "log2":
        return div(fn("ln", x), fn("ln", num(2)))
    if name == "sec":
        return pow_(fn("cos", x), num(-1))
    if name == "csc":
        return pow_(fn("sin", x), num(-1))
    if name == "cot":
        return div(fn("cos", x), fn("sin", x))
    if name == "sech":
        return pow_(fn("cosh", x), num(-1))
    if name == "csch":
        return pow_(fn("sinh", x), num(-1))
    if name == "coth":
        return div(fn("cosh", x), fn("sinh", x))
    name = {"arcsin": "asin", "arccos": "acos", "arctan": "atan"}.get(name, name)
    return fn(str(name), x)


def parse(text) -> Any:
    if not isinstance(text, str):
        raise ArgumentError("this needs an expression in quotes, such as 'x^2+1'")
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        text = text[1:-1]
    if len(text) > 2000:
        raise ArgumentError("the expression is too long")
    return _Parser(text).parse()


# ====================================================================== printer
def _deg(t) -> float:
    k = t[0]
    if k == "n":
        return 0
    if k == "s":
        return 0 if t[1] in CONSTANTS else 1
    if k == "f":
        return 0.5
    if k == "^":
        if t[2][0] == "n":
            return float(t[2][1]) * _deg(t[1]) if _deg(t[1]) else 0
        return 1
    if k == "*":
        return sum(_deg(f) for f in t[1])
    return max(_deg(f) for f in t[1])


def _neg_term(t) -> bool:
    return t[1] < 0 if t[0] == "n" else _split_coeff(t)[0] < 0


def _wrap(e, need: int) -> str:
    text, prec = _pr(e)
    return text if prec >= need else "(" + text + ")"


def _num_text(v: Fraction) -> str:
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def _fkey(f):
    return ({"n": 0, "s": 0, "^": 1, "f": 2}.get(f[0], 3), _pr(f)[0])


def _mul_parts(e, absolute: bool):
    """Text of a product, as (is_negative, text without sign)."""
    facs = list(e[1]) if e[0] == "*" else [e]
    c = Fraction(1)
    nums, dens = [], []
    for f in facs:
        if f[0] == "n":
            c = f[1]
        elif f[0] == "^" and f[2][0] == "n" and f[2][1] < 0:
            dens.append(pow_(f[1], num(-f[2][1])))
        else:
            nums.append(f)
    negative = c < 0
    p, q = abs(c.numerator), c.denominator
    nums.sort(key=_fkey)
    dens.sort(key=_fkey)
    npart = [_wrap(f, 3) for f in nums]
    if p != 1 or not npart:
        npart.insert(0, str(p))
    text = "*".join(npart)
    dpart = [_wrap(f, 3) for f in dens]
    if q != 1:
        dpart.insert(0, str(q))
    if dpart:
        d = "*".join(dpart)
        if len(dpart) > 1:
            d = "(" + d + ")"
        text += "/" + d
    return negative, text


def _pr(e):
    """(text, precedence): 1 sum, 2 product or quotient, 4 power, 5 atom."""
    k = e[0]
    if k == "n":
        v = e[1]
        if v < 0:
            return "-" + _num_text(-v), 1
        return _num_text(v), (5 if v.denominator == 1 else 2)
    if k == "s":
        return e[1], 5
    if k == "f":
        return f"{e[1]}({_pr(e[2])[0]})", 5
    if k == "^":
        b, ex = e[1], e[2]
        if ex == num(Fraction(1, 2)):
            return f"sqrt({_pr(b)[0]})", 5
        if ex[0] == "n" and ex[1] < 0:
            d = pow_(b, num(-ex[1]))
            return "1/" + _wrap(d, 4) if d[0] != "+" and d[0] != "*" else "1/(" + _pr(d)[0] + ")", 2
        return _wrap(b, 5) + "^" + _wrap(ex, 5), 4
    if k == "*":
        negative, text = _mul_parts(e, False)
        return ("-" if negative else "") + text, 1 if negative else 2
    terms = sorted(e[1], key=lambda t: (-_deg(t), t[0] != "n", _neg_term(t), _pr(_split_coeff(t)[1])[0].replace("^", "!")))
    out = ""
    for i, t in enumerate(terms):
        if t[0] == "*":
            negative, body = _mul_parts(t, True)
        elif t[0] == "n":
            negative, body = t[1] < 0, _num_text(abs(t[1]))
        else:
            negative, body = False, _pr(t)[0]
        if i == 0:
            out = ("-" if negative else "") + body
        else:
            out += (" - " if negative else " + ") + body
    return out, 1


def to_str(e) -> str:
    return _pr(e)[0]


# ====================================================================== numeric evaluation
def ev(e, env: Optional[dict] = None):
    """Floating-point value of an expression (complex when needed); env maps variable names to numbers."""
    k = e[0]
    if k == "n":
        return float(e[1])
    if k == "s":
        n = e[1]
        if n == "e":
            return math.e
        if n == "pi":
            return math.pi
        if n == "i":
            return 1j
        if env is not None and n in env:
            return env[n]
        raise MathError(f"the value of {n} is not known")
    if k == "+":
        total: Any = 0.0
        for t in e[1]:
            total = total + ev(t, env)
        return total
    if k == "*":
        r: Any = 1.0
        for t in e[1]:
            r = r * ev(t, env)
        return r
    if k == "^":
        b, x = ev(e[1], env), ev(e[2], env)
        try:
            if isinstance(b, complex) or isinstance(x, complex) or (b < 0 and x != int(x)):
                return complex(b) ** complex(x)
            return b ** x
        except ZeroDivisionError:
            raise MathError("division by zero")
        except OverflowError:
            raise MathError("the value is too large")
    name, a = e[1], ev(e[2], env)
    f_real = {"sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos, "atan": math.atan, "sinh": math.sinh,
              "cosh": math.cosh, "tanh": math.tanh, "ln": math.log, "abs": abs}
    f_cx = {"sin": cmath.sin, "cos": cmath.cos, "tan": cmath.tan, "asin": cmath.asin, "acos": cmath.acos, "atan": cmath.atan, "sinh": cmath.sinh,
            "cosh": cmath.cosh, "tanh": cmath.tanh, "ln": cmath.log, "abs": abs}
    if isinstance(a, complex):
        return f_cx[name](a)
    try:
        return f_real[name](a)
    except ValueError:
        return f_cx[name](a)
    except OverflowError:
        raise MathError("the value is too large")


# ====================================================================== differentiation
def diff(e, v: str, log: Optional[list] = None) -> Any:
    k = e[0]
    if k == "n":
        return ZERO
    if k == "s":
        return ONE if e[1] == v else ZERO
    if v not in free(e):
        return ZERO
    x = sym(v)

    def note(text):
        if log is not None and len(log) < 40:
            log.append(text)

    if k == "+":
        note(f"Sum rule: differentiate each term of {to_str(e)}.")
        return add(*[diff(t, v, log) for t in e[1]])
    if k == "*":
        fs = e[1]
        vary = [f for f in fs if v in free(f)]
        const = [f for f in fs if v not in free(f)]
        if const:
            note(f"Constant factor {to_str(mul(*const))} stays in front.")
        rest = _raw_mul(vary)
        if len(vary) == 1:
            return mul(*const, diff(vary[0], v, log))
        note(f"Product rule: (u*w)' = u'*w + u*w' for {', '.join(to_str(f) for f in vary)}.")
        total = []
        for i in range(len(vary)):
            total.append(mul(*[diff(f, v, log) if j == i else f for j, f in enumerate(vary)]))
        del rest
        return mul(*const, add(*total))
    if k == "^":
        b, ex = e[1], e[2]
        if v not in free(ex):
            if b == x:
                note(f"Power rule: d/d{v} {v}^n = n*{v}^(n-1) with n = {to_str(ex)}.")
                return mul(ex, pow_(x, sub(ex, ONE)))
            if ex == num(-1):
                note(f"Reciprocal rule: (1/u)' = -u'/u^2 with u = {to_str(b)}.")
            else:
                note(f"Power rule with the chain rule: (u^n)' = n*u^(n-1)*u' with u = {to_str(b)}, n = {to_str(ex)}.")
            return mul(ex, pow_(b, sub(ex, ONE)), diff(b, v, log))
        if v not in free(b):
            note(f"Exponential rule: (a^u)' = a^u*ln(a)*u' with a = {to_str(b)}, u = {to_str(ex)}.")
            return mul(e, ONE if b == E_ else fn("ln", b), diff(ex, v, log))
        note("General power rule: (u^w)' = u^w*(w'*ln(u) + w*u'/u).")
        return mul(e, add(mul(diff(ex, v, log), fn("ln", b)), div(mul(ex, diff(b, v, log)), b)))
    name, u = e[1], e[2]
    inner = diff(u, v, log) if u != x else ONE
    if u != x:
        note(f"Chain rule: d/d{v} {name}(u) = {name}'(u)*u' with u = {to_str(u)}.")
    one_minus = sub(ONE, pow_(u, num(2)))
    table = {
        "sin": lambda: fn("cos", u),
        "cos": lambda: neg(fn("sin", u)),
        "tan": lambda: pow_(fn("cos", u), num(-2)),
        "asin": lambda: pow_(one_minus, num(Fraction(-1, 2))),
        "acos": lambda: neg(pow_(one_minus, num(Fraction(-1, 2)))),
        "atan": lambda: pow_(add(ONE, pow_(u, num(2))), num(-1)),
        "sinh": lambda: fn("cosh", u),
        "cosh": lambda: fn("sinh", u),
        "tanh": lambda: pow_(fn("cosh", u), num(-2)),
        "ln": lambda: pow_(u, num(-1)),
        "abs": lambda: mul(u, pow_(fn("abs", u), num(-1))),
    }
    return mul(table[name](), inner)


# ====================================================================== expansion and polynomials
def _mulx(a, b) -> Any:
    ta = a[1] if a[0] == "+" else (a,)
    tb = b[1] if b[0] == "+" else (b,)
    if len(ta) * len(tb) > MAX_TERMS:
        raise MathError("the expression is too large to expand")
    return add(*[mul(x, y) for x in ta for y in tb])


def expand(e) -> Any:
    k = e[0]
    if k in ("n", "s"):
        return e
    if k == "+":
        return add(*[expand(t) for t in e[1]])
    if k == "f":
        return fn(e[1], expand(e[2]))
    if k == "*":
        res = ONE
        for f in e[1]:
            res = _mulx(res, expand(f))
        return res
    b, ex = expand(e[1]), expand(e[2])
    if ex[0] == "n" and ex[1].denominator == 1 and ex[1] > 1 and b[0] in ("+", "*"):
        n = int(ex[1])
        if n > 80:
            raise MathError("the power is too large to expand")
        res = ONE
        base = b
        while n:
            if n & 1:
                res = _mulx(res, base)
            n >>= 1
            if n:
                base = _mulx(base, base)
        return res
    return pow_(b, ex)


def poly_coeffs(e, v: str) -> Optional[dict]:
    """{power: coefficient expression} when e is a polynomial in v, else None."""
    e = expand(e)
    out: dict = {}
    for t in (e[1] if e[0] == "+" else (e,)):
        if v not in free(t):
            k, c = 0, t
        else:
            k, rest = 0, []
            for f in (t[1] if t[0] == "*" else (t,)):
                if v not in free(f):
                    rest.append(f)
                elif f == sym(v):
                    k += 1
                elif f[0] == "^" and f[1] == sym(v) and is_int(f[2]) and f[2][1] > 0:
                    k += int(f[2][1])
                else:
                    return None
            c = mul(*rest)
        out[k] = add(out.get(k, ZERO), c)
    return {k: c for k, c in out.items() if c != ZERO}


def num_poly(e, v: str) -> Optional[list]:
    """Coefficients (lowest power first) as Fractions when e is a polynomial in v with exact numeric coefficients."""
    pc = poly_coeffs(e, v)
    if pc is None:
        return None
    if not pc:
        return []
    out = [Fraction(0)] * (max(pc) + 1)
    for k, c in pc.items():
        if c[0] != "n":
            return None
        out[k] = c[1]
    return out


def from_poly(p: list, v: str) -> Any:
    x = sym(v)
    return add(*[mul(num(c), pow_(x, num(k))) for k, c in enumerate(p) if c != 0])


def _trim(p):
    p = list(p)
    while p and p[-1] == 0:
        p.pop()
    return p


def p_mul(a, b):
    if not a or not b:
        return []
    out = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def p_divmod(a, b):
    a, b = _trim(a), _trim(b)
    if not b:
        raise MathError("division by the zero polynomial")
    q = [Fraction(0)] * max(0, len(a) - len(b) + 1)
    a = list(a)
    while len(a) >= len(b) and a:
        c = a[-1] / b[-1]
        d = len(a) - len(b)
        q[d] = c
        for i, y in enumerate(b):
            a[i + d] -= c * y
        a = _trim(a[:-1] if a[-1] == 0 else a)
    return _trim(q), _trim(a)


def p_gcd(a, b):
    a, b = _trim(a), _trim(b)
    while b:
        a, b = b, p_divmod(a, b)[1]
    return [c / a[-1] for c in a] if a else []


def p_eval(p, x: Fraction) -> Fraction:
    r = Fraction(0)
    for c in reversed(p):
        r = r * x + c
    return r


def _divisors(n: int) -> list:
    f = _factorize(n)
    if f is None:
        return []
    ds = [1]
    for p, k in f.items():
        ds = [d * p ** i for d in ds for i in range(k + 1)]
    return sorted(ds)


def rational_roots(p: list) -> tuple:
    """[(root, multiplicity)] of the rational roots of a polynomial with Fraction coefficients, plus the quotient left over."""
    p = _trim(p)
    roots = []
    while len(p) > 1 and p[0] == 0:
        p = p[1:]
        roots.append(Fraction(0))
    while len(p) > 1:
        den = 1
        for c in p:
            den = den * c.denominator // gcd(den, c.denominator)
        ints = [int(c * den) for c in p]
        found = None
        for a in _divisors(abs(ints[0])):
            for b in _divisors(abs(ints[-1])):
                for s in (1, -1):
                    r = Fraction(s * a, b)
                    if p_eval(p, r) == 0:
                        found = r
                        break
                if found is not None:
                    break
            if found is not None:
                break
        if found is None:
            break
        roots.append(found)
        p, _ = p_divmod(p, [-found, Fraction(1)])
    return _group(roots), p


def _group(roots):
    out: dict = {}
    for r in roots:
        out[r] = out.get(r, 0) + 1
    return sorted(out.items())


def _primitive(p: list):
    """(content, integer polynomial) with positive leading coefficient."""
    den = 1
    for c in p:
        den = den * c.denominator // gcd(den, c.denominator)
    ints = [int(c * den) for c in p]
    g = 0
    for c in ints:
        g = gcd(g, c)
    g = g or 1
    if ints[-1] < 0:
        g = -g
    return Fraction(g, den), [Fraction(c // g) for c in ints]


def factor_poly(p: list, v: str) -> Any:
    p = _trim(p)
    if not p:
        return ZERO
    if len(p) == 1:
        return num(p[0])
    roots, rest = rational_roots(p)
    content, rest = _primitive(rest) if len(rest) > 1 else (rest[0], [Fraction(1)])
    for r, m in roots:
        content /= Fraction(r.denominator) ** m          # (x - p/q) is written as (q*x - p)/q
    facs = []
    x = sym(v)
    for r, m in roots:
        if r == 0:
            base = x
        else:
            q, pp = r.denominator, r.numerator
            base = add(mul(num(q), x), num(-pp))
        facs.append(pow_(base, num(m)))
    if len(rest) > 1:
        facs.append(from_poly(rest, v))
    return mul(num(content), *facs)


# ====================================================================== rational expressions and simplification
def num_den(e):
    k = e[0]
    if k == "+":
        n, d = ZERO, ONE
        for t in e[1]:
            tn, td = num_den(t)
            n, d = add(mul(n, td), mul(tn, d)), mul(d, td)
        return n, d
    if k == "*":
        n, d = ONE, ONE
        for t in e[1]:
            tn, td = num_den(t)
            n, d = mul(n, tn), mul(d, td)
        return n, d
    if k == "^" and is_int(e[2]):
        n, d = num_den(e[1])
        m = int(e[2][1])
        return (pow_(n, num(m)), pow_(d, num(m))) if m > 0 else (pow_(d, num(-m)), pow_(n, num(-m)))
    return e, ONE


def _rational_form(e):
    """(N, D) as exact polynomials in the single variable of e, or None."""
    vs = free(e)
    if len(vs) != 1:
        return None
    v = next(iter(vs))
    n, d = num_den(e)
    pn, pd = num_poly(n, v), num_poly(d, v)
    if pn is None or pd is None or not pd:
        return None
    return v, pn, pd


def cancel(e) -> Any:
    rf = _rational_form(e)
    if rf is None:
        return e
    v, pn, pd = rf
    g = p_gcd(pn, pd)
    if len(g) > 1:
        pn, pd = p_divmod(pn, g)[0], p_divmod(pd, g)[0]
    if not pn:
        return ZERO
    content, pd = _primitive(pd)
    pn = [c / content for c in pn]
    if len(pd) == 1:
        return from_poly(pn, v)
    return mul(from_poly(pn, v), pow_(factor_poly(pd, v), num(-1)))


def factor(e) -> Any:
    rf = _rational_form(e)
    if rf is not None:
        v, pn, pd = rf
        g = p_gcd(pn, pd)
        if len(g) > 1:
            pn, pd = p_divmod(pn, g)[0], p_divmod(pd, g)[0]
        if not pn:
            return ZERO
        top = factor_poly(pn, v)
        return top if pd == [Fraction(1)] else mul(top, pow_(factor_poly(pd, v), num(-1)))
    ex = expand(e)
    if ex[0] == "+":                                  # several variables: pull out the common numeric and monomial factor
        terms = ex[1]
        coefs = [_split_coeff(t)[0] for t in terms]
        g = 0
        den = 1
        for c in coefs:
            den = den * c.denominator // gcd(den, c.denominator)
        for c in coefs:
            g = gcd(g, int(c * den))
        common = Fraction(g, den) if g else Fraction(1)
        bases = None
        for t in terms:
            _, rest = _split_coeff(t)
            d = {}
            for f in (rest[1] if rest[0] == "*" else (rest,)):
                if f[0] == "^" and is_int(f[2]) and f[2][1] > 0:
                    d[f[1]] = int(f[2][1])
                elif f != ONE:
                    d[f] = 1
            bases = d if bases is None else {b: min(k, d[b]) for b, k in bases.items() if b in d}
        mono = mul(*[pow_(b, num(k)) for b, k in (bases or {}).items()])
        if common != 1 or mono != ONE:
            return mul(num(common), mono, add(*[div(t, mul(num(common), mono)) for t in terms]))
    return ex


def _pyth(e) -> Any:
    """sin(u)^2 + cos(u)^2 = 1 inside sums."""
    if e[0] != "+":
        return e
    groups: dict = {}
    others = []
    for t in e[1]:
        c, rest = _split_coeff(t)
        hit = None
        facs = list(rest[1]) if rest[0] == "*" else [rest]
        for f in facs:
            if f[0] == "^" and f[2] == num(2) and f[1][0] == "f" and f[1][1] in ("sin", "cos"):
                hit = f
                break
        if hit is None:
            others.append(t)
            continue
        others_f = [f for f in facs if f is not hit]
        key = (_raw_mul(others_f), hit[1][2])
        groups.setdefault(key, {})[hit[1][1]] = groups.setdefault(key, {}).get(hit[1][1], 0) + c
    if not groups:
        return e
    out = list(others)
    const = sum((t[1] for t in others if t[0] == "n"), Fraction(0))
    for (rest, u), d in groups.items():
        s, c = d.get("sin", Fraction(0)), d.get("cos", Fraction(0))
        sin2, cos2 = pow_(fn("sin", u), num(2)), pow_(fn("cos", u), num(2))
        if s and s == c:
            out.append(mul(num(s), rest))
        elif rest == ONE and const and s and s == -const and not c:
            out = [t for t in out if t[0] != "n"] + [mul(num(const), cos2)]
            const = 0
        elif rest == ONE and const and c and c == -const and not s:
            out = [t for t in out if t[0] != "n"] + [mul(num(const), sin2)]
            const = 0
        else:
            if s:
                out.append(mul(num(s), rest, sin2))
            if c:
                out.append(mul(num(c), rest, cos2))
    return add(*out)


def _trig(e) -> Any:
    if e[0] in ("n", "s"):
        return e
    e = rebuild(e, _trig)
    if e[0] == "+":
        e = _pyth(e)
    if e[0] == "*":
        parts = {}
        for f in e[1]:
            if f[0] == "f" and f[1] in ("sin", "cos"):
                parts.setdefault(f[2], {})[f[1]] = 1
            elif f[0] == "^" and f[1][0] == "f" and f[1][1] in ("sin", "cos") and f[2][0] == "n":
                parts.setdefault(f[1][2], {})[f[1][1]] = f[2][1]
        out = e
        for u, d in parts.items():
            if "sin" in d and "cos" in d and d["sin"] > 0 > d["cos"] and d["sin"] == -d["cos"]:
                m = d["sin"]
                gone = [f for f in e[1] if not ((f[0] == "f" and f[2] == u and f[1] in ("sin", "cos")) or (f[0] == "^" and f[1][0] == "f" and f[1][2] == u))]
                out = mul(*gone, pow_(fn("tan", u), num(m)))
                break
        e = out
    return e


def simplify(e) -> Any:
    cands = [e]
    for f in (cancel, _trig):
        try:
            cands.append(f(e))
        except MathError:
            pass
    if _rational_form(e) is not None:
        try:
            cands.append(factor(e))
        except MathError:
            pass
    try:
        x = expand(e)
        cands.append(x)
        cands.append(_trig(x))
        cands.append(cancel(x))
    except MathError:
        pass
    return min(cands, key=lambda c: (len(to_str(c)), skey(c)))
