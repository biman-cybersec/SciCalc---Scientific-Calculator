<div align="center">

# SciCalc

**A scientific calculator with 1,200+ functions and 260+ constants, written in Python, that runs in any browser and works fully offline.**

[![Live demo](https://img.shields.io/badge/live%20demo-open%20the%20app-ffb81c?style=for-the-badge&logo=netlify&logoColor=white&labelColor=0a1f3d)](https://scicalc-scientific-calculator.netlify.app/)

![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![PWA](https://img.shields.io/badge/PWA-installable-5A0FC8?logo=pwa&logoColor=white)
![Offline](https://img.shields.io/badge/works-offline-2ea44f)
![Pyodide](https://img.shields.io/badge/runs%20on-Pyodide%20%2F%20WebAssembly-654FF0?logo=webassembly&logoColor=white)
![Tests](https://img.shields.io/badge/self--test-25%2C754%20checks-2ea44f)
![License](https://img.shields.io/badge/license-SciCalc%20License-lightgrey)

<img src="docs/screenshots/desktop-dark.png" alt="SciCalc on a laptop, dark theme" width="860">

</div>

---

## Contents

- [What is SciCalc?](#what-is-scicalc)
- [Try it](#try-it)
- [Features](#features)
- [Examples](#examples)
- [Screenshots](#screenshots)
- [How it works](#how-it-works)
- [Run it yourself](#run-it-yourself)
- [Deploy your own copy](#deploy-your-own-copy)
- [Testing](#testing)
- [Project structure](#project-structure)
- [Roadmap](#roadmap)
- [License and credit](#license-and-credit)

---

## What is SciCalc?

SciCalc is a Casio-style scientific calculator with a much larger function library than a handheld one: **1,250 functions in 54 categories and 266 constants**, from trigonometry and matrices to chemistry, finance and unit conversion.

You type an expression such as `sqrt(12)+sin(30)*pi` and get the answer, with the display modes you would expect from a scientific calculator (Norm, Fix, Sci, Eng, fractions, degrees/radians/grads, hex/bin/oct, DMS).

The calculator engine is **plain Python**. The same code powers three things:

| Where | How |
|---|---|
| **Browser / phone app** | Python runs inside the page through Pyodide (WebAssembly). After the first load there is no server and no internet needed. |
| **Command line** | `python calculator.py` |
| **Other programs** | A small JSON-friendly API (`scicalc/api.py`) any app can call. |

## Try it

**Open the app: https://scicalc-scientific-calculator.netlify.app/**

It works on Windows, macOS, Linux, Android, iPhone/iPad and Chromebook, in current Chrome, Edge, Firefox and Safari. Nothing to download or sign up for.

**Install it like a normal app** (optional, and it then works with Wi-Fi switched off):

| Device | How |
|---|---|
| Android (Chrome) | Menu (⋮) → **Install app** or **Add to Home screen** |
| iPhone / iPad (Safari) | **Share** → **Add to Home Screen** |
| Windows / macOS / Linux (Chrome or Edge) | Click the install icon in the address bar, or the **Install app** button in SciCalc |

The first start takes a few seconds while the Python engine loads (about 14 MB is saved on your device). After that, it opens instantly and needs no internet.

## Features

**Calculating**
- Full expression parser: brackets, operator precedence, implicit multiplication, `Ans`, variables and memory (`M+`, `M−`, `A`–`X`).
- **Display modes:** Norm, Fix, Sci, Eng, fractions (improper or mixed), symbolic-looking output (π, √), DMS, and hex/bin/oct.
- **Angle modes:** degrees, radians, grads.
- **Complex numbers**, lists and matrices as first-class values.
- Your own **user-defined functions**, and error messages that say what went wrong and where (`Syntax ERROR`, `Math ERROR`, `Argument ERROR`).
- Tables of values for any function with `table1` and `table2`.
- **3D graphs:** plot a surface z = f(x, y) that you can rotate (drag or arrow keys) and zoom (wheel, pinch, + and -). Colours show height, click a point to read its x, y and z, switch to a wireframe, change the ranges and the detail, and choose radians or degrees. Poles such as 1/(x*y) are cut off so the rest stays visible. It is drawn on a plain 2D canvas, so it works offline and on every device.
- **Learn tab (educational mode):** step-by-step explanations for derivatives, integrals, equations, factoring, expanding and limits, plus endless practice problems (fractions, linear and quadratic equations, factoring, expanding, derivatives, integrals, limits) at three levels, with hints, worked solutions and a score. Answers are marked by value, so any equivalent form is accepted.
- **Symbolic maths (exact, step by step):** derivatives, integrals (substitution, by parts, partial fractions), simplify, expand, factor, equation solving, limits and Taylor series, all as exact text, for example `sym_integ('x*e^x')` gives `x*e^x - e^x`. The `_steps` versions show the rules used. Built into SciCalc: no outside libraries.
- **Arbitrary precision:** set Precision to 30, 50, 100, 300 or 1000 digits and the core operations are computed with that many digits (`+ - * / ^`, `sqrt`, `pi`, `e^x`, `ln`, trig, factorials such as `30!`). Functions without a high-precision version (for example `gamma(1/3)`) fall back to ordinary 15-digit arithmetic and the answer carries a note saying so. Or call `hp('sqrt(2)', 50)` for one answer.
- **Graphing:** plot up to 6 equations on one graph, zoom and pan with mouse, touch or keyboard, trace values, and find intersections and x-axis crossings.

**Library, 1,250 functions in 54 categories, for example:**

| Area | Includes |
|---|---|
| Mathematics | Trigonometry, hyperbolic, exponentials and logs, powers and roots, calculus, algebra and sequences, special functions |
| Education | `explain`, `practice`, `practice_check`, `practice_hint`, `practice_answer`, `practice_solution` |
| Symbolic maths | `sym_diff`, `sym_integ`, `sym_definite`, `sym_simplify`, `sym_expand`, `sym_factor`, `sym_solve`, `sym_limit`, `sym_taylor`, and step-by-step versions |
| Numerical accuracy | High-precision values, absolute/relative/percent error, significant digits, error propagation, `correct_digits` |
| Number theory and discrete | Combinatorics, primes, gcd/lcm, base-N and logic |
| Linear algebra | Matrices, vectors, advanced linear algebra, 3D geometry, **decompositions** (LU, QR, Cholesky, eigenvalues and eigenvectors, SVD, condition number) |
| Statistics and data | Descriptive statistics, regression, probability distributions, inference tests, non-parametric tests and ANOVA, machine-learning helpers |
| Science and engineering | Physics, chemistry, electronics and signals, thermodynamics and fluids, engineering and materials, astronomy and orbital mechanics, acoustics and optics |
| Everyday | Finance, unit conversions (83 functions), health and fitness, cooking and home, calendar and dates |

**The app**
- **Searchable Functions and Constants browser**: find any of the 1,250 functions by name or category, read what it does, and run its built-in example with one tap.
- **History** (tap an entry to reuse it), **Memory** and **Settings** tabs.
- Tap the result to copy it.
- Blueprint-style interface with automatic **dark and light themes**, press animations on every control, and a responsive layout that adapts from phone to desktop.
- Remembers your settings and session between visits.

## Examples

Type these into the calculator:

| Expression | Result |
|---|---|
| `sqrt(12)` | `3.464101615` |
| `sin(30)` (in degree mode) | `0.5` |
| `2^10` | `1024` |
| `(2+3i)*(1-i)` | `5+i` |
| `nCr(10,3)` | `120` |
| `factorial(10)` | `3628800` |
| `gcd(48,18)` | `6` |
| `7*list_seq(5)` | `{7, 14, 21, 28, 35}` |
| `table1('x^2+1', 0, 3, 1)` | `{{0, 1}, {1, 2}, {2, 5}, {3, 10}}` |
| `hp('sqrt(2)', 40)` | `1.41421356237309504880168872420969807857` |
| `eigvals({{2,1},{1,2}})` | `{1, 3}` |
| `err_prop1('x^3', 2, 0.01)` | `{8, 0.12}` |
| `sym_diff('x^2*sin(x)')` | `x^2*cos(x) + 2*x*sin(x)` |
| `sym_integ('1/(x^2-1)')` | `ln(abs(x - 1))/2 - ln(abs(x + 1))/2` |
| `sym_solve('x^2-5*x+6=0')` | `x = 2, x = 3` |

> **Making a multiplication table:** `7*list_seq(10)` gives the first ten multiples of 7. Replace `7` with any number.

## Screenshots

<table>
  <tr>
    <td align="center"><b>Dark theme</b></td>
    <td align="center"><b>Light theme</b></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/desktop-dark.png" alt="Dark theme on desktop"></td>
    <td><img src="docs/screenshots/desktop-light.png" alt="Light theme on desktop"></td>
  </tr>
</table>

<table>
  <tr>
    <td align="center"><b>Phone</b></td>
    <td align="center"><b>Phone, scientific keys</b></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/phone.png" alt="SciCalc on a phone" width="340"></td>
    <td><img src="docs/screenshots/phone-scientific.png" alt="SciCalc on a phone with scientific keys open" width="340"></td>
  </tr>
</table>

## How it works

```mermaid
flowchart LR
    UI["Web UI<br/>index.html, app.js, style.css"] -->|"JSON messages"| BR["engine.js<br/>bridge"]
    BR --> WK["Web Worker<br/>py-worker.js"]
    WK --> PY["Pyodide<br/>Python in WebAssembly"]
    PY --> API["scicalc/api.py<br/>Engine and dispatch"]
    API --> CORE["Parser, evaluator,<br/>display formatting"]
    CORE --> LIB["54 function libraries<br/>1,250 functions, 266 constants"]
    SW["Service worker<br/>sw.js"] -. "caches every file for offline use" .-> UI
```

- **Parser and engine** (`parser.py`, `engine.py`): turn text into a result, with precision-aware formatting in `display.py`.
- **Registry** (`registry.py`): every function and constant registers itself with a decorator, such as `@register("nCr", ...)`. The Functions tab, the help text and the self-test are all generated from the same registry, so they cannot drift apart.
- **API** (`api.py`): the only door apps use. Every answer is plain data (dict, list, string, number) and no Python exception ever escapes.
- **Web Worker**: Python runs off the main thread, so the screen never freezes. If a calculation takes longer than 20 seconds, the worker is restarted and your session is restored.
- **Service worker**: precaches the 20 app files, so once loaded the app works with no network.
- **Nothing leaves your device.** There is no backend, no tracking and no account.

## Run it yourself

You only need **Python 3** installed.

```bash
git clone https://github.com/biman-cybersec/SciCalc---Scientific-Calculator.git
cd SciCalc---Scientific-Calculator
```

**Web app on your computer**

```bash
python serve.py
```

Then open <http://localhost:8000>. (Opening `index.html` by double-clicking does not work, because browsers block WebAssembly for files opened from disk.)

**Command-line calculator**

```bash
python calculator.py
```

**List every registered function**

```bash
python calculator.py --selftest
```

## Deploy your own copy

SciCalc is a static site, so any static host works. The app lives in the `webapp/` folder.

**Netlify:** import this repo and leave the build command empty. The included `netlify.toml` already sets the publish directory to `webapp`.

**GitHub Pages, Cloudflare Pages or any other host:** publish the `webapp/` folder.

Remember: install and offline mode need an **https** address (or `localhost`).

**After changing the engine**, rebuild the browser bundle:

```bash
python build_app.py
```

This regenerates `webapp/scicalc.zip` and `webapp/assets.js` (the file list and version the service worker uses).

## Testing

```bash
python calculator.py --selftest     # all 26,812 checks
python run_tests.py --all           # every module, one section each
python run_tests.py lib_trig        # just one module
python run_tests.py --topics        # list the test topics
python scicalc/lib_trig.py          # running a module file directly tests that module
```

The suite has **26,812 checks** with **0 problems**, covering every function, the parser's error handling, display modes, saving and loading sessions, and the app API. The code is also clean under Pyright (Python 3.12, basic mode), configured in `pyrightconfig.json`.

## Project structure

```text
.
├── calculator.py          command-line entry point
├── run_tests.py           per-module and full test runner
├── build_app.py           builds the browser bundle (scicalc.zip, assets.js)
├── serve.py               tiny local web server
├── get_pyodide.py         downloads Pyodide into webapp/pyodide
├── netlify.toml           Netlify settings
├── scicalc/               the calculator engine (53 modules)
│   ├── errors.py, registry.py, arithmetic.py, display.py
│   ├── parser.py, engine.py
│   ├── lib_*.py           function libraries (trig, physics, finance, ...)
│   ├── constants_expansion.py
│   ├── api.py             the plain-data interface used by apps
│   └── tests/             44 test files
├── webapp/                the offline web app (PWA)
│   ├── index.html, style.css, app.js
│   ├── engine.js, py-worker.js, sw.js
│   ├── manifest.webmanifest, icons/
│   ├── pyodide/           Python for the browser
│   └── scicalc.zip        the engine, packaged for the browser
└── docs/screenshots/
```

Each module can be tested on its own, and `scicalc/MODULES.md` describes what every module does.

## Known limits

- The 2D graph finds crossings and touching points by sampling 1500 positions, so two roots closer together than the sampling step can be missed.
- Numerical-method functions (`root_bisection`, `num_integrate_*`, `ode_*`) read their expression text with a small safe evaluator that allows only numbers, `x`/`y`, `pi`, `e`, the arithmetic operators and common maths functions. It never runs arbitrary code.
- **Angle mode:** the calculus functions (`deriv`, `deriv_n`, `partial_x`, `partial_y`, `integrate`, `limit`, ...) evaluate `sin`, `cos` and so on in the current angle mode, so in the default degree mode `deriv_n('sin(1000*x)', 1, 0.1)` is the derivative of sin(1000x°), which is -3.0307. The numerical-methods functions (`num_*`, `root_*`, `ode_*`) always use radians. Set the angle mode to radians when you mean the usual calculus.
- Derivatives (`deriv`, `deriv_n`, `partial_x`, `partial_y`, Taylor) cross-check themselves: first derivatives use Ridders' adaptive method and refuse an answer whose error estimate is large; higher orders must agree across several step sizes, so a function that wiggles too fast gives an error instead of a plausible wrong number.
- Variance, covariance and related statistics are exact for integer and fraction inputs (so `variance(10000000000000001, ..., 10000000000000004)` is exactly 5/3). The accuracy of decimal inputs is limited by the 15 digits a decimal can hold.
- `num_integrate_adaptive` and `num_derivative` come with `num_integrate_error` and `num_derivative_error`, which report their estimated absolute error, and the integrator stops with an error instead of returning a number it could not verify. The older fixed-step functions (`num_integrate_simpson`, `num_integrate_trap`, `gauss_legendre_*`) report no error estimate; use `num_simpson_error` or the adaptive version.
- Sums of decimals in the statistics functions use `math.fsum` (exact rounding), so large offsets such as 1e12+1 do not lose digits.
- The self-test proves the functions match their own recorded examples; it is not a substitute for checking results against an independent reference.

## Roadmap

- ~~Higher-precision mode~~ (done), ~~matrix decompositions and error analysis~~ (done)
- Edit and recall entries in the history
- ~~3D graphs~~ (done: the 3D tab), graphs of parametric and polar curves
- ~~Symbolic maths~~ (done: derivatives, integrals, simplification, equation solving with steps)
- ~~Educational mode~~ (done: the Learn tab)
- Packaged desktop and phone installers

## License and credit

Released under the **SciCalc License**. See [`LICENSE`](LICENSE) and [`COPYRIGHT.txt`](COPYRIGHT.txt) for what you may and may not do with the code.

Created and maintained by **[biman-cybersec](https://github.com/biman-cybersec)**.

If you find a bug or have an idea, please [open an issue](https://github.com/biman-cybersec/SciCalc---Scientific-Calculator/issues).
