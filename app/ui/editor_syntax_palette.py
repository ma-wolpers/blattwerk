"""Farbtabelle der Editor-Hervorhebung: einzige Quelle für Tag-Farben und Tag-Priorität.

Jeder Eintrag ist ``(tag, dunkel, hell)`` mit den `tag_configure`-Optionen für
das dunkle bzw. helle Theme. Beide Varianten setzen **dieselben** Optionsschlüssel,
damit ein Theme-Wechsel keine Farbe des vorigen Themes stehen lässt (`tag_configure`
setzt nur die übergebenen Optionen). Ein Wert mit `THEME_TOKEN_PREFIX` (z. B.
``"@accent_soft"``) wird beim Konfigurieren aus dem aktiven Theme (`ui_theme.get_theme`)
gelesen.

Die Reihenfolge ist die Tag-Priorität: `_configure_editor_syntax_tags` hebt die Tags
in dieser Folge an, spätere liegen oben. Darum stehen Flächen (Phasenbänder) vorn,
Kommentare als stärkste Vordergrundfarbe hinter allen anderen Vordergrund-Tags und
Fehler-, Blockpaar- und Suchmarkierungen ganz hinten. Die Auswahl (`sel`) hebt der
Mixin danach noch darüber.

Welche Tags es gibt, bestimmen die Span-Funktionen (`app/core/editor_highlight_spans.py`,
`app/core/worksheet_highlight.py`, `app/core/kurzentwurf_runtime/highlight.py`);
`tests/test_editor_syntax_palette.py` prüft, dass jeder dort erzeugte Tag hier steht.
"""

# line-limit: data-only

THEME_TOKEN_PREFIX = "@"

SYNTAX_TAG_STYLES: tuple[tuple[str, dict[str, str], dict[str, str]], ...] = (
    # Frontmatter und Blockdialekt
    ("syn_frontmatter_delim", {"foreground": "#4FC1FF"}, {"foreground": "#0b7285"}),
    ("syn_frontmatter_key", {"foreground": "#9CDCFE"}, {"foreground": "#1864ab"}),
    ("syn_block_fence", {"foreground": "#D7BA7D"}, {"foreground": "#b35c00"}),
    ("syn_block_type", {"foreground": "#C586C0"}, {"foreground": "#9c36b5"}),
    ("syn_option_key", {"foreground": "#4EC9B0"}, {"foreground": "#0b7285"}),
    ("syn_option_value", {"foreground": "#CE9178"}, {"foreground": "#8d6b00"}),
    ("syn_marker", {"foreground": "#F44747"}, {"foreground": "#c92a2a"}),
    ("syn_inline_style", {"foreground": "#DCDCAA"}, {"foreground": "#5f3dc4"}),
    ("syn_control", {"foreground": "#D7BA7D"}, {"foreground": "#b35c00"}),
    # Abschluss: Fehler, Blockpaar, Suche
    ("syn_block_close_error", {"background": "#5A1F2A", "foreground": "#FF9DA4"}, {"background": "#ffe2e2", "foreground": "#8b0000"}),
    ("syn_block_pair", {"background": "#2C3744"}, {"background": "@accent_soft"}),
    ("search_match", {"background": "#5C4A1E"}, {"background": "#fff3bf"}),
    ("search_match_current", {"background": "#B36B00", "foreground": "#1A1A1A"}, {"background": "#ffa94d", "foreground": "#1a1a1a"}),
)
