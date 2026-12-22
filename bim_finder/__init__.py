# SPDX-License-Identifier: GPL-3.0-or-later
"""BIM Finder: search BIMobject's catalogue and place its objects in the drawing.

An unofficial extension for IngeTrazo (setup(app), docs/plugins.md). Not made, endorsed or supported by BIMobject AB. Nothing
of BIMobject's ships with it: each user signs in with their own account and key, and each file is fetched when asked for.

Install: copy the ``bim_finder`` folder into IngeTrazo's plugins folder (Extensions ▸ Open plugins folder) and restart.
"""
from __future__ import annotations

__version__ = "0.3.0"


def _language() -> str:
    from core.i18n import current_language
    return current_language()


def setup(app) -> None:
    from . import icons, texts
    texts.LANGUAGE = _language
    from .panel import FinderPanel
    from .terms import Guard, accepted
    from . import library
    sources = library.find()
    panel = FinderPanel(app, embedded=sources is not None)
    guard = Guard(panel)
    if sources is not None:                       # a source of the Library, without a tab of its own
        show = library.join(sources, guard)
    else:
        dock = app.add_panel(texts.tr("BIM Finder"), guard, **icons.panel_icon(app, "finder"))

        def show():
            app.show_panel(dock)
    app.add_menu_action(texts.tr("BIM Finder…"), show,
                        tip=texts.tr("Search BIMobject's catalogue and place its objects in the drawing."))
    app.add_context_menu(lambda menu, selection: panel.context_menu(menu, selection) if accepted() else None)
    if sources is None and not accepted():        # the first time the notice comes up by itself
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1500, show)
    if hasattr(app, "add_outliner_kind"):
        from .place import outliner_kind
        app.add_outliner_kind(lambda group: outliner_kind(group, app.key))
