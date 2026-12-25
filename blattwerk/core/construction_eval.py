"""Auswertung einer Konstruktion: Zeile für Zeile, mit Namen, Fehlern und Sichtbarkeitsprüfung.

Renderer und Validator rufen beide `evaluate_construction` auf (eine Quelle für „was ist
gezeichnet, was ist falsch“). Regeln:

* Namen gelten ab ihrer Zeile; ein Name später im Text ist `GK004` („noch nicht definiert“).
  Namen und Befehle stören sich nicht: ``name(`` ist immer ein Aufruf, ein bloßes ``name``
  immer ein Verweis. So bleiben ``X``, ``Y`` oder ``Höhe`` als Namen frei, obwohl es die
  Befehle ``x(…)``, ``y(…)`` und ``Höhe(…)`` gibt.
* Scheitert eine Zeile, gilt ihr Name als fehlerhaft. Zeilen, die ihn benutzen, werden
  still übersprungen; gemeldet wird nur die Ursache (keine Fehlerkaskaden).
* Befehle mit mehreren Lösungen verteilen sie auf mehrere Namen (`S, T = …`), ein Index
  wählt eine (`Schneide(a, b, 2)`); unbenannt werden alle gezeichnet.
* Bilder benannter Vielecke unter Abbildungen bekommen Bildpunkte (`A'`, `B'` …), die man
  danach benutzen kann.
* Sichtbar im Arbeitsblatt, aber abhängig von einem Objekt nur der Lösung: Warnung `GK012`.
"""

from __future__ import annotations

import difflib
import operator as op
import re
from dataclasses import dataclass

from .construction_commands import COMMANDS_BY_KEY, call_command, find_command
from .construction_command_types import keyword_key
from .construction_math import same
from .construction_objects import TYPE_NAMES, ConstructionError, GAngle, GCircle, GLine, GPoint, GPolygon, as_number, measure_of, type_key
from .construction_syntax import LABEL_SHOW, LABEL_SOLVE, Statement, Style, parse_construction
from .diagram_expression import Expr
from .diagram_text import ParseIssue

_NUMBER = re.compile(r"^\d+(?:\.\d+)?°?$")
_DECIMAL_COMMA = re.compile(r"\d,\d")
_OPERATORS = {"+": op.add, "-": op.sub, "*": op.mul, "/": op.truediv, "^": op.pow}


@dataclass(frozen=True)
class Built:
    """Ein gezeichnetes (oder verstecktes) Objekt der Konstruktion.

    Attributes:
        name: Name oder ``None`` (unbenannt).
        value: Das Objekt (`GPoint`, `GLine`, `GCircle`, `GPolygon`, `GAngle`).
        line: Zeile in der Konstruktion.
        show: Sichtbarkeit (`both`, `worksheet`, `solution`).
        style: Darstellung.
        implicit: Bildpunkt, den eine Abbildung eines Vielecks angelegt hat.
    """

    name: str | None
    value: object
    line: int
    show: str
    style: Style
    implicit: bool = False


@dataclass(frozen=True)
class ConstructionResult:
    """Ergebnis: zeichenbare Objekte in Zeilenreihenfolge und alle Meldungen (Zeilen der Konstruktion)."""

    objects: tuple[Built, ...]
    issues: tuple[ParseIssue, ...]


