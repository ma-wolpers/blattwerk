"""KZF-Abgleich der AI-Guardrails (`tools/ci/guardrails_docs_sync.py`), Code-Seite.

Der Abgleich liest Code und Schweregrad textuell aus `Diagnostic(code="KZF…",
severity="…")`. Ein Code, der nicht so dasteht (z. B. als Argument einer
Hilfsfunktion), muss laut auffallen statt still durchzurutschen -- so waren
`KZF154`/`KZF155` eine Zeit lang ungeprüft.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "ci"))

import guardrails_docs_sync  # noqa: E402
from guardrails_config import INTEGRATED_KURZENTWURF_RUNTIME_ROOT  # noqa: E402


def _extract(tmp_path, monkeypatch, source):
    """Führt die Extraktion auf einer einzigen synthetischen Runtime-Datei aus."""
    runtime = tmp_path / INTEGRATED_KURZENTWURF_RUNTIME_ROOT
    runtime.mkdir(parents=True)
    (runtime / "mod.py").write_text(source, encoding="utf-8")
    monkeypatch.setattr(guardrails_docs_sync, "ROOT", tmp_path)
    monkeypatch.setattr(guardrails_docs_sync, "_read", lambda rel: (tmp_path / rel).read_text(encoding="utf-8"))
    errors: list[str] = []
    return guardrails_docs_sync._extract_kzf_codes_from_runtime_source(errors), errors


def test_literal_code_and_severity_are_read(tmp_path, monkeypatch):
    codes, errors = _extract(tmp_path, monkeypatch, 'Diagnostic(\n    code="KZF001",\n    severity="error",\n)\n')
    assert codes == {"KZF001": "error"} and errors == []


def test_code_passed_to_a_helper_is_reported(tmp_path, monkeypatch):
    codes, errors = _extract(tmp_path, monkeypatch, 'def f():\n    return _warning(builder, "KZF154", "text")\n')
    assert codes == {}
    assert len(errors) == 1 and "mod.py:2: KZF154" in errors[0]


def test_opt_out_comment_allows_a_lookup(tmp_path, monkeypatch):
    source = 'if diagnostic.code == "KZF154":  # kzf-guard: nur Abfrage\n    pass\n'
    assert _extract(tmp_path, monkeypatch, source) == ({}, [])


def test_real_runtime_has_no_unpaired_codes():
    errors: list[str] = []
    assert guardrails_docs_sync._extract_kzf_codes_from_runtime_source(errors)
    assert errors == []
