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

Welche Tags es gibt, bestimmen die Highlighter hinter `blattwerk/core/highlight_document.py`
(`highlight_inline.py`, `highlight_worksheet.py`, `kurzentwurf_runtime/highlight.py`);
`tests/test_editor_syntax_palette.py` prüft, dass jeder dort erzeugte Tag hier steht.
"""

# line-limit: data-only

THEME_TOKEN_PREFIX = "@"

SEARCH_TAGS = ("search_match", "search_match_current")
"""Tags der Suche; ihre Farben stehen hier, gesetzt und entfernt werden sie nur von der Suche."""

SYNTAX_TAG_STYLES: tuple[tuple[str, dict[str, str], dict[str, str]], ...] = (
    # Kurzentwurf: Phasenbänder (ganzzeilige, flache Tönung je `PhaseSpec.hashtag`)
    ("syn_ke_band_einstieg", {"background": "#1F3A2E"}, {"background": "#e6f4ea"}),
    ("syn_ke_band_erarbeitung", {"background": "#1E2F45"}, {"background": "#e7f0fb"}),
    ("syn_ke_band_sicherung", {"background": "#3A2E1A"}, {"background": "#fdf1dc"}),
    ("syn_ke_band_vertiefung", {"background": "#33223F"}, {"background": "#f1e8fa"}),
    ("syn_ke_band_hausaufgabe", {"background": "#2E2E2E"}, {"background": "#eeeeee"}),
    ("syn_ke_band_reserve", {"background": "#24352F"}, {"background": "#e5f2f0"}),
    # Kurzentwurf: Inhalt je Spalte (`LineMarkerSpec.target_field`), dezent
    ("syn_ke_col_schritte", {"foreground": "#D4D4D4"}, {"foreground": "#212529"}),
    ("syn_ke_col_aktivitaeten", {"foreground": "#B5CEA8"}, {"foreground": "#2b5d34"}),
    ("syn_ke_col_antizipiert", {"foreground": "#D2B0E0"}, {"foreground": "#6a3d8f"}),
    ("syn_ke_col_umgebung", {"foreground": "#9CC4E4"}, {"foreground": "#1d4f7a"}),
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
    # Kurzentwurf: Struktur, Marker je Token (`LineMarkerSpec.token`), Sozialformen, Anmerkung
    ("syn_ke_phase", {"foreground": "#FFD866"}, {"foreground": "#8a5a00"}),
    ("syn_ke_sep", {"foreground": "#8B949E"}, {"foreground": "#868e96"}),
    ("syn_ke_m_S>", {"foreground": "#FF9E64"}, {"foreground": "#c2410c"}),
    ("syn_ke_m_A>", {"foreground": "#73C991"}, {"foreground": "#2f8132"}),
    ("syn_ke_m_s<", {"foreground": "#4EC9B0"}, {"foreground": "#0b7285"}),
    ("syn_ke_m_U>", {"foreground": "#569CD6"}, {"foreground": "#1864ab"}),
    ("syn_ke_m_ant<", {"foreground": "#C586C0"}, {"foreground": "#9c36b5"}),
    ("syn_ke_social_talk", {"foreground": "#F78C6C"}, {"foreground": "#d9480f"}),
    ("syn_ke_social_work", {"foreground": "#82AAFF"}, {"foreground": "#3b5bdb"}),
    ("syn_ke_note", {"foreground": "#8B949E"}, {"foreground": "#868e96"}),
    # Listenzeichen und harter Umbruch (dialektabhängig erkannt)
    ("syn_list", {"foreground": "#D7BA7D"}, {"foreground": "#b35c00"}),
    ("syn_hard_break", {"foreground": "#6A737D"}, {"foreground": "#adb5bd"}),
    # Inline-Ebene (alle Typen); Kommentar als stärkste Vordergrundfarbe zuletzt
    ("syn_markup_text", {"foreground": "#DCDCAA"}, {"foreground": "#7048e8"}),
    ("syn_operator", {"foreground": "#F97583"}, {"foreground": "#d6336c"}),
    ("syn_markup_delim", {"foreground": "#6A737D"}, {"foreground": "#adb5bd"}),
    ("syn_math", {"foreground": "#79C0FF"}, {"foreground": "#1971c2"}),
    ("syn_code", {"foreground": "#CE9178"}, {"foreground": "#a61e4d"}),
    ("syn_comment", {"foreground": "#6E7681"}, {"foreground": "#98a2ad"}),
    # Abschluss: Fehler, Blockpaar, Suche
    ("syn_ke_error", {"background": "#5A1F2A", "foreground": "#FF9DA4"}, {"background": "#ffe2e2", "foreground": "#8b0000"}),
    ("syn_block_close_error", {"background": "#5A1F2A", "foreground": "#FF9DA4"}, {"background": "#ffe2e2", "foreground": "#8b0000"}),
    ("syn_block_pair", {"background": "#2C3744"}, {"background": "@accent_soft"}),
    ("search_match", {"background": "#5C4A1E"}, {"background": "#fff3bf"}),
    ("search_match_current", {"background": "#B36B00", "foreground": "#1A1A1A"}, {"background": "#ffa94d", "foreground": "#1a1a1a"}),
)
