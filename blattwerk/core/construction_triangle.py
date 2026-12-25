"""Dritte Ecke eines Dreiecks aus der Grundseite AB und zwei weiteren Angaben.

Bezeichnungen wie in der Schule (siehe `docs/intern/FACHKONVENTIONEN_MATHEMATIK.md`):
Seite `a` liegt der Ecke A gegenüber (also BC), `b` = AC, `c` = AB; der Winkel α liegt
bei A, β bei B, γ bei C. Die Grundseite c ergibt sich aus den Punkten A und B, dazu kommen
genau zwei der Angaben a, b, α, β, γ. Damit sind alle Kongruenzsätze abgedeckt: SSS (a, b),
SWS (b, α bzw. a, β), WSW (α, β), SWW (α, γ bzw. β, γ) und SsW (a, α; b, β; a, γ; b, γ),
der letzte mit 0, 1 oder 2 Lösungen.

Die Ecke C liegt immer **links** der Richtung A→B (bei waagerechter Grundseite von links nach
rechts also oberhalb), wie beim Konstruieren mit dem Zirkel üblich. Wer C unterhalb will,
vertauscht A und B.
"""

from __future__ import annotations

import math

from .construction_math import EPS, Point, cross, dist, heading, intersect_circles, intersect_line_circle, ordered, polar, sub
from .diagram_numbers import format_decimal

LENGTH_KEYS = ("a", "b")
ANGLE_KEYS = ("alpha", "beta", "gamma")


def _ray_circle(start: Point, degrees: float, center: Point, radius: float) -> list[Point]:
    """Schnittpunkte des Strahls ab `start` in Richtung `degrees` mit einem Kreis (nur ``t > 0``)."""
    target = polar(start, 1.0, degrees)
    return [point for point, t in intersect_line_circle(start, target, center, radius) if t > EPS]


def _from_alpha_beta(a: Point, b: Point, alpha: float, beta: float) -> list[Point]:
    """WSW: Die Länge AC folgt aus dem Sinussatz, ``b = c·sin β / sin(α + β)``."""
    c = dist(a, b)
    length = c * math.sin(math.radians(beta)) / math.sin(math.radians(alpha + beta))
    return [polar(a, length, heading(sub(b, a)) + alpha)]


def _alphas_from_side_and_gamma(c: float, side: float, gamma: float) -> list[float]:
    """SsW mit γ: mögliche Winkel gegenüber `side` aus ``sin = side·sin γ / c`` (0, 1 oder 2)."""
    ratio = side * math.sin(math.radians(gamma)) / c
    if ratio > 1 + EPS:
        return []
    first = math.degrees(math.asin(min(ratio, 1.0)))
    candidates = [first] if abs(first - 90.0) < 1e-7 else [first, 180.0 - first]
    return [angle for angle in candidates if angle > EPS and angle + gamma < 180.0 - EPS]


def third_point(a: Point, b: Point, given: dict[str, float]) -> tuple[list[Point], str]:
    """Berechnet die möglichen Lagen der Ecke C.

    Args:
        a: Ecke A.
        b: Ecke B.
        given: Genau zwei der Schlüssel `a`, `b` (Längen) und `alpha`, `beta`, `gamma` (Grad).

    Returns:
        ``(punkte, problem)``: die Lösungen in der einheitlichen Reihenfolge von `ordered`
        und, wenn es keine gibt, eine Begründung für die Lehrkraft (sonst ``""``).

    Example:
        >>> third_point((0, 0), (4, 0), {"a": 3, "b": 5})
        ([(4.0, 3.0)], '')
        >>> third_point((0, 0), (4, 0), {"a": 1, "b": 2})[1]
        'Mit a = 1, b = 2 und c = 4 gibt es kein Dreieck: Zwei Seiten zusammen müssen länger sein als die dritte.'
    """
    keys = set(given)
    if dist(a, b) < EPS:
        return [], "A und B sind derselbe Punkt."
    if len(keys) != 2 or not keys <= set(LENGTH_KEYS + ANGLE_KEYS):
        return [], "Gib genau zwei der Angaben a, b, α, β, γ an (c ist die Strecke AB)."
    for key in keys & set(LENGTH_KEYS):
        if given[key] <= 0:
            return [], f"Die Seite {key} muss länger als 0 sein."
    for key in keys & set(ANGLE_KEYS):
        if not 0 < given[key] < 180:
            return [], "Ein Dreieckswinkel liegt zwischen 0° und 180°."
    angles = [given[key] for key in keys & set(ANGLE_KEYS)]
    if sum(angles) >= 180 - EPS:
        return [], "Die Winkel zusammen ergeben schon 180° oder mehr."
    points = _solve(a, b, given, keys)
    if points:
        return ordered(points), ""
    return [], _impossible(dist(a, b), given, keys)


