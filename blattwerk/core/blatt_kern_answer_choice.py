"""Multiple-choice and cloze answer rendering helpers."""

from __future__ import annotations

import random
import re
from html import escape

from .answer_line_markers import _render_inline_markdown_fragment, render_answer_content_html_for_mode
from .blatt_kern_shared import (
    _new_markdown_converter,
    _normalize_keyword,
    _safe_int,
    convert_markdown_with_math,
)
from .cloze_gaps import find_cloze_gaps, split_cloze_distractors, visible_length
from .document_language import label as document_label, language_from_options
from .flag_values import FLAG_TRUE_TOKENS, flag_or
from .task_region_probes import answer_box_html
from .wordbank_position import normalize_wordbank_position, wrap_with_wordbank_position

def _normalize_choice_values(raw_value):
    """Normalisiert kommaseparierte oder pipe-separierte Antwortlisten."""
    if not raw_value:
        return []

    normalized = str(raw_value).replace("|", ",")
    values = [value.strip() for value in normalized.split(",") if value.strip()]
    return values

def _parse_multiple_choice_content(content):
    """Extrahiert eine oder mehrere Frage+Optionen-Gruppen aus dem Blockinhalt."""
    question_lines = []
    options = []
    groups = []

    for raw_line in (content or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        option_match = re.match(r"^[-*+]\s+(.*)$", line)
        if option_match:
            item = option_match.group(1).strip()
            checked_match = re.match(r"^\[(x|X)\]\s+(.*)$", item)
            unchecked_match = re.match(r"^\[\s*\]\s+(.*)$", item)

            if checked_match:
                options.append((checked_match.group(2).strip(), True))
            elif unchecked_match:
                options.append((unchecked_match.group(1).strip(), False))
            else:
                options.append((item, False))
            continue

        if options:
            groups.append(("\n".join(question_lines).strip(), options))
            question_lines = [line]
            options = []
            continue

        question_lines.append(line)

    trailing_question_text = "\n".join(question_lines).strip()
    if options:
        groups.append((trailing_question_text, options))

    return trailing_question_text, groups

def _parse_mc_inline_weights(options):
    """Parst optionale Inline-Breiten für Frage/Optionen (z. B. `2:3`)."""
    raw = options.get("widths")
    if not raw:
        return None

    normalized = str(raw).replace(":", " ").replace(",", " ")
    parts = [part.strip().lower() for part in normalized.split() if part.strip()]
    if len(parts) < 2:
        return None

    weights = []
    for part in parts[:2]:
        value = part[:-2] if part.endswith("fr") else part
        try:
            number = float(value)
        except ValueError:
            continue

        if number <= 0:
            continue
        weights.append(max(0.2, min(number, 50.0)))

    if len(weights) < 2:
        return None

    return weights[0], weights[1]

def _estimate_mc_inline_weights(question_text, choice_items):
    """Schätzt adaptive Inline-Gewichte für Frage/Optionen anhand des Platzbedarfs."""
    question_length = len((question_text or "").strip())
    options_total_length = sum(len((label or "").strip()) for label, _ in choice_items)
    options_count = len(choice_items)

    question_weight = 0.9 + (question_length / 34.0)
    options_weight = 1.0 + (options_total_length / 30.0) + (options_count * 0.18)

    question_weight = max(0.8, min(question_weight, 3.2))
    options_weight = max(1.0, min(options_weight, 5.2))
    return question_weight, options_weight

def _render_choice_fragment(text):
    """MC-Label/-Frage ohne `<p>` ueber den einen Fragment-Renderer (Rand-Leerraum weg)."""
    return _render_inline_markdown_fragment((text or "").strip()).strip()

TRUE_FALSE_MODE_TOKENS = FLAG_TRUE_TOKENS | {"tf", "richtigfalsch", "richtig_false"}
"""Werte von `tf=` (bzw. `true_false=`), die eine Auswahlaufgabe zur Richtig/Falsch-Tabelle machen."""


def is_true_false_mode(options) -> bool:
    """Ob `:::mc` als Richtig/Falsch-Tabelle erscheint (`tf=true`, `tf=richtigfalsch`, …).

    Einzige Auswertung für Renderer und Validator (`AN021`): Vorher hatten beide je eine
    eigene Wertemenge. ``true_false`` ist die ältere, gleichwertige Schreibweise der Option.

    Args:
        options: Blockoptionen; ``tf`` hat Vorrang vor ``true_false``.

    Example:
        >>> is_true_false_mode({"tf": "Ja"}), is_true_false_mode({"true_false": "tf"}), is_true_false_mode({})
        (True, True, False)
    """
    raw = (options or {}).get("tf") or (options or {}).get("true_false")
    return _normalize_keyword(raw, default="false") in TRUE_FALSE_MODE_TOKENS


def multiple_choice_groups(options, content):
    """Fragen eines `:::mc` mit ihren Kästchen, genau wie gedruckt: ``[(frage, [(beschriftung, richtig), ...]), ...]``.

    Einzige Stelle, die entscheidet, welches Kästchen richtig ist. Renderer, Klausur-
    prüfung (`KL015`) und Antwortmarken der Druckkarte lesen sie, damit „richtig“
    überall dasselbe heißt:

    - `tf=true`: je Aussagezeile eine Frage mit „richtig“/„falsch“; ``correct`` sagt,
      welches Feld richtig ist (Standard „richtig“).
    - sonst die `- [x]`-Listen des Inhalts, ohne sie ``options=``; fehlt beides,
      „richtig“ (richtig) und „falsch“. ``correct=1,3`` überschreibt die Markierung, aber
      nur bei genau einer Frage.

    Example:
        >>> multiple_choice_groups({"options": "A,B,C", "correct": "2"}, "")
        [('', [('A', False), ('B', True), ('C', False)])]
    """
    trailing_question_text, parsed_groups = _parse_multiple_choice_content(content)
    language = language_from_options(options)
    true_text, false_text = document_label("choice_true", language), document_label("choice_false", language)

    if is_true_false_mode(options):
        correct_raw = _normalize_keyword(options.get("correct"), default="true")
        is_true_correct = correct_raw not in {"false", "falsch", "0", "no", "off"}
        choice_items = [
            (true_text, is_true_correct),
            (false_text, not is_true_correct),
        ]
        tf_questions = [line.strip() for line in (content or "").splitlines() if line.strip()]
        return [(question_text, list(choice_items)) for question_text in tf_questions or [""]]

    if parsed_groups:
        rendered_groups = [(question_text, list(group_choices)) for question_text, group_choices in parsed_groups]
    else:
        configured_options = _normalize_choice_values(options.get("options"))
        choice_items = [(label, False) for label in configured_options]
        if not choice_items:
            choice_items = [(true_text, True), (false_text, False)]
        rendered_groups = [(trailing_question_text, choice_items)]

    correct_indexes = set()
    for value in _normalize_choice_values(options.get("correct")):
        try:
            correct_indexes.add(max(0, int(value) - 1))
        except ValueError:
            continue
    if correct_indexes and len(rendered_groups) == 1:
        question_text, group_choices = rendered_groups[0]
        rendered_groups[0] = (question_text, [(label, idx in correct_indexes) for idx, (label, _is_correct) in enumerate(group_choices)])
    return rendered_groups


def _render_multiple_choice_answer(options, content, include_solutions):
    """Rendert Multiple-Choice mit horizontalen Ankreuzfeldern (Fragen und Richtiges aus `multiple_choice_groups`)."""
    inline_mode = flag_or(options.get("inline"), default=False)
    explicit_inline_weights = _parse_mc_inline_weights(options)
    rendered_groups = multiple_choice_groups(options, content)

    group_html = []
    for group_index, (question_text, choice_items) in enumerate(rendered_groups):
        choice_html = []
        for option_index, (label, is_correct) in enumerate(choice_items):
            checked = include_solutions and is_correct
            option_classes = ["mc-option"]
            if include_solutions and is_correct:
                option_classes.append("is-correct")

            box_symbol = answer_box_html(options, "☑" if checked else "☐", group_index, option_index)
            label_html = _render_choice_fragment(label)
            choice_html.append(
                f"<div class='{' '.join(option_classes)}'><span class='mc-box'>{box_symbol}</span><span class='mc-label'>{label_html}</span></div>"
            )

        question_html = ""
        if question_text:
            question_html = f"<div class='mc-question'>{_render_choice_fragment(question_text)}</div>"

        has_question = bool((question_text or "").strip())
        group_classes = ["mc-group"]
        group_style = ""
        if inline_mode and has_question:
            group_classes.append("mc-inline")
            if explicit_inline_weights is not None:
                question_weight, options_weight = explicit_inline_weights
                group_classes.append("mc-inline-custom")
            else:
                question_weight, options_weight = _estimate_mc_inline_weights(question_text, choice_items)
            group_style = f" style='--mc-question-fr:{question_weight:.2f}; --mc-options-fr:{options_weight:.2f}'"

        group_html.append(
            f"<div class='{' '.join(group_classes)}'{group_style}>{question_html}<div class='mc-options'>{''.join(choice_html)}</div></div>"
        )

    container_classes = ["answer", "multiple-choice"]

    return (
        f"<div class='{' '.join(container_classes)}'>"
        f"{''.join(group_html)}"
        "</div>"
    )

def _normalize_word_position(value):
    """Normalisiert Position der Lösungswörter beim Lückentext.

    `"none"` (Standard) zeigt keine Wortbank. Jeder andere erkannte Wert
    schaltet die Wortbank ein und legt zugleich ihre Position fest --
    links/rechts kommen hier über das gemeinsame `wordbank_position`-Modul
    hinzu (vorher nur oben/unten). `"auto"` fällt bewusst auf `"below"`
    zurück, statt eine Breitenschätzung für fließenden Lückentext zu raten
    (anders als z. B. `crossword`s feste Rasterbreite, wo eine sinnvolle
    Breitenschätzung existiert).
    """
    normalized = _normalize_keyword(value, default="none")
    if normalized in {"none", "aus", "off", "no", "nein", ""}:
        return "none"
    resolved = normalize_wordbank_position(normalized, default="below")
    return "below" if resolved == "auto" else resolved

def _normalize_gap_mode(value):
    """Normalisiert Lückenlängenmodus auf approx/fixed."""
    normalized = _normalize_keyword(value, default="approx")
    if normalized in {"fixed", "equal", "same", "uniform", "gleich"}:
        return "fixed"
    return "approx"

def _shuffle_word_bank(words):
    """Mischt Lösungswörter und vermeidet die Originalreihenfolge, falls möglich.

    Die Mischung ergibt sich fest aus den Wörtern, wie bei Kreuzworträtsel und Wortgitter:
    Jede Aktualisierung zeigt dieselbe Reihenfolge, Vorschau und Export stimmen überein.
    Andere Wörter ergeben eine andere Mischung.
    """
    if len(words) <= 1:
        return list(words)

    original = list(words)
    shuffled = list(words)
    rng = random.Random(repr(original))

    for _ in range(8):
        rng.shuffle(shuffled)
        if shuffled != original:
            return shuffled

    return original[1:] + original[:1]

def _deduplicate_words_preserve_order(words):
    """Entfernt doppelte Wörter aus der Wortbank und behält die Reihenfolge bei."""
    unique_words = []
    seen_words = set()
    for word in words:
        if word in seen_words:
            continue
        seen_words.add(word)
        unique_words.append(word)
    return unique_words

def _render_cloze_answer(md, options, content, include_solutions):
    """Rendert Lückentext mit optionaler Wortbank und Lösungsausgabe.

    Zeilen `~ Wort` sind Wortbank-Ablenker (`cloze_gaps.split_cloze_distractors`): Sie
    fehlen im Text und erscheinen nur gemischt in der Wortbank des Arbeitsblatts.
    """
    content, distractor_words = split_cloze_distractors(content)
    matches = find_cloze_gaps(content)

    if not matches:
        return ""

    gap_mode = _normalize_gap_mode(options.get("gap"))
    word_position = _normalize_word_position(options.get("words"))
    words_multi = flag_or(options.get("words_multi"), default=True)
    fixed_gap_length = max(4, _safe_int(options.get("gap_length", 10), 10))
    gap_length_multiplier = 2

    templated_content = content
    replacements = []

    for idx, match in enumerate(matches):
        solution_word = match.group(1).strip()
        placeholder = f"@@CLOZE_{idx}@@"
        templated_content = templated_content.replace(match.group(0), placeholder, 1)

        if include_solutions:
            replacement_html = f"<span class='cloze-gap cloze-filled'>{escape(solution_word)}</span>"
        else:
            if gap_mode == "fixed":
                gap_length = fixed_gap_length * gap_length_multiplier
            else:
                gap_length = max(8, min(52, (visible_length(solution_word) + 2) * gap_length_multiplier))
            replacement_html = f"<span class='cloze-gap cloze-empty' style='--gap-ch:{gap_length}'></span>"

        replacements.append((placeholder, solution_word, replacement_html))

    cloze_html = convert_markdown_with_math(md, templated_content)
    for placeholder, _solution_word, replacement_html in replacements:
        cloze_html = cloze_html.replace(placeholder, replacement_html)

    word_bank_html = ""
    if not include_solutions and word_position != "none":
        word_bank_words = [solution_word for _placeholder, solution_word, _ in replacements] + distractor_words
        if not words_multi:
            word_bank_words = _deduplicate_words_preserve_order(word_bank_words)
        shuffled_words = _shuffle_word_bank(word_bank_words)
        chips = "".join(
            f"<span class='cloze-word'>{escape(solution_word)}</span>" for solution_word in shuffled_words
        )
        word_bank_html = f"<div class='cloze-wordbank'>{chips}</div>"

    body_html = wrap_with_wordbank_position(cloze_html, word_bank_html, word_position)

    return f"<div class='answer cloze-answer'>{body_html}</div>"

def _render_answer_solution_text(content, include_solutions=True):
    """Render answer text lines for worksheet or solution mode."""
    rendered_html = render_answer_content_html_for_mode(
        content,
        include_solutions=include_solutions,
        default_show="both",
        highlight_solution_segments=True,
    )
    if not rendered_html:
        return ""
    return f"<div class='answer-solution-text'>{rendered_html}</div>"
