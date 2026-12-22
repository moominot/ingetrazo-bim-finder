"""BIM Finder as a source of the Render Studio Library, or with a tab of its own when there is none."""
import sys
from types import ModuleType, SimpleNamespace

import pytest

import bim_finder
from bim_finder import library


class Source:
    own_panel = False


def fake_library(monkeypatch, **more):
    sources = ModuleType("asset_manager.sources")
    sources.Source, sources.shown, sources.taken = Source, [], []
    sources.register = sources.taken.append
    sources.show = lambda kind, key: sources.shown.append((kind, key))
    for name, value in more.items():
        setattr(sources, name, value)
    monkeypatch.setitem(sys.modules, "asset_manager.sources", sources)
    return sources


@pytest.fixture
def app(qapp, monkeypatch, tmp_path):
    monkeypatch.delitem(sys.modules, "asset_manager.sources", raising=False)
    from PySide6.QtCore import QSettings
    was = QSettings.defaultFormat()
    QSettings.setDefaultFormat(QSettings.IniFormat)               # (never the person's own settings)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "ini"))
    names = qapp.organizationName(), qapp.applicationName()
    qapp.setOrganizationName("test")
    qapp.setApplicationName("test")
    a = SimpleNamespace(key="bim_finder", panels=[], fronted=[], actions=[], menus=[], scene=None)
    a.add_panel = lambda title, widget, **_k: a.panels.append((title, widget)) or "dock"
    a.show_panel = a.fronted.append
    a.add_menu_action = lambda text, fn, tip=None: a.actions.append(fn)
    a.add_context_menu = a.menus.append
    a.icon = lambda *_a, **_k: None
    yield a
    qapp.setOrganizationName(names[0])
    qapp.setApplicationName(names[1])
    QSettings.setDefaultFormat(was)


def test_alone_it_has_its_tab(app):
    bim_finder.setup(app)
    assert len(app.panels) == 1 and app.panels[0][1].panel.header is not None
    app.actions[0]()
    assert app.fronted == ["dock"]


def test_with_the_library_it_is_one_of_its_sources(app, monkeypatch):
    sources = fake_library(monkeypatch)
    bim_finder.setup(app)
    assert app.panels == [] and len(sources.taken) == 1
    cls = sources.taken[0]
    assert (cls.key, cls.label, cls.kinds, cls.own_panel) == ("bim_finder", "BIMobject", ("models",), True)
    guard = cls().panel()
    assert guard is cls().panel()                                 # (always the same one)
    assert type(guard.panel).__name__ == "FinderPanel" and guard.panel.header is None
    app.actions[0]()
    assert sources.shown == [("models", "bim_finder")] and app.fronted == []
    guard.agree.setChecked(True)                                  # (its notice comes first here too)
    assert guard.page.isVisibleTo(guard)
    guard.accept()
    guard.resize(228, 600)
    guard.show()
    assert guard.panel.isVisible() and guard.panel.help.isVisible() and guard.minimumSizeHint().width() <= 228
    guard.hide()


@pytest.mark.parametrize("missing", [dict(show=None), dict(Source=object)])
def test_a_library_too_old_or_without_a_window(app, monkeypatch, missing):
    sources = fake_library(monkeypatch, **missing)
    bim_finder.setup(app)
    assert len(app.panels) == 1 and sources.taken == [] and library.find() is None
