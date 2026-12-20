# Runs INSIDE an isolated IngeTrazo (launch.py, with NOTICE_ACCEPTED=0), without the network: the notice comes up by itself, and
# the panel only after accepting it. Pictures of both.
import os
import time
from pathlib import Path

from PySide6.QtWidgets import QApplication, QDockWidget

out = Path(os.environ["VISITA_PROBE_SUMMARY"]).parent
lines = []
say = lambda *a: lines.append(" ".join(str(x) for x in a))


def rest(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.01)


guard = next(w for w in QApplication.allWidgets() if type(w).__name__ == "Guard")
dock = guard
while not isinstance(dock, QDockWidget):
    dock = dock.parentWidget()
rest(2)
guard.panel.app.window.resizeDocks([dock], [260], __import__("PySide6.QtCore").QtCore.Qt.Horizontal)
rest(1)
say("notice", guard.page.isVisible(), "| panel", guard.panel.isVisible(), "| width", guard.width(), "least", guard.minimumSizeHint().width())
dock.grab().save(str(out / "notice.png"))
assert guard.page.isVisible() and not guard.panel.isVisible() and not guard.go.isEnabled()
guard.agree.click()
guard.go.click()
rest(1)
say("accepted: notice", guard.page.isVisible(), "| panel", guard.panel.isVisible(), "| help in the header", guard.panel.header._header is not None)
dock.grab().save(str(out / "accepted.png"))
assert guard.panel.isVisible() and not guard.page.isVisible()
RESULT = "\n".join(lines)
