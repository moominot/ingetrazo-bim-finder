# Runs INSIDE an isolated IngeTrazo (launch.py), without the network: BIMobject is tests/fake_site.py. A search, a sign-in
# and two objects placed in a COPY of the sample drawing (FINDER_SAMPLE), with pictures of the window.
import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QVector3D
from PySide6.QtWidgets import QApplication

from core.group import placement_points

out = Path(os.environ["VISITA_PROBE_SUMMARY"]).parent
lines = []
say = lambda *a: lines.append(" ".join(str(x) for x in a))


def wait(until, seconds=60):
    end = time.monotonic() + seconds
    while not until():
        if time.monotonic() > end:
            raise TimeoutError(panel.message.text())
        QApplication.processEvents()
        time.sleep(0.01)


def rest(seconds):
    end = time.monotonic() + seconds
    wait(lambda: time.monotonic() > end)


panel = next(w for w in QApplication.allWidgets() if type(w).__name__ == "FinderPanel")
name = type(panel).__module__.rpartition(".")[0]                 # (IngeTrazo may load it under a name of its own)
for part in ("", ".auth", ".service", ".texts"):
    sys.modules["bim_finder" + part] = sys.modules[name + part]
sys.path.insert(0, os.environ["FINDER_TESTS"])
from fake_site import Site

site = Site(Path(os.environ["FINDER_SKP"]).read_bytes())
panel._get, panel._post = site, site.post
panel._browse.disconnect()
panel._browse.connect(site.browse, Qt.QueuedConnection)
window, view = panel.app.window, panel.app.viewport
window.resize(1500, 950)
say("sample opened:", window.open_path(Path(os.environ["FINDER_SAMPLE"])), "| groups", len(panel.app.scene.groups))
from PySide6.QtGui import QAction
next(a for a in window.findChildren(QAction) if a.text() in ("Cercador BIM…", "BIM Finder…")).trigger()
rest(1)
panel.field.setText("rentamans")
panel.search()
say("without a key:", panel.message.text())
panel.grab().save(str(out / "panel-no-key.png"))
panel.client.setText("client-de-prova")
panel.search()
wait(lambda: panel.list.count() == 24 and not panel._searching)
wait(lambda: panel.list.item(0).data(257) is not None)
say("found:", panel.message.text())
before = len(panel.app.scene.groups)
for n in (0, 2):
    panel.list.setCurrentRow(n)
    wait(lambda: panel.files.count() > 0)
    panel.insert()
    wait(lambda: not panel._busy)
    say("insert:", panel.files.currentText(), "->", panel.message.text(), "| tool", type(view.active_tool).__name__)
    view.active_tool.place_at(view, QVector3D(1.5 * n, 0, 0))
    g = panel.app.scene.groups[-1]
    p = placement_points(g)
    say(" ", g.name, "| size", [round(float(v), 3) for v in p.max(axis=0) - p.min(axis=0)], "| layer", g.layer, "| folder",
        panel.app.scene.layer(g.layer).folder, "|", g.ifc, "| source", g.source)
rest(1)
say("panel", panel.width(), "header buttons in the tray header", panel.header._header is not None)
panel.grab().save(str(out / "panel.png"))
window.grab().save(str(out / "window.png"))
from core.scene import Scene
from formats import igz
from formats.ifc import save_ifc
igz.save_scene(panel.app.scene, out / "saved-copy.igz")
again = Scene()
igz.load_into(again, out / "saved-copy.igz")
say("saved and read again:", [(g.name, g.layer, (g.ext or {}).get(panel.app.key)) for g in again.groups
                              if (g.ext or {}).get(panel.app.key)])
say("ifc objects", save_ifc(panel.app.scene, out / "probe.ifc"), "IFCSANITARYTERMINAL(" in (out / "probe.ifc").read_text())
for _ in range(2):
    view.history.undo()
say("groups", before, "-> after two undos", len(panel.app.scene.groups))
window.resizeDocks([panel.parentWidget()], [240], Qt.Horizontal)
rest(1)
say("narrow", panel.width())
panel.grab().save(str(out / "panel-narrow.png"))
RESULT = "\n".join(lines)
