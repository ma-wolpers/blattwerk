"""Migration `.sbw` (ehemals Schilder) → `.mbw` (Material, `art: schilder`) über das Migrations-Framework."""

from blattwerk.core.migration.classify import STATUS_SAFE, classify, is_migration_source
from blattwerk.core.migration.plan import target_name
from blattwerk.core.migration.rewrite import rewrite_for_target
from blattwerk.core.migration.runner import execute_plan, undo_run
from blattwerk.core.material.validator import inspect_material_text

from migration_helpers import ScriptedResolver, make_tree, planned_run, store_with

SBW = "---\ndocument_type: schild\nTitel: Begriffe\npro_seite: 12\n---\nZweck\n---\nTreu\n"


def test_sbw_is_always_safe_material_regardless_of_content():
    for text in (SBW, "Nur Text ohne Frontmatter\n", "---\ndocument_type: worksheet\n---\nA\n"):
        result = classify("schilder.SBW", text)
        assert (result.status, result.target_type, result.signals) == (STATUS_SAFE, "material", ("S_SBW_PATH",))
    assert is_migration_source("x.sbw") and is_migration_source("x.md") and not is_migration_source("x.mbw")
    assert target_name("Karten.SBW", "material") == "Karten.mbw"


def test_rewrite_sets_marker_and_kind_and_keeps_everything_else():
    migrated = rewrite_for_target(SBW, "material")
    assert migrated == "---\nart: schilder\ndocument_type: material\nTitel: Begriffe\npro_seite: 12\n---\nZweck\n---\nTreu\n"
    assert inspect_material_text(migrated) == []
    assert rewrite_for_target("A\n", "material") == "---\ndocument_type: material\nart: schilder\n---\nA\n"
    already = "---\ndocument_type: schild\nart: schilder\n---\nA\n"
    assert rewrite_for_target(already, "material").count("art:") == 1


def test_batch_run_renames_sbw_updates_recent_files_and_undo_restores(tmp_path):
    root = make_tree(tmp_path, {"Mathe/karten.sbw": SBW, "notiz.md": "# Notiz\n"})
    plan, run_dir = planned_run(tmp_path, root)
    assert [(entry.source, entry.target, entry.target_type) for entry in plan.entries] == [
        ("Mathe/karten.sbw", "Mathe/karten.mbw", "material")
    ]
    store = store_with(root / "Mathe/karten.sbw")

    result = execute_plan(run_dir, store=store, resolver=ScriptedResolver())

    assert result.committed == ["Mathe/karten.sbw"] and not (root / "Mathe/karten.sbw").exists()
    assert "art: schilder" in (root / "Mathe/karten.mbw").read_text(encoding="utf-8")
    assert store.recent_files == [(root / "Mathe/karten.mbw").as_posix()]
    undo_run(run_dir, store=store, resolver=ScriptedResolver())
    assert (root / "Mathe/karten.sbw").read_text(encoding="utf-8") == SBW
    assert not (root / "Mathe/karten.mbw").exists()
