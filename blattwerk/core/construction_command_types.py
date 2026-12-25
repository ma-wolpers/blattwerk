"""Bausteine der Befehlstabelle für Konstruktionen: Überladung, Befehl, Parametertypen.

Ein Befehl (`CommandSpec`) hat eine oder mehrere Überladungen (`Overload`), unterschieden
an den Typen der Argumente: `Kreis(M, r)`, `Kreis(M, A)` und `Kreis(A, B, C)` sind drei
Überladungen desselben Befehls. Jede Überladung bringt ihre Schreibweise für die Doku
(`form`), eine Erklärung (`doc`) und ein Beispiel mit, das die Tests mit dem gemeinsamen
Vorspann `EXAMPLE_PRELUDE` ausführen. Doku, Fehlermeldungen und Tests entstehen so aus
genau dieser einen Tabelle.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .construction_objects import TYPE_NAMES, GAngle, GCircle, GLine, GPoint, GPolygon, as_number, type_key

PARAM_TYPES: dict[str, tuple[str, Callable[[object], bool]]] = {
    "point": ("Punkt", lambda v: isinstance(v, GPoint)),
    "linear": ("Linie", lambda v: isinstance(v, GLine)),
    "segment": ("Strecke", lambda v: isinstance(v, GLine) and v.kind == "segment"),
    "vector": ("Vektor", lambda v: isinstance(v, GLine) and v.kind == "vector"),
    "circle": ("Kreis", lambda v: isinstance(v, GCircle) and v.is_full),
    "round": ("Kreis oder Bogen", lambda v: isinstance(v, GCircle)),
    "polygon": ("Vieleck", lambda v: isinstance(v, GPolygon)),
    "number": ("Zahl", lambda v: as_number(v) is not None),
    "object": ("Objekt", lambda v: isinstance(v, (GPoint, GLine, GCircle, GPolygon, GAngle))),
    "points": ("Punkte", lambda v: isinstance(v, GPoint)),
}
"""Parametertypen: Name für Meldungen und Prüfung. ``points`` ist variadisch (mindestens drei).

