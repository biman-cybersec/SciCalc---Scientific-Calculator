"""High-precision calculation with Python's Decimal type

Module 7 of 50.  The normal engine works with floats (about 15-16 digits).  This module evaluates an expression
with up to 1000 significant digits.  It has its own small parser, so it understands the usual maths text:

    numbers (exact as typed), + - * / ^ ! %, brackets, implicit multiplication (2pi, 3(4+5)), the variables A-F X Y M,
    Ans, the constants pi e phi tau, and these functions:
    sqrt cbrt sq abs sign floor ceil round exp ln log log10 log2 logb pow sin cos tan asin acos atan sinh cosh tanh
    fact factorial ncr npr max min inv

Anything else (lists, matrices, user functions, other functions, assignment) raises `Unsupported`, and the caller
falls back to the normal float engine.  Angles follow the calculator's angle mode; in degrees and grads the
exact angles 0, 90, 180, 270 give exact sin and cos, so tan(90) is an error as on the normal engine.
"""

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

import math
import re
from typing import Any
from decimal import Context, Decimal, DivisionByZero, InvalidOperation, MAX_EMAX, MIN_EMIN, Overflow, ROUND_HALF_EVEN, ROUND_HALF_UP, localcontext

from .arithmetic import ar_normalize
from .errors import CalcError, CalcSyntaxError, MathError

MIN_DIGITS = 16
MAX_DIGITS = 1000
_MAX_INT_POWER = 10 ** 6