def style_problems(style: Style, value) -> list[str]:
    """Stilangaben, die zum Objekttyp nicht passen (Warnung `GK009` statt stillem Ignorieren).

    Args:
        style: Der Stil der Anweisung.
        value: Das berechnete Objekt.

    Returns:
        Begründungen; leer, wenn alles passt.

    Example:
        >>> style_problems(Style(marks=2, label="="), GLine((0.0, 0.0), (1.0, 0.0), "line"))
        ['`marks` gibt es nur für Strecken, Vektoren und Winkel.', 'Eine Gerade hat kein Maß für `label==`/`label=?`.']
    """
    problems = []
    if style.marks and not ((isinstance(value, GLine) and value.kind in ("segment", "vector")) or isinstance(value, GAngle)):
        problems.append("`marks` gibt es nur für Strecken, Vektoren und Winkel.")
    if style.arcs and not (isinstance(value, GCircle) and value.is_full):
        problems.append("`arcs` gibt es nur für Vollkreise.")
    if style.fill and not (isinstance(value, (GPolygon, GAngle)) or (isinstance(value, GCircle) and (value.is_full or value.sector))):
        problems.append("`fill` gibt es nur für Vielecke, Kreise, Kreissektoren und Winkel.")
    if style.label in (LABEL_SHOW, LABEL_SOLVE) and measure_of(value) is None:
        name = TYPE_NAMES[type_key(value)]
        article = "Ein" if name in ("Punkt", "Strahl", "Kreisbogen") else "Eine"
        problems.append(f"{article} {name} hat kein Maß für `label==`/`label=?`.")
    return problems


def _references(expr: Expr) -> set[str]:
    """Namen, die ein Ausdruck benutzt.

    Grundlage für zwei Regeln: Zeilen mit einem fehlerhaften Namen werden still übersprungen,
    und Objekte, die von einem Objekt nur der Lösung abhängen, warnen mit `GK012`.
    Befehlsnamen und die Schlüssel benannter Argumente sind keine Verweise.

    Args:
        expr: Ausdrucksbaum.

    Returns:
        Die benutzten Namen.

    Example:
        >>> from blattwerk.core.construction_syntax import GRAMMAR
        >>> from blattwerk.core.diagram_expression import parse_expression
        >>> sorted(_references(parse_expression("Dreieckspunkt(A, B, a=r + 1)", GRAMMAR)))
        ['A', 'B', 'r']
    """
    if expr.is_leaf:
        return set() if _NUMBER.match(expr.value) else {expr.value}
    if expr.value == "call":
        return set().union(*(_references(child) for child in expr.children[1:]))
    if expr.value == "=":
        return _references(expr.children[1])
    return set().union(*(_references(child) for child in expr.children))


