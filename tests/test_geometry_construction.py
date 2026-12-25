"""Zeichnen der Sektion `construction` in `:::geometry` (Szene, Labels, Lücken, Sichtbarkeit)."""

import math
import re

import yaml

from blattwerk.core.answer_grid_construction_marks import clip_line
from blattwerk.core.answer_grid_frame import resolve_geometry_frame
from blattwerk.core.answer_grid_primitives import _render_grid_primitives_svg, layout_geometry_scene

OPTIONS = {"width": "10", "height": "8"}


def svg(construction, include_solutions=False, options=None):
    """SVG-Overlay einer Konstruktion."""
    options = options or OPTIONS
    payload = {"construction": construction}
    return _render_grid_primitives_svg(options, payload, resolve_geometry_frame(options), include_solutions)


def labels(construction, include_solutions=False, options=None):
    """Label-Texte der Szene (in Szenenreihenfolge)."""
    options = options or OPTIONS
    scene, _placement = layout_geometry_scene(options, {"construction": construction}, resolve_geometry_frame(options), include_solutions)
    return [spec.text for spec in scene.labels]


def test_points_are_labelled_with_their_names_and_unnamed_ones_not():
    """Punkte zeigen ihren Namen; unbenannte Punkte und andere Objekte bleiben ohne Label."""
    assert labels("A = (1, 1)\nB = (5, 1)\nStrecke(A, B)\nMittelpunkt(A, B)") == ["A", "B"]


def test_measure_labels_show_or_gap_by_version():
    """`label==` zeigt das Maß, `label=?` ist im Arbeitsblatt eine Schreiblinie, in der Lösung das Maß."""
    text = "A = (1, 1) | label=\"\"\nB = (4, 5) | label=\"\"\ns = Strecke(A, B) | label==\nt = Strecke(B, A) | label=?"
    assert labels(text, options={**OPTIONS, "unit": "cm"}) == ["5 cm", "_____"]
    assert labels(text, True, options={**OPTIONS, "unit": "cm"}) == ["5 cm", "5 cm"]


def test_text_gap_in_label():
    """`label="b = %{6 cm}"`: Text bleibt, nur die Lücke wird zur Linie; Lösung in Lösungsfarbe."""
    text = 'A = (1, 1) | label=""\nC = (1, 7) | label=""\nStrecke(A, C) | label="b = %{6 cm}"'
    assert labels(text) == ["b = _____"]
    assert labels(text, True) == ["b = 6 cm"]
    assert "grid-segment-label grid-mode-solution" in svg(text, True)


def test_angle_label_and_right_angle_dot():
    """Winkelmaß ganzzahlig in Grad; ein rechter Winkel trägt Punkt oder Maß, nie beides."""
    right = "A = (1, 1)\nB = (5, 1)\nC = (1, 4)\nWinkel(B, A, C)"
    assert labels(right + " | label==")[-1] == "90°"
    assert "grid-angle-dot" in svg(right)
    assert "grid-angle-dot" in svg(right + ' | label="γ"')
    for label in ("label==", "label=?", 'label="%{90°}"'):
        assert "grid-angle-dot" not in svg(f"{right} | {label}")
        assert "grid-angle-dot" not in svg(f"{right} | {label}", True)
    assert "grid-angle-dot" not in svg("A = (1, 1)\nB = (5, 1)\nC = (2, 4)\nWinkel(B, A, C)")


def test_right_angle_dot_sits_in_the_middle_of_its_arc():
    """Der Punkt sitzt im Schwerpunkt der Bogenfläche, ein Namenslabel hinter dem kleinen Bogen."""
    drawn = svg("A = (2, 2)\nB = (6, 2)\nC = (2, 6)\nWinkel(B, A, C) | label=\"γ\"")
    arc = re.search(r"class='grid-angle [^']*' d='M ([0-9.]+)[ ,]([0-9.]+) A ([0-9.]+)", drawn)
    start_x, start_y, radius = (float(value) for value in arc.groups())
    dot = re.search(r"grid-angle-dot[^>]*cx='([0-9.]+)' cy='([0-9.]+)'", drawn)
    vertex = (start_x - radius, start_y)  # erster Schenkel zeigt nach rechts
    distance = math.hypot(float(dot.group(1)) - vertex[0], float(dot.group(2)) - vertex[1])
    assert radius == 0.6
    assert abs(distance - 0.36) < 0.01