class Unsupported(Exception):
    """The expression needs something the high-precision engine does not do (the normal engine is used instead)."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


# ---------------------------------------------------------------- constants (cached)
_PI: list = [Decimal(0), 0]          # the best pi so far and how many digits it has


def _pi(prec):
    """pi with at least `prec` correct digits (Machin's formula in integers); arithmetic then rounds it to the context."""
    if _PI[1] >= prec + 10:
        return _PI[0]
    guard = max(prec + 30, 80)
    one = 10 ** guard

    def atan_inv(n):
        x = one // n
        total, n2, k, sign = x, n * n, 1, -1
        while x:
            x //= n2
            k += 2
            total += sign * (x // k)
            sign = -sign
        return total
    scaled = 4 * (4 * atan_inv(5) - atan_inv(239))
    _PI[0] = Decimal(f"{scaled}E-{guard}")             # built from text, so nothing is rounded
    _PI[1] = guard - 5
    return _PI[0]


def pi_digits(digits):
    """pi correctly rounded to `digits` significant digits."""
    with localcontext() as c:
        c.prec = digits + 20
        c.Emax, c.Emin = MAX_EMAX, MIN_EMIN
        return _round(_pi(digits + 15), digits)


def _round(d, digits):
    return Context(prec=digits, rounding=ROUND_HALF_EVEN, Emax=MAX_EMAX, Emin=MIN_EMIN).create_decimal(d)


def format_hp(d, digits):
    """The text shown for a high-precision answer: `digits` significant digits, no trailing zeros, ×10^n for huge/tiny."""
    r = _round(d, digits)
    if r == 0:
        return "0"
    r = r.normalize(Context(prec=digits, Emax=MAX_EMAX, Emin=MIN_EMIN))
    sign, digs, _exp = r.as_tuple()
    adj = r.adjusted()
    if -6 <= adj < min(digits, 60):                       # shown in full when it fits in the digits asked for
        return format(r, "f")
    c = "".join(map(str, digs))
    mantissa = c[0] + ("." + c[1:] if len(c) > 1 else "")
    return f"{'-' if sign else ''}{mantissa}×10^{adj}"


# ---------------------------------------------------------------- tokens
_TOKEN = re.compile(r"\s*(?:(?P<num>(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)|(?P<name>[A-Za-z_][A-Za-z_0-9]*)|(?P<op>[-+*/^!%(),]))")
_REPLACE = {"×": "*", "÷": "/", "−": "-", "·": "*", "²": "^2", "³": "^3", "π": "pi", "√": "sqrt", "τ": "tau", "φ": "phi"}
_CONSTANTS = ("pi", "e", "phi", "tau")


def _tokens(text):
    for a, b in _REPLACE.items():
        text = text.replace(a, b)
    pos, out = 0, []
    text = text.rstrip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            ch = text[pos:].lstrip()[:1]
            if ch in "{}[]'\"=<>;:&|~\\#@$" or ch == "":
                raise Unsupported(f"the character {ch!r} is not available in high precision")
            raise CalcSyntaxError(f"unexpected character {ch!r}", pos)
        if m.lastgroup is None:
            raise CalcSyntaxError("cannot read this", pos)
        out.append((m.lastgroup, m.group(m.lastgroup), m.start(m.lastgroup)))
        pos = m.end()
    return out


class _Parser:
    def __init__(self, text, calc, digits):
        self.tokens = _tokens(text)
        self.i = 0
        self.calc = calc
        self.digits = digits
        self.prec = digits + 12
        self.angle = calc.angle

    # ---- token helpers
    def peek(self) -> Any:
        return self.tokens[self.i] if self.i < len(self.tokens) else (None, None, len(self.tokens))

    def next(self) -> Any:
        t = self.peek()
        self.i += 1
        return t

    def eat(self, op):
        t = self.peek()
        if t[0] == "op" and t[1] == op:
            self.i += 1
            return True
        return False

    def expect(self, op):
        if not self.eat(op):
            raise CalcSyntaxError(f"expected '{op}'", self.peek()[2])

    # ---- grammar
    def parse(self):
        if not self.tokens:
            raise CalcSyntaxError("nothing to calculate", 0)
        v = self.expr()
        if self.i < len(self.tokens):
            raise CalcSyntaxError("unexpected input", self.peek()[2])
        return v

    def expr(self):
        v = self.term()
        while True:
            if self.eat("+"):
                v = v + self.term()
            elif self.eat("-"):
                v = v - self.term()
            else:
                return v

    def starts_atom(self):
        k, v, _ = self.peek()
        return k in ("num", "name") or (k == "op" and v == "(")

    def term(self):
        v = self.unary()
        while True:
            if self.eat("*"):
                v = v * self.unary()
            elif self.eat("/"):
                d = self.unary()
                if d == 0:
                    raise MathError("division by zero")
                v = v / d
            elif self.starts_atom():                       # implicit multiplication: 2pi, 3(4+5), 2sin(30)
                k, name, _ = self.peek()
                if k == "name" and name.lower() in ("mod", "ncr", "npr"):
                    raise Unsupported(f"'{name}' as an operator is not available in high precision")
                v = v * self.unary()
            else:
                return v

    def unary(self):
        if self.eat("-"):
            return -self.unary()
        if self.eat("+"):
            return self.unary()
        return self.power()

    def power(self):
        base = self.postfix()
        if self.eat("^"):
            exp = self.unary()                              # right-associative, and 2^-3 works
            return self.pow(base, exp)
        return base

    def postfix(self):
        v = self.atom()
        while True:
            if self.eat("!"):
                v = self.fact(v)
            elif self.eat("%"):
                v = v / 100
            else:
                return v

    def atom(self):
        k, v, pos = self.next()
        if k == "num":
            return Decimal(v)
        if k == "op" and v == "(":
            r = self.expr()
            self.expect(")")
            return r
        if k == "name":
            return self.name(v, pos)
        raise CalcSyntaxError("a number or function was expected here", pos)

    def name(self, word, pos):
        low = word.lower()
        if self.peek()[:2] == ("op", "("):
            self.next()
            args = []
            if not self.eat(")"):
                args.append(self.expr())
                while self.eat(","):
                    args.append(self.expr())
                self.expect(")")
            return self.call(low, args, pos)
        if word == "e" or low in ("pi", "phi", "tau"):
            return self.constant(low)
        if low == "ans":
            return self.last(0)
        if low == "preans":
            return self.last(1)
        if len(word) == 1 and word.upper() in self.calc.variables:
            return self.variable(word.upper())
        raise Unsupported(f"'{word}' is not available in high precision")

    # ---- values
    def constant(self, low):
        if low == "pi":
            return _pi(self.prec + 5) * 1
        if low == "tau":
            return _pi(self.prec + 5) * 2
        if low == "e":
            return Decimal(1).exp()
        return (1 + Decimal(5).sqrt()) / 2

    def variable(self, name):
        v = self.calc.variables[name]
        return self.exact_of(v)

    def last(self, which):
        v = self.calc.ans if which == 0 else self.calc.preans
        if which == 0:
            hp = getattr(self.calc, "ans_hp", None)
            if hp is not None and isinstance(v, (int, float)):
                try:
                    same = ar_normalize(float(hp)) == v
                except (OverflowError, ValueError, CalcError):
                    same = False
                if same:
                    return hp                                 # the full-precision copy of the last answer
        return self.exact_of(v)

    @staticmethod
    def exact_of(v):
        if isinstance(v, bool):
            return Decimal(int(v))
        if isinstance(v, int):
            return Decimal(v)
        if isinstance(v, float):
            return Decimal(repr(v))
        if hasattr(v, "numerator") and hasattr(v, "denominator"):
            return Decimal(v.numerator) / Decimal(v.denominator)
        raise Unsupported("only real numbers are available in high precision")

    # ---- arithmetic helpers
    def pow(self, a, b):
        if a == 0 and b == 0:
            raise MathError("0^0 is undefined")
        if a == 0 and b < 0:
            raise MathError("division by zero")
        if b == b.to_integral_value():
            if abs(b) > _MAX_INT_POWER:
                raise MathError("the exponent is too large")
            return a ** int(b)
        if a < 0:
            raise MathError("a negative number to a non-integer power")
        return a ** b

    def fact(self, v):
        if v != v.to_integral_value() or v < 0:
            raise MathError("factorial needs a whole number of 0 or more")
        if v > 3000:
            raise MathError("the number is too large for a factorial")
        return Decimal(math.factorial(int(v)))

    def integer(self, v, what):
        if v != v.to_integral_value():
            raise MathError(f"{what} needs whole numbers")
        return int(v)

    # ---- trigonometry (working precision is raised for big arguments)
    def sincos_rad(self, x):
        extra = max(0, x.adjusted() + 1)
        with localcontext() as c:
            c.prec = self.prec + extra + 5
            pi = _pi(c.prec + 5)
            n = (x / (2 * pi)).to_integral_value()
            r = x - 2 * n * pi
            r2 = r * r
            limit = Decimal(10) ** -(c.prec + 2)
            s, term, k = r, r, 1
            while abs(term) > limit:
                term = -term * r2 / ((2 * k) * (2 * k + 1))
                s += term
                k += 1
            co, term, k = Decimal(1), Decimal(1), 1
            while abs(term) > limit:
                term = -term * r2 / ((2 * k - 1) * (2 * k))
                co += term
                k += 1
            return s, co

    def sincos(self, x):
        """sin and cos of x in the calculator's angle mode (exact at the quarter turns in degrees and grads)."""
        if self.angle == "rad":
            return self.sincos_rad(x)
        full = Decimal(360 if self.angle == "deg" else 400)
        q = full / 4
        y = x % full
        if y < 0:
            y += full
        if y % q == 0:
            return {0: (Decimal(0), Decimal(1)), 1: (Decimal(1), Decimal(0)), 2: (Decimal(0), Decimal(-1)), 3: (Decimal(-1), Decimal(0))}[int(y / q)]
        return self.sincos_rad(y * _pi(self.prec + 5) / (full / 2))

    def to_angle(self, r):
        if self.angle == "rad":
            return r
        return r * (180 if self.angle == "deg" else 200) / _pi(self.prec + 5)

    def atan_rad(self, x):
        if x == 0:
            return Decimal(0)
        neg, x = x < 0, abs(x)
        inv = x > 1
        if inv:
            x = 1 / x
        k = 0
        while x > Decimal("0.1"):                              # atan(x) = 2 atan(x / (1 + sqrt(1 + x^2)))
            x = x / (1 + (1 + x * x).sqrt())
            k += 1
        x2, term, s, n = x * x, x, x, 1
        limit = Decimal(10) ** -(self.prec + 5)
        while abs(term) > limit:
            term = -term * x2
            n += 2
            s += term / n
        s *= 2 ** k
        if inv:
            s = _pi(self.prec + 5) / 2 - s
        return -s if neg else s

    def asin_rad(self, x):
        if abs(x) > 1:
            raise MathError("asin and acos need a value from -1 to 1")
        if abs(x) == 1:
            return _pi(self.prec + 5) / 2 * (1 if x > 0 else -1)
        return self.atan_rad(x / (1 - x * x).sqrt())

    def hyper(self, x: Any):
        extra = max(0, -x.adjusted()) if x != 0 else 0
        with localcontext() as c:
            c.prec = self.prec + extra + 5
            xd: Any = x
            a, b = xd.exp(), (-xd).exp()
            return (a - b) / 2, (a + b) / 2

    # ---- functions
    def call(self, name, args, pos):
        n = len(args)

        def need(lo, hi=None):
            if not lo <= n <= (lo if hi is None else hi):
                raise CalcSyntaxError(f"{name} takes {lo if hi is None else f'{lo} to {hi}'} argument(s)", pos)
        a: Any = args[0] if args else None
        if name == "sqrt":
            need(1)
            if a < 0:
                raise MathError("the square root of a negative number")
            return a.sqrt()
        if name == "cbrt":
            need(1)
            return -((-a) ** (Decimal(1) / 3)) if a < 0 else (a ** (Decimal(1) / 3) if a else Decimal(0))
        if name == "sq":
            need(1)
            return a * a
        if name == "inv":
            need(1)
            if a == 0:
                raise MathError("division by zero")
            return 1 / a
        if name == "abs":
            need(1)
            return abs(a)
        if name == "sign":
            need(1)
            return Decimal((a > 0) - (a < 0))
        if name == "floor":
            need(1)
            return a.to_integral_value(rounding="ROUND_FLOOR")
        if name == "ceil":
            need(1)
            return a.to_integral_value(rounding="ROUND_CEILING")
        if name == "round":
            need(1, 2)
            places = self.integer(args[1], "round") if n == 2 else 0
            return a.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
        if name == "exp":
            need(1)
            return a.exp()
        if name in ("ln", "log", "log10", "log2", "logb"):
            need(2 if name == "logb" else 1)
            if a <= 0 or (name == "logb" and args[1] <= 0):
                raise MathError("the logarithm needs a positive number")
            if name == "ln":
                return a.ln()
            if name in ("log", "log10"):
                return a.log10()
            if name == "log2":
                return a.ln() / Decimal(2).ln()
            if args[1] == 1:
                raise MathError("the base cannot be 1")
            return a.ln() / args[1].ln()
        if name == "pow":
            need(2)
            return self.pow(a, args[1])
        if name in ("sin", "cos", "tan"):
            need(1)
            s, c = self.sincos(a)
            if name == "sin":
                return s
            if name == "cos":
                return c
            if c == 0:
                raise MathError("tan is undefined here")
            return s / c
        if name == "atan":
            need(1)
            return self.to_angle(self.atan_rad(a))
        if name == "asin":
            need(1)
            return self.to_angle(self.asin_rad(a))
        if name == "acos":
            need(1)
            return self.to_angle(_pi(self.prec + 5) / 2 - self.asin_rad(a))
        if name in ("sinh", "cosh", "tanh"):
            need(1)
            s, c = self.hyper(a)
            return s if name == "sinh" else c if name == "cosh" else s / c
        if name in ("fact", "factorial"):
            need(1)
            return self.fact(a)
        if name in ("ncr", "npr"):
            need(2)
            top, low = self.integer(a, name), self.integer(args[1], name)
            if top < 0 or low < 0 or low > top or top > 100000:
                raise MathError(f"{name} needs 0 <= r <= n")
            return Decimal(math.comb(top, low) if name == "ncr" else math.perm(top, low))
        if name in ("max", "min"):
            if n < 1:
                raise CalcSyntaxError(f"{name} needs at least one value", pos)
            return max(args) if name == "max" else min(args)
        raise Unsupported(f"'{name}' is not available in high precision")


def evaluate(text, calc, digits):
    """Value of `text` as a Decimal with about `digits` significant digits.

    Raises Unsupported (use the normal engine), or CalcError (Syntax ERROR / Math ERROR) like the normal engine.
    """
    digits = int(digits)
    if not MIN_DIGITS <= digits <= MAX_DIGITS:
        raise ValueError(f"precision must be {MIN_DIGITS} to {MAX_DIGITS} digits")
    text = text.strip()
    if text.endswith("="):
        text = text[:-1].rstrip()
    with localcontext() as ctx:
        ctx.prec = digits + 12
        ctx.Emax, ctx.Emin = MAX_EMAX, MIN_EMIN
        ctx.traps[InvalidOperation] = True
        ctx.traps[DivisionByZero] = True
        ctx.traps[Overflow] = True
        try:
            return _Parser(text, calc, digits).parse()
        except (InvalidOperation, DivisionByZero, Overflow, ZeroDivisionError, ValueError, OverflowError):
            raise MathError("result out of range")
        except RecursionError:
            raise CalcSyntaxError("expression is too complex")
