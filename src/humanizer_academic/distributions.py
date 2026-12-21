"""Tail probabilities for common test statistics, using only the standard library.

Implemented from the textbook definitions: the regularised incomplete beta function (continued
fraction evaluated with the modified Lentz method) and the regularised incomplete gamma function
(series for small x, continued fraction otherwise). Accuracy is far beyond the 2-3 decimals
reported in manuscripts; the test-suite checks the results against published critical values.
"""
from __future__ import annotations

import math

_EPS = 3e-16
_FPMIN = 1e-300
_MAXIT = 500


def _betacf(a: float, b: float, x: float) -> float:
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > _FPMIN else _FPMIN)
    h = d
    for m in range(1, _MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > _FPMIN else _FPMIN)
        c = 1.0 + aa / c
        c = c if abs(c) > _FPMIN else _FPMIN
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > _FPMIN else _FPMIN)
        c = 1.0 + aa / c
        c = c if abs(c) > _FPMIN else _FPMIN
        de = d * c
        h *= de
        if abs(de - 1.0) < _EPS:
            break
    return h


def betai(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta I_x(a, b)."""
    if not 0.0 <= x <= 1.0:
        raise ValueError("x must be in [0, 1]")
    if x in (0.0, 1.0):
        return x
    ln_bt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    bt = math.exp(ln_bt)
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def gammq(a: float, x: float) -> float:
    """Regularised upper incomplete gamma Q(a, x)."""
    if x < 0 or a <= 0:
        raise ValueError("invalid arguments")
    if x == 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1.0:
        ap, s = a, 1.0 / a
        delta = s
        for _ in range(_MAXIT):
            ap += 1.0
            delta *= x / ap
            s += delta
            if abs(delta) < abs(s) * _EPS:
                break
        return 1.0 - s * math.exp(-x + a * math.log(x) - gln)
    b = x + 1.0 - a
    c, d = 1.0 / _FPMIN, 1.0 / b
    h = d
    for i in range(1, _MAXIT + 1):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        d = d if abs(d) > _FPMIN else _FPMIN
        c = b + an / c
        c = c if abs(c) > _FPMIN else _FPMIN
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < _EPS:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def p_t(t: float, df: float, tails: int = 2) -> float:
    p2 = betai(df / 2.0, 0.5, df / (df + t * t))
    return p2 if tails == 2 else p2 / 2.0


def p_f(f: float, df1: float, df2: float) -> float:
    if f <= 0:
        return 1.0
    return betai(df2 / 2.0, df1 / 2.0, df2 / (df2 + df1 * f))


def p_chi2(x: float, df: float) -> float:
    if x <= 0:
        return 1.0
    return gammq(df / 2.0, x / 2.0)


def p_z(z: float, tails: int = 2) -> float:
    p2 = math.erfc(abs(z) / math.sqrt(2.0))
    return p2 if tails == 2 else p2 / 2.0


def p_r(r: float, df: float, tails: int = 2) -> float:
    if abs(r) >= 1:
        return 0.0
    t = r * math.sqrt(df / (1.0 - r * r))
    return p_t(t, df, tails)