def _angle_label_polar(construction):
    """Lage des platzierten Winkelmaßes relativ zum Scheitel: (Richtung in Grad, Abstand)."""
    scene, placement = layout_geometry_scene(OPTIONS, {"construction": construction}, resolve_geometry_frame(OPTIONS), True)
    index = next(i for i, spec in enumerate(scene.labels) if "grid-angle-label" in spec.css_class)
    vertex = scene.labels[index].area[0]
    x, y = placement.positions[index]
    return math.degrees(math.atan2(vertex[1] - y, x - vertex[0])) % 360.0, math.hypot(x - vertex[0], y - vertex[1])


def test_angle_measure_stands_inside_the_angle():
    """Das Winkelmaß steht zwischen den Schenkeln, bei nicht zu spitzen Winkeln im (vergrößerten) Bogen."""
    text = "A = (2, 2)\nB = (6, 2)\nC = (2, 6)\nWinkel(B, A, C) | label=="
    direction, distance = _angle_label_polar(text)
    assert 0.0 < direction < 90.0
    radius = float(re.search(r"class='grid-angle [^']*' d='M [^A]*A ([0-9.]+)", svg(text, True)).group(1))
    assert radius > 0.6 and distance < radius
    acute = _angle_label_polar("A = (1, 2)\nB = (8, 2)\nC = (8, 4)\nWinkel(B, A, C) | label==")
    assert 0.0 < acute[0] < 16.0
    reflex = _angle_label_polar("A = (5, 4)\nB = (7, 4)\nC = (5.5, 6)\nWinkel(C, A, B) | label==")
    assert not 0.0 <= reflex[0] <= 76.0


def test_solution_only_objects_and_hidden_objects():
    """`%`-Zeilen nur in der Lösung; `hidden` nie, aber benutzbar."""
    text = "A = (1, 1)\nB = (5, 1)\nm = Mittelsenkrechte(A, B) | hidden\n% M = Schneide(m, Gerade(A, B))"
    assert labels(text) == ["A", "B"]
    assert labels(text, True) == ["A", "B", "M"]
    assert "grid-line" not in svg(text, True)


def test_lines_are_clipped_and_vectors_get_heads():
    """Geraden laufen bis an den Rand des sichtbaren Bereichs; Vektoren haben eine Spitze."""
    drawn = svg("g = Gerade((1, 1), (2, 1))\nv = Vektor((1, 2), (3, 2))")
    xs = [float(x) for x in re.findall(r"grid-line [^>]*x1='([-\d.]+)'", drawn)]
    assert xs and xs[0] < 0  # bis in den Randbereich links
    assert "grid-vector-arrowhead" in drawn


def test_clip_line_misses_and_rays():
    """Eine Gerade außerhalb ergibt nichts; ein Strahl in die falsche Richtung auch nicht."""
    extent = (0.0, 0.0, 4.0, 3.0)
    assert clip_line((0.0, 5.0), (1.0, 5.0), "line", extent) is None
    assert clip_line((5.0, 1.0), (6.0, 1.0), "ray", extent) is None


def test_compass_arcs_at_points_on_circle_only():
    """`arcs`: kurze Bögen an Punkten auf dem Kreis statt des Vollkreises."""
    text = "M = (5, 4)\nk = Kreis(M, 2) | arcs\nS, T = Schneide(k, Gerade((1, 4), (9, 4)))"
    drawn = svg(text)
    assert drawn.count("grid-arc") == 2
    assert "<circle class='grid-circle" not in drawn
    assert "<circle class='grid-circle" in svg("M = (5, 4)\nk = Kreis(M, 2) | arcs")


