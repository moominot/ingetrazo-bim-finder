# SPDX-License-Identifier: GPL-3.0-or-later
"""With the Render Studio Library: this panel is one of its sources («Where to look», Models), instead of a tab of its own.
Nothing here is needed without it, or with one too old to show the panel of a source."""
from __future__ import annotations

import sys

KIND, KEY, LABEL = "models", "bim_finder", "BIMobject"
LIBRARY = ("ingetrazo_plugin_asset_manager", "asset_manager")      # as IngeTrazo loads it, and as a test does


def find():
    """The Library's ``sources`` when its window is there and can show the panel of a source, else None."""
    for name in LIBRARY:
        sources = sys.modules.get(name + ".sources")
        if callable(getattr(sources, "show", None)) and hasattr(getattr(sources, "Source", None), "own_panel"):
            return sources
    return None


def join(sources, widget):
    """``widget`` becomes a source of the Library -> what brings it up."""

    class Mine(sources.Source):
        key, label, kinds, resolutions = KEY, LABEL, (KIND,), ()
        own_panel = True
        can_save = can_export = can_proxy = False

        def panel(self):
            return widget

    sources.register(Mine)
    return lambda: sources.show(KIND, KEY)
