"""Façade module preserving public GUI imports."""

from __future__ import annotations

from .blatt_ui_base import BlattwerkAppBase
from .blatt_ui_block_insert_menu import BlattwerkAppBlockInsertMenuMixin
from .blatt_ui_build import BlattwerkAppBuildMixin
from .blatt_ui_editor import BlattwerkAppEditorMixin
from .blatt_ui_editor_diagnostics import BlattwerkAppEditorDiagnosticsMixin
from .blatt_ui_editor_diagnostics_ack import BlattwerkAppEditorDiagnosticsAckMixin
from .blatt_ui_editor_completion_context import BlattwerkAppEditorCompletionContextMixin
from .blatt_ui_editor_completion_points import BlattwerkAppEditorCompletionPointsMixin
from .blatt_ui_editor_completion_popup import BlattwerkAppEditorCompletionPopupMixin
from .blatt_ui_editor_completion_ranking import BlattwerkAppEditorCompletionRankingMixin
from .blatt_ui_editor_search import BlattwerkAppEditorSearchMixin
from .blatt_ui_export import BlattwerkAppExportMixin
from .blatt_ui_external_open import BlattwerkAppExternalOpenMixin
from .blatt_ui_export_multi import BlattwerkAppExportMultiMixin
from .blatt_ui_editor_panels import BlattwerkEditorPanelsMixin
from .blatt_ui_exam_overview import BlattwerkExamOverviewMixin
from .blatt_ui_migration_bar import BlattwerkMigrationBarMixin
from .blatt_ui_help_docs import BlattwerkAppHelpDocsMixin
from .blatt_ui_help_preview import BlattwerkAppHelpPreviewMixin
from .blatt_ui_persistence import BlattwerkAppPersistenceMixin
from .blatt_ui_preview import BlattwerkAppPreviewMixin
from .blatt_ui_style import BlattwerkAppStyleMixin
from .blatt_ui_tab_strip import BlattwerkAppTabStripMixin


class BlattwerkApp(
    BlattwerkEditorPanelsMixin,
    BlattwerkExamOverviewMixin,
    BlattwerkMigrationBarMixin,
    BlattwerkAppExportMultiMixin,
    BlattwerkAppExportMixin,
    BlattwerkAppEditorCompletionRankingMixin,
    BlattwerkAppEditorCompletionPointsMixin,
    BlattwerkAppEditorCompletionContextMixin,
    BlattwerkAppEditorCompletionPopupMixin,
    BlattwerkAppEditorSearchMixin,
    BlattwerkAppEditorMixin,
    BlattwerkAppBlockInsertMenuMixin,
    BlattwerkAppEditorDiagnosticsMixin,
    BlattwerkAppEditorDiagnosticsAckMixin,
    BlattwerkAppPreviewMixin,
    BlattwerkAppHelpDocsMixin,
    BlattwerkAppHelpPreviewMixin,
    BlattwerkAppBuildMixin,
    BlattwerkAppTabStripMixin,
    BlattwerkAppExternalOpenMixin,
    BlattwerkAppPersistenceMixin,
    BlattwerkAppStyleMixin,
    BlattwerkAppBase,
):
    """Vorschau-zentrierte GUI für Blattwerk."""