def test_dashed_circle_and_marks():
    """`line=dashed` wirkt auch bei Kreisen; `marks=2` setzt zwei Striche bzw. zwei Bögen."""
    drawn = svg("M = (5, 4)\nKreis(M, 2) | line=dashed\nStrecke((1, 1), (4, 1)) | marks=2\nWinkel((3, 6), (1, 6), (1, 8)) | marks=2")
    assert "<g class='grid-dashed'><circle" in drawn
    assert drawn.count("grid-mark") == 2
    assert drawn.count("class='grid-angle ") == 2


def test_broken_construction_renders_what_works_and_never_raises():
    """Fehlerhafte Zeilen zeichnen nichts, der Rest erscheint; kein Text ergibt nichts."""
    assert labels("A = (1, 1)\nk = Kreis(A\nB = (2, 2)") == ["A", "B"]
    assert svg(["keine", "Zeilen"]) == ""


def test_yaml_literal_block_reaches_the_renderer():
    """Im echten Block steht die Konstruktion als YAML-Literal (`construction: |`)."""
    payload = yaml.safe_load("construction: |\n  A = (1, 1)\n  B = (3, 1)\n")
    assert labels(payload["construction"]) == ["A", "B"]


def test_existing_sections_and_construction_mix_in_document_order():
    """Konstruktion und Handeinträge in einem Block; Reihenfolge wie im YAML."""
    options = OPTIONS
    payload = yaml.safe_load("points:\n  - {x: 1, y: 1, label: P}\nconstruction: |\n  Q = (2, 2)\n")
    scene, _ = layout_geometry_scene(options, payload, resolve_geometry_frame(options), False)
    assert [spec.text for spec in scene.labels] == ["P", "Q"]


def diagnostics(block):
    """`(code, message)` der Geometry-Meldungen eines Dokuments mit genau diesem Block."""
    from blattwerk.core.blatt_validator import inspect_markdown_text

    text = f"---\ndocument_type: worksheet\nTitel: T\nFach: F\nThema: T\n---\n\n{block}\n"
    return [(d.code, d.message) for d in inspect_markdown_text(text, document_type="worksheet").diagnostics
            if d.code.startswith(("GK", "AN059", "OP001"))]


def test_validator_reports_construction_issues_with_block_lines():
    """Meldungen tragen die Zeile im Block (unter `construction: |`), Folgezeilen schweigen."""
    found = diagnostics(":::geometry width=10 height=6\npoints: []\nconstruction: |\n  A = (1, 1)\n  k = Kreis(A\n  M = Mittelpunkt(k)\n  g = Geradee(A, (2, 2))\n:::")
    assert [code for code, _ in found] == ["GK001", "GK002"]
    assert "Zeile 4 im Block" in found[0][1]
    assert "Zeile 6 im Block" in found[1][1] and "Gerade" in found[1][1]


def test_validator_points_outside_and_unequal_steps():
    """`GK010` für Punkte außerhalb der Fläche, `GK011` bei ungleichen Schritten mit Kreisen."""
    found = diagnostics(":::geometry width=10 height=6\nconstruction: |\n  P = (30, 2)\n  Q = (40, 2) | hidden\n:::")
    assert [code for code, _ in found] == ["GK010"]
    found = diagnostics(":::geometry width=10 height=6 axis=true origin=5,3 step_x=1 step_y=2\nconstruction: |\n  Kreis((0, 0), 1)\n:::")
    assert [code for code, _ in found] == ["GK011"]


def test_validator_unknown_section_and_non_text_construction():
    """Tippfehler in der Sektion (`AN059`); eine Liste statt Text ist `GK001`; `unit` ist bekannt."""
    found = diagnostics(":::geometry unit=cm\nconstructoin: |\n  A = (1, 1)\n:::")
    assert [code for code, _ in found] == ["AN059"]
    found = diagnostics(":::geometry\nconstruction:\n  - A = (1, 1)\n:::")
    assert [code for code, _ in found] == ["GK001"]