``number`` nimmt auch Strecken, Vektoren (Länge) und Winkel (Gradmaß); der Befehl bekommt
dann die Zahl. Alle anderen Typen bekommen das Objekt selbst.
"""

EXAMPLE_PRELUDE = (
    "A = (1, 1)",
    "B = (7, 1)",
    "C = (3, 5)",
    "P = (8, 4)",
    "M = (4, 3)",
    "g = Gerade(A, B)",
    "s = Strecke(A, C)",
    "k = Kreis(M, 2)",
    "V = Vieleck(A, B, C)",
)
"""Gemeinsamer Vorspann aller Beispiele der Befehlstabelle; steht auch in der Doku."""


@dataclass(frozen=True)
class Overload:
    """Eine Aufrufform eines Befehls.

    Attributes:
        form: Schreibweise für die Doku und Meldungen, etwa ``Kreis(M, r)``.
        params: Parametertypen aus `PARAM_TYPES`, in Reihenfolge.
        run: Ausführung ``run(*argumente, **benannte)``; liefert den Wert, bei Befehlen mit
            mehreren Lösungen (`CommandSpec.multi`) eine nicht leere Liste. Scheitert sie,
            wirft sie `ConstructionError`.
        doc: Erklärung für die Doku (ein Satz).
        example: Vollständige Beispielzeile, ausführbar nach `EXAMPLE_PRELUDE`.
        keywords: Erlaubte benannte Argumente (kanonische Schlüssel, z. B. ``alpha``).
        takes_names: `run` bekommt zusätzlich ``names=``, die Namen der Argumente (``None``,
            wo ein Argument kein bloßer Name ist); `Vieleck` gibt sie seinen Ecken mit,
            damit Bildecken ``A'`` heißen.
    """

    form: str
    params: tuple[str, ...]
    run: Callable[..., object]
    doc: str
    example: str
    keywords: tuple[str, ...] = ()
    takes_names: bool = False

    def accepts(self, args: list) -> bool:
        """Ob die Argumente nach Anzahl und Typ zu dieser Überladung passen.

        Example:
            >>> Overload("f(A)", ("point",), lambda p: p, "", "").accepts([GPoint((0, 0))])
            True
        """
        if self.params == ("points",):
            return len(args) >= 3 and all(PARAM_TYPES["points"][1](arg) for arg in args)
        return len(args) == len(self.params) and all(PARAM_TYPES[param][1](arg) for param, arg in zip(self.params, args))

    def prepare(self, args: list) -> list:
        """Bereitet die angenommenen Argumente für `run` vor.

        Zahlparameter bekommen ihren Zahlwert (eine Strecke wird zu ihrer Länge, ein Winkel zu
        seinem Gradmaß, siehe `as_number`); alle anderen Argumente bleiben Objekte. Variadische
        Überladungen (`points`) erhalten die Liste unverändert.

        Args:
            args: Argumente, für die `accepts` bereits ``True`` ergab.

        Returns:
            Die Argumente in der Form, die `run` erwartet.
        """
        if self.params == ("points",):
            return list(args)
        return [as_number(arg) if param == "number" else arg for param, arg in zip(self.params, args)]


@dataclass(frozen=True)
class CommandSpec:
    """Ein Befehl der Konstruktionssprache.

    Attributes:
        name: Name wie in der Doku, etwa ``Mittelsenkrechte``.
        group: Gruppe der Doku-Tabelle (Punkte, Linien, Kreise, Flächen, Abbildungen, Maße, Zahlen).
        overloads: Aufrufformen; die erste passende gilt.
        multi: Liefert mehrere Lösungen (Schnittpunkte, Tangenten, SsW-Dreiecke); wählen
            mit Index (`Schneide(a, b, 2)`, `n=2`) oder mehreren Namen (`S, T = …`).
    """

    name: str
    group: str
    overloads: tuple[Overload, ...]
    multi: bool = False


_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})

KEYWORD_ALIASES = {"α": "alpha", "β": "beta", "γ": "gamma"}
"""Griechische Schreibweisen benannter Argumente auf ihren kanonischen Schlüssel."""


def command_key(name: str) -> str:
    """Suchschlüssel eines Befehlsnamens: klein, Umlaute als ae/oe/ue, ß als ss.

    Example:
        >>> command_key("Lotfußpunkt"), command_key("LAENGE"), command_key("Länge")
        ('lotfusspunkt', 'laenge', 'laenge')
    """
    return name.lower().translate(_UMLAUTS)


def keyword_key(name: str) -> str:
    """Kanonischer Schlüssel eines benannten Arguments.

    Griechische Buchstaben und Schreibweisen werden vereinheitlicht, damit `α=40°`,
    `alpha=40` und `Alpha=40` dasselbe bedeuten. Die Überladungen nennen nur die
    kanonischen Schlüssel.

    Args:
        name: Schlüssel, wie er im Aufruf steht.

    Returns:
        Den kanonischen Schlüssel.

    Example:
        >>> keyword_key("α"), keyword_key("Beta"), keyword_key("a")
        ('alpha', 'beta', 'a')
    """
    return KEYWORD_ALIASES.get(name, name.lower())


def describe_types(args: list) -> str:
    """Beschreibt die Typen gegebener Argumente für Fehlermeldungen.

    `GK003` nennt so, was tatsächlich übergeben wurde, neben den Formen, die der Befehl
    kennt; die Lehrkraft sieht direkt, welches Argument nicht passt.

    Args:
        args: Ausgewertete Argumente.

    Returns:
        Etwa ``(Punkt, Strecke)``.
    """
    return "(" + ", ".join(TYPE_NAMES[type_key(arg)] for arg in args) + ")"
