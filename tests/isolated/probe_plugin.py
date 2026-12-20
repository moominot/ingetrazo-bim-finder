# SPDX-License-Identifier: GPL-3.0-or-later
"""One-file test plugin for an ISOLATED IngeTrazo (see launch.py): when the window is up it runs the script named in
``VISITA_PROBE_SCRIPT`` with ``app`` (the extension handle) in scope and writes ``VISITA_PROBE_SUMMARY``."""
import os
import traceback

NAME = "Visita probe"


def setup(app):
    from PySide6.QtCore import QTimer

    def run():
        summary = os.environ["VISITA_PROBE_SUMMARY"]
        try:
            path = os.environ["VISITA_PROBE_SCRIPT"]
            ns = {"app": app, "__name__": "visita_probe_script", "__file__": path}
            exec(compile(open(path, encoding="utf-8").read(), path, "exec"), ns)
            text = "DONE\n" + str(ns.get("RESULT", ""))
        except BaseException:  # noqa: BLE001
            text = "ERROR\n" + traceback.format_exc()
        with open(summary, "w", encoding="utf-8") as f:
            f.write(text)

    QTimer.singleShot(int(os.environ.get("VISITA_PROBE_DELAY_MS", "4000")), run)