def _solve(a: Point, b: Point, given: dict[str, float], keys: set[str]) -> list[Point]:
    """Die Lösungen je Fall, ohne Plausibilitätsprüfung (die macht `third_point`).

    Winkel werden an der Grundseite angetragen: α in A gegen den Uhrzeigersinn ab A→B,
    β in B im Uhrzeigersinn ab B→A, damit C links von A→B liegt. Fälle mit γ werden über
    die Winkelsumme bzw. den Sinussatz auf α und β zurückgeführt.

    Args:
        a: Ecke A.
        b: Ecke B.
        given: Angaben wie bei `third_point`.
        keys: Die Schlüssel von `given`.
    """
    base = heading(sub(b, a))
    c = dist(a, b)
    if keys == {"a", "b"}:
        return [point for point in _circle_points(a, given["b"], b, given["a"]) if _left_of(a, b, point)]
    if keys == {"b", "alpha"}:
        return [polar(a, given["b"], base + given["alpha"])]
    if keys == {"a", "beta"}:
        return [polar(b, given["a"], base + 180.0 - given["beta"])]
    if keys == {"alpha", "beta"}:
        return _from_alpha_beta(a, b, given["alpha"], given["beta"])
    if keys == {"alpha", "gamma"}:
        return _from_alpha_beta(a, b, given["alpha"], 180.0 - given["alpha"] - given["gamma"])
    if keys == {"beta", "gamma"}:
        return _from_alpha_beta(a, b, 180.0 - given["beta"] - given["gamma"], given["beta"])
    if keys == {"a", "alpha"}:
        return _ray_circle(a, base + given["alpha"], b, given["a"])
    if keys == {"b", "beta"}:
        return _ray_circle(b, base + 180.0 - given["beta"], a, given["b"])
    if keys == {"a", "gamma"}:
        return [_from_alpha_beta(a, b, alpha, 180.0 - alpha - given["gamma"])[0] for alpha in _alphas_from_side_and_gamma(c, given["a"], given["gamma"])]
    if keys == {"b", "gamma"}:
        return [_from_alpha_beta(a, b, 180.0 - beta - given["gamma"], beta)[0] for beta in _alphas_from_side_and_gamma(c, given["b"], given["gamma"])]
    return []


def _circle_points(c1: Point, r1: float, c2: Point, r2: float) -> list[Point]:
    """SSS: Schnitt der Kreise um A (Radius b) und B (Radius a).

    Berühren sich die Kreise nur, lägen A, B und C auf einer Linie (entartetes Dreieck);
    das zählt nicht als Lösung.
    """
    points = intersect_circles(c1, r1, c2, r2)
    return points if len(points) == 2 else []


def _left_of(a: Point, b: Point, point: Point) -> bool:
    """Ob `point` echt links der Richtung A→B liegt (kein entartetes Dreieck)."""
    return cross(sub(b, a), sub(point, a)) > EPS * max(1.0, dist(a, b))


def _impossible(c: float, given: dict[str, float], keys: set[str]) -> str:
    """Begründung, warum es kein Dreieck gibt, passend zum Fall.

    Bei SSS verletzen die Seiten die Dreiecksungleichung; in den SsW-Fällen reicht die
    gegebene Seite nicht bis zum freien Schenkel des gegebenen Winkels.

    Args:
        c: Länge der Grundseite AB.
        given: Die Angaben wie bei `third_point`.
        keys: Die Schlüssel von `given`.
    """
    shown = ", ".join(f"{_SYMBOL[key]} = {_number(given[key])}{'°' if key in ANGLE_KEYS else ''}" for key in sorted(keys, key=_ORDER.index))
    if keys == {"a", "b"}:
        return f"Mit {shown} und c = {_number(c)} gibt es kein Dreieck: Zwei Seiten zusammen müssen länger sein als die dritte."
    return f"Mit {shown} und c = {_number(c)} gibt es kein Dreieck: Die Seite reicht nicht bis zum anderen Schenkel."


_SYMBOL = {"a": "a", "b": "b", "alpha": "α", "beta": "β", "gamma": "γ"}
_ORDER = ["a", "b", "alpha", "beta", "gamma"]


def _number(value: float) -> str:
    """Zahl für Meldungen, höchstens zwei Nachkommastellen (Dezimalkomma)."""
    return format_decimal(value, 2)