class _Evaluator:
    """Hält Namen, fehlerhafte Namen und Abhängigkeiten während einer Auswertung."""

    def __init__(self):
        """Leerer Namensraum für eine Auswertung.

        Attributes:
            values: Gebundene Namen und ihre Werte (Objekte oder Zahlen).
            broken: Namen aus fehlerhaften Zeilen; wer sie benutzt, wird still übersprungen.
            solution_only: Ob ein Name nur in der Lösung sichtbar ist, auch über Abhängigkeiten.
            objects: Zeichenbare Objekte in Zeilenreihenfolge.
            issues: Gesammelte Meldungen.
        """
        self.values: dict[str, object] = {}
        self.broken: set[str] = set()
        self.solution_only: dict[str, bool] = {}
        self.objects: list[Built] = []
        self.issues: list[ParseIssue] = []

    # --- Ausdrücke -------------------------------------------------------------
    def value(self, expr: Expr, top: bool = False):
        """Wert eines Ausdrucks; bei `top` dürfen Befehle mit mehreren Lösungen eine Liste liefern.

        Raises:
            ConstructionError: Unbekannter Name oder Befehl, falsche Typen, Rechenfehler.
        """
        if expr.is_leaf:
            return self._leaf(expr.value)
        if expr.value == "tuple":
            coordinates = [as_number(self.value(child)) for child in expr.children]
            if len(coordinates) != 2 or None in coordinates:
                raise ConstructionError("GK003", "Ein Punkt hat genau zwei Zahlen als Koordinaten: `(x, y)`.")
            return GPoint((coordinates[0], coordinates[1]))
        if expr.value == "call":
            return self._call(expr, top)
        if expr.value == "=":
            raise ConstructionError("GK001", "Ein `=` steht hier fehl am Platz; benannte Angaben gibt es nur in Aufrufen wie `Dreieckspunkt(A, B, a=4, b=5)`.")
        numbers = [as_number(self.value(child)) for child in expr.children]
        if None in numbers:
            raise ConstructionError("GK003", f"`{expr.value}` rechnet nur mit Zahlen (auch Längen von Strecken und Winkelmaße).")
        return self._arithmetic(expr.value, numbers)

    def _leaf(self, token: str):
        """Wert eines Blatts: Zahl oder benanntes Objekt.

        Args:
            token: Zahl (``3``, ``2.5``, ``40°``) oder Name.

        Returns:
            Die Zahl als ``float`` oder das gebundene Objekt.

        Raises:
            ConstructionError: `GK001` für einen Befehl ohne Klammern (mit Beispiel der richtigen
                Form), `GK004` für einen unbekannten Namen.
        """
        if _NUMBER.match(token):
            return float(token.rstrip("°"))
        if token in self.values:
            return self.values[token]
        if find_command(token) is not None:
            raise ConstructionError("GK001", f"`{token}` ist ein Befehl; schreibe ihn mit Klammern, etwa `{find_command(token).overloads[0].form}`.")
        raise ConstructionError("GK004", f"`{token}` ist (noch) nicht definiert; Namen gelten erst ab der Zeile, in der sie entstehen.")

    def _call(self, expr: Expr, top: bool):
        """Führt einen Befehlsaufruf aus.

        Argumente werden zuerst ausgewertet, benannte Argumente kanonisiert (`keyword_key`). Die
        Namen der positionalen Argumente reisen mit, damit `Vieleck` seine Ecken kennt.
        Verschachtelte Befehle mit mehreren Lösungen (`Kreis(Schneide(a, b), 2)`) müssen genau
        eine Lösung liefern.

        Args:
            expr: Aufrufknoten (erstes Kind ist der Befehlsname).
            top: Ob der Aufruf die ganze Zeile ist (dann darf er mehrere Lösungen liefern).

        Returns:
            Den Wert oder, ganz oben, die Liste der Lösungen.

        Raises:
            ConstructionError: `GK002` für einen unbekannten Befehl (mit Vorschlag bei einem
                Tippfehler), `GK006` für eine fehlende Auswahl, sonst die Fehler des Befehls.
        """
        name = expr.children[0].value
        spec = find_command(name)
        if spec is None:
            close = difflib.get_close_matches(name.lower(), [key for key in COMMANDS_BY_KEY], n=1, cutoff=0.75)
            hint = f" Meintest du `{COMMANDS_BY_KEY[close[0]].name}`?" if close else ""
            raise ConstructionError("GK002", f"Den Befehl `{name}` gibt es nicht.{hint}")
        args, keywords, names = [], {}, []
        for child in expr.children[1:]:
            if child.value == "=":
                keywords[keyword_key(child.children[0].value)] = self.value(child.children[1])
            else:
                args.append(self.value(child))
                names.append(child.value if child.is_leaf and not _NUMBER.match(child.value) else None)
        result = call_command(spec, args, keywords, names)
        if spec.multi and not top:
            if len(result) != 1:
                raise ConstructionError("GK006", f"`{spec.name}` liefert hier {len(result)} Lösungen; wähle eine mit ihrer Nummer, etwa `{spec.name}(…, 1)`.")
            return result[0]
        return result

    @staticmethod
    def _arithmetic(symbol: str, numbers: list[float]) -> float:
        """Vorzeichen, Grundrechenarten und Potenz.

        Raises:
            ConstructionError: `GK008` bei Division durch 0, Überlauf oder einer Potenz ohne
                reelles Ergebnis (etwa ``(-8)^0.5``).
        """
        if len(numbers) == 1:
            return -numbers[0]
        try:
            result = _OPERATORS[symbol](*numbers)
        except (ZeroDivisionError, OverflowError) as error:
            raise ConstructionError("GK008", "Division durch 0 oder eine Zahl, die zu groß wird.") from error
        if isinstance(result, complex):
            raise ConstructionError("GK008", "Die Potenz hat kein reelles Ergebnis (Wurzel aus einer negativen Zahl).")
        return float(result)

    # --- Anweisungen -----------------------------------------------------------
    def run(self, statement: Statement) -> None:
        """Wertet eine Anweisung aus und bindet ihre Namen.

        Reihenfolge: unlesbare Zeile und Zeilen mit fehlerhaften Namen werden übersprungen (ihre
        eigenen Namen gelten dann ebenfalls als fehlerhaft), dann doppelte Namen (`GK005`), dann
        die Auswertung. Danach folgt die Prüfung `GK012`: ein im Arbeitsblatt sichtbares Objekt
        darf nicht von einem Objekt nur der Lösung abhängen.

        Args:
            statement: Die gelesene Anweisung.
        """
        if statement.expr is None:
            self.broken.update(statement.names)
            return
        references = _references(statement.expr)
        if references & self.broken:
            self.broken.update(statement.names)
            return
        problem = self._name_problem(statement.names)
        if problem:
            self.issues.append(ParseIssue("GK005", "error", statement.line, problem))
            return
        try:
            results = self._results(statement, self.value(statement.expr, top=True))
        except ConstructionError as error:
            hint = " Dezimalzahlen schreibst du mit Punkt (2.5)." if error.code == "GK003" and _DECIMAL_COMMA.search(statement.text) else ""
            self.issues.append(ParseIssue(error.code, "error", statement.line, error.message + hint))
            self.broken.update(statement.names)
            return
        depends_on_solution = any(self.solution_only.get(name, False) for name in references)
        for name, value in results:
            self._bind(statement, name, value, depends_on_solution)
        drawn = [value for _name, value in results if not isinstance(value, float)]
        for problem in style_problems(statement.style, drawn[0]) if drawn else []:
            self.issues.append(ParseIssue("GK009", "warning", statement.line, problem))
        if depends_on_solution and statement.show != "solution" and not statement.style.hidden and any(not isinstance(v, float) for _n, v in results):
            source = next(name for name in sorted(references) if self.solution_only.get(name))
            self.issues.append(ParseIssue("GK012", "warning", statement.line, f"Das Objekt ist im Arbeitsblatt sichtbar, hängt aber von `{source}` ab, das nur in der Lösung steht; so verrät es die Lösung."))

    def _name_problem(self, names: tuple[str, ...]) -> str:
        """Prüft, ob die Namen einer Anweisung frei sind.

        Auch Namen fehlerhafter Zeilen gelten als vergeben, damit eine Korrektur weiter unten
        nicht still den kaputten Namen ersetzt.

        Args:
            names: Die Namen links vom ``=``.

        Returns:
            Eine Begründung für `GK005` oder einen leeren Text.
        """
        for index, name in enumerate(names):
            if name in self.values or name in self.broken or name in names[:index]:
                return f"Der Name `{name}` ist schon vergeben."
        return ""

    def _results(self, statement: Statement, value) -> list[tuple[str | None, object]]:
        """Verteilt einen Wert bzw. mehrere Lösungen auf die Namen der Anweisung.

        Unbenannte Mehrfachlösungen werden alle gezeichnet; benannte brauchen genau so viele
        Namen, wie es Lösungen gibt.

        Args:
            statement: Die Anweisung.
            value: Ein Wert oder die Liste der Lösungen eines Befehls mit mehreren Lösungen.

        Returns:
            Paare aus Name (oder ``None``) und Wert.

        Raises:
            ConstructionError: `GK006`, wenn Anzahl der Lösungen und der Namen nicht passen.
        """
        names = statement.names
        values = value if isinstance(value, list) else [value]
        if isinstance(value, list) and not names:
            return [(None, item) for item in values]
        if len(values) == len(names) or (not names and len(values) == 1):
            return list(zip(names or (None,), values))
        if isinstance(value, list) and len(names) == 1:
            raise ConstructionError("GK006", f"Es gibt {len(values)} Lösungen; schreibe mehrere Namen (`{names[0]}, {names[0]}2 = …`) oder wähle eine mit ihrer Nummer.")
        raise ConstructionError("GK006", f"Es gibt {len(values)} Lösung{'en' if len(values) != 1 else ''}, aber {len(names)} Namen.")

    def _bind(self, statement: Statement, name: str | None, value, depends_on_solution: bool) -> None:
        """Bindet einen Namen, merkt die Sichtbarkeit und sammelt zeichenbare Objekte.

        Zahlen werden gebunden, aber nicht gezeichnet. Bilder benannter Vielecke unter einer
        Abbildung bekommen zusätzlich Bildpunkte (`_image_points`).

        Args:
            statement: Die Anweisung.
            name: Der Name oder ``None``.
            value: Der Wert.
            depends_on_solution: Ob die Anweisung ein Objekt nur der Lösung benutzt.
        """
        solution_only = statement.show == "solution" or depends_on_solution
        if name is not None:
            self.values[name] = value
            self.solution_only[name] = solution_only
        if isinstance(value, float):
            return
        self.objects.append(Built(name, value, statement.line, statement.show, statement.style))
        if isinstance(value, GPolygon) and self._is_mapping(statement):
            self._image_points(statement, value, solution_only)

    @staticmethod
    def _is_mapping(statement: Statement) -> bool:
        """Ob die Anweisung direkt eine Abbildung aufruft.

        Nur dann sind Vielecksecken Bildpunkte im Sinne des Unterrichts; ein neues Vieleck aus
        Punkten bekommt keine gestrichenen Namen.

        Args:
            statement: Eine lesbare Anweisung.

        Returns:
            ``True`` für Befehle der Gruppe „Abbildungen“.
        """
        expr = statement.expr
        spec = find_command(expr.children[0].value) if expr.value == "call" else None
        return spec is not None and spec.group == "Abbildungen"

    def _image_points(self, statement: Statement, polygon: GPolygon, solution_only: bool) -> None:
        """Legt Bildpunkte `A'` … an.

        Ist ein Name schon an einer anderen Stelle vergeben (zweites Bild desselben Vielecks),
        bleibt die Ecke unbenannt und es gibt die Warnung `GK005`: die Konstruktion ist
        richtig, nur die Beschriftung wäre doppelt. Abhilfe: das Bild eines Bildes nehmen
        (dann `A''`) oder die Ecken mit `Vieleck(…)` neu benennen.
        """
        for corner, name in zip(polygon.corners, polygon.names):
            if name is None:
                continue
            known = self.values.get(name)
            if known is not None or name in self.broken:
                if not (isinstance(known, GPoint) and same(known.xy, corner)):
                    self.issues.append(ParseIssue("GK005", "warning", statement.line, f"Der Bildpunkt `{name}` ist schon vergeben; diese Ecke bleibt unbeschriftet."))
                continue
            point = GPoint(corner)
            self.values[name] = point
            self.solution_only[name] = solution_only
            self.objects.append(Built(name, point, statement.line, statement.show, Style(hidden=statement.style.hidden), implicit=True))


def evaluate_construction(text: str) -> ConstructionResult:
    """Liest und wertet eine Konstruktion aus.

    Args:
        text: Inhalt der Sektion `construction`.

    Returns:
        Zeichenbare Objekte und alle Meldungen (Zeilen relativ zur Konstruktion).

    Example:
        >>> result = evaluate_construction("A = (0, 0)\\nB = (4, 0)\\nC = Dreieckspunkt(A, B, a=3, b=5)\\nX = Kreis(A, B")
        >>> [(b.name, b.value) for b in result.objects][-1], [i.code for i in result.issues]
        (('C', GPoint(xy=(4.0, 3.0))), ['GK001'])
    """
    statements, issues = parse_construction(text)
    evaluator = _Evaluator()
    evaluator.issues.extend(issues)
    for statement in statements:
        evaluator.run(statement)
    return ConstructionResult(tuple(evaluator.objects), tuple(sorted(evaluator.issues, key=lambda issue: issue.line)))
