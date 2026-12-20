# SPDX-License-Identifier: GPL-3.0-or-later
"""Run a script inside an ISOLATED IngeTrazo, from its source: its own APPDATA / LOCALAPPDATA and its own SETTINGS (a .ini in
the scratch folder; the installed program keeps them in the registry, which APPDATA does not move: never use it here).

    INGETRAZO_SRC=<IngeTrazo source> FINDER_SAMPLE=<a COPY of the sample .igz> \\
        python launch.py <script.py> <scratch dir> [timeout seconds]

The Python needs IngeTrazo's requirements. FINDER_PLATFORM: Qt's platform ("offscreen"; "windows" for a real viewport).
FINDER_LANGUAGE: the interface's ("ca"). Prints the summary; exit code 0 when it says DONE."""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

START = """
import os, runpy, sys
from PySide6.QtCore import QSettings
ini = os.environ["FINDER_SETTINGS"]
QSettings.setDefaultFormat(QSettings.IniFormat)
for scope in (QSettings.UserScope, QSettings.SystemScope):
    QSettings.setPath(QSettings.IniFormat, scope, ini)
src = os.environ["INGETRAZO_SRC"]
sys.path.insert(0, src)
sys.argv = [os.path.join(src, "main.py"), "--new-window"]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def main() -> int:
    script, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 300.0
    source, repo = Path(os.environ["INGETRAZO_SRC"]).resolve(), Path(__file__).resolve().parents[2]
    iso, settings = scratch / "iso", scratch / "settings"
    shutil.rmtree(iso, ignore_errors=True)
    shutil.rmtree(settings, ignore_errors=True)
    plugins = iso / "Roaming" / "ingetrazo" / "plugins"
    plugins.mkdir(parents=True)
    (iso / "Local").mkdir()
    (settings / "IngeTrazo").mkdir(parents=True)
    (settings / "IngeTrazo" / "IngeTrazo.ini").write_text(
        f"[General]\nlanguage={os.environ.get('FINDER_LANGUAGE', 'ca')}\n"
        f"[bim_finder]\nterms={os.environ.get('NOTICE_ACCEPTED', '1')}\n", encoding="utf-8")
    shutil.copyfile(Path(__file__).with_name("probe_plugin.py"), plugins / "finder_probe.py")
    shutil.copytree(repo / "bim_finder", plugins / "bim_finder", ignore=shutil.ignore_patterns("__pycache__"))
    start = scratch / "start.py"
    start.write_text(START, encoding="utf-8")
    summary = scratch / "summary.txt"
    summary.unlink(missing_ok=True)                       # a stale DONE has misled before
    env = dict(os.environ, APPDATA=str(iso / "Roaming"), LOCALAPPDATA=str(iso / "Local"), INGETRAZO_SRC=str(source),
               INGETRAZO_TEXTURE_CACHE=str(iso / "Local" / "IngeTrazo" / "textures"), FINDER_SETTINGS=str(settings),
               QT_QPA_PLATFORM=os.environ.get("FINDER_PLATFORM", "offscreen"), PYTHONDONTWRITEBYTECODE="1",
               VISITA_PROBE_SCRIPT=str(script), VISITA_PROBE_SUMMARY=str(summary))
    env.update(ASSET_MANAGER_HOME=str(iso / "assets"), RENDER_STUDIO_HOME=str(iso / "render"))     # (APPDATA does not move them)
    env["PATH"] = os.pathsep.join(d for d in env.get("PATH", "").split(os.pathsep)
                                  if d and not (Path(d) / "libssl-3-x64.dll").is_file())       # (another OpenSSL crashes Qt)
    with open(scratch / "ingetrazo.log", "w") as log:
        proc = subprocess.Popen([sys.executable, str(start)], env=env, cwd=source, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL)
        try:
            t0 = time.time()
            while time.time() - t0 < timeout and not summary.exists() and proc.poll() is None:
                time.sleep(0.5)
            time.sleep(0.5)
        finally:
            if proc.poll() is None:
                proc.kill()                               # only the one we started
    text = summary.read_text(encoding="utf-8") if summary.exists() else "NO SUMMARY (timeout or crash); see ingetrazo.log"
    print(text)
    return 0 if text.startswith("DONE") else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
