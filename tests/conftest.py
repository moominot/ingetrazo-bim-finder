"""Tests of BIM Finder, without the network. From the repository:

    INGETRAZO_SRC=<IngeTrazo source> QT_QPA_PLATFORM=offscreen python -m pytest tests -q
"""
import os
import sys
from pathlib import Path

import pytest

collect_ignore = ["isolated"]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
if os.environ.get("INGETRAZO_SRC"):
    sys.path.insert(0, os.environ["INGETRAZO_SRC"])


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])
