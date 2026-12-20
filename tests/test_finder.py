import ast
import io
import os
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from bim_finder import auth, place, service, texts
from bim_finder.service import Catalogue, Details, ServiceError
from fake_site import CUBE, IDS, Site

PACKAGE = Path(service.__file__).parent


def wait(qapp, until, seconds=20):
    end = time.monotonic() + seconds
    while not until():
        assert time.monotonic() < end, "timeout"
        qapp.processEvents()
        time.sleep(0.005)


# -- signing in ----------------------------------------------------------------------------------------------------------
def test_pkce_challenge_is_the_one_of_the_rfc():
    assert auth.challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk") == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_sign_in_and_forget():
    site = Site()
    session = auth.Session("me", site.post, site.browse)
    session.sign_in(10)
    assert session.token() == "T"
    session.forget()
    assert session.token() == ""


def test_an_answer_with_another_state_or_path_is_not_taken():
    def browse(_url):
        def go():
            for tail in ("/callback?code=BAD&state=other", "/else?code=BAD&state=x", "/callback?state=x",
                         "/callback?code=BAD&state=x&iss=https://evil.example"):
                with pytest.raises(urllib.error.HTTPError):
                    urllib.request.urlopen(f"http://127.0.0.1:{auth.PORT}{tail}", timeout=5)
            urllib.request.urlopen(f"http://127.0.0.1:{auth.PORT}/callback?code=GOOD&state=x", timeout=5).read()
        threading.Thread(target=go, daemon=True).start()
    assert auth.wait_for_code("x", lambda: browse(""), "ok", threading.Event(), 20) == "GOOD"


def test_sign_in_refused_cancelled_late_or_without_the_port():
    stop = threading.Event()
    with pytest.raises(auth.SignInError) as e:
        auth.wait_for_code("x", lambda: None, "ok", stop, 0.1)
    assert e.value.kind == "timeout"
    with pytest.raises(auth.SignInError) as e:
        auth.wait_for_code("x", stop.set, "ok", stop, 5)
    assert e.value.kind == "cancelled"

    def second():
        with pytest.raises(auth.SignInError) as inner:
            auth.wait_for_code("y", lambda: None, "ok", threading.Event(), 1)
        assert inner.value.kind == "port"
        stop.set()
    stop.clear()
    with pytest.raises(auth.SignInError):
        auth.wait_for_code("x", second, "ok", stop, 5)
    session = auth.Session("me", lambda *_: {"error": "invalid_client"}, Site().browse)
    with pytest.raises(auth.SignInError) as e:
        session.sign_in(10)
    assert e.value.kind == "refused" and "invalid_client" in str(e.value)


# -- the service ---------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("url, good", [
    ("https://api.bimobject.com/x", True), ("https://bim.com/", True), ("http://api.bimobject.com/x", False),
    ("https://bimobject.com.evil.example/", False), ("https://evilbimobject.com/", False),
    ("https://a@api.bimobject.com/", False), ("https://api.bimobject.com:8443/", False), ("file:///c:/x", False),
    ("https://[bad", False), ("", False)])
def test_only_their_addresses(url, good):
    assert service.allowed(url) is good


def test_the_token_goes_nowhere_else():
    with pytest.raises(ServiceError):
        service.fetch("https://www.bimobject.com/x", "T")
    request = urllib.request.Request("https://api.bimobject.com/x", headers={"Authorization": "Bearer T"})
    go = service._Redirects().redirect_request
    assert not go(request, None, 302, "", {}, "https://a.blob.core.windows.net/f").has_header("Authorization")
    assert go(request, None, 302, "", {}, "https://api.bimobject.com/y").has_header("Authorization")
    with pytest.raises(ServiceError):
        go(request, None, 302, "", {}, "https://evil.example/")


def test_search_filters_and_pages():
    site = Site()
    cat = Catalogue("T", "ca", site)
    types = cat.file_types()
    found = cat.search("washbasin & co", 1, types, choices=True)
    assert len(found.products) == 24 and found.total == 30 and found.more
    assert found.products[3].page == "https://www.bimobject.com/en/roca/product/wb3"
    assert [(c.name, c.depth) for c in found.categories] == [("Sanitary", 0), ("Washbasins", 1)]
    assert found.brands[0].count == 7
    assert len(cat.search("x", 2, types, "11", IDS[39]).products) == 6
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(site.asked[-1]).query)
    assert query["filter.category.id"] == ["11"] and query["filter.brand.id"] == [IDS[39]]


def test_details_put_the_best_file_first():
    d = Catalogue("T", "ca", Site()).details(IDS[0])
    assert [f.suffix for f in d.files] == [".skp", ".obj"] and d.others == ("Revit",)
    assert d.category == "Sanitary" and d.size == (600, 850, 450)
    with pytest.raises(ServiceError):
        Catalogue("T", "ca", Site()).details("../x")


@pytest.mark.parametrize("name, kind, suffix", [
    ("a.skp", "", ".skp"), ("a.zip", "SketchUp", ".skp"), ("Basin 60.5", "OBJ", ".obj"), ("a.rfa", "Revit", ""),
    ("a.max", "3ds Max", ""), ("a.ifc", "Ifc", ""), ("a.DWG", "AutoCAD", ".dwg"), ("", "Object", "")])
def test_formats(name, kind, suffix):
    assert service.suffix_of(name, kind) == suffix


def test_odd_answers_do_not_break():
    for body in (b"[]", b"no", b"null"):
        with pytest.raises(ServiceError):
            Catalogue("T", "en", lambda *_: body).search("x")
    odd = b'{"data":[null,{"id":1},{"id":"x","name":"n"}],"meta":null}'
    assert Catalogue("T", "en", lambda *_: odd).search("x").products == []
    assert Catalogue("T", "en", lambda *_: b'{"data":{"files":[3,{"id":null}],"width":"?"}}').details(IDS[0]) == Details()


# -- the files -----------------------------------------------------------------------------------------------------------
def zipped(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return b.getvalue()


def test_unpack(tmp_path):
    assert place.unpack(b"x", ".skp", tmp_path / "1").name == "model.skp"
    data = zipped({"a/b.obj": "v", "a/b.mtl": "m", "c.skp": "s", "d.rfa": "r"})
    assert place.unpack(data, ".obj", tmp_path / "2").name == "b.obj"
    assert (tmp_path / "2" / "a" / "b.mtl").is_file()
    assert place.unpack(data, ".zip", tmp_path / "3").name == "c.skp"
    for bad, kind in ((zipped({"d.rfa": "r"}), "format"), (b"PK\x03\x04junk", "format"),
                      (zipped({"../x.obj": "v"}), "unsafe")):
        with pytest.raises(place.ModelError) as e:
            place.unpack(bad, ".obj", tmp_path / "4")
        assert e.value.kind == kind
    assert not (tmp_path / "x.obj").exists()
    with pytest.raises(place.ModelError):
        place.unpack(b"x", ".rfa", tmp_path / "5")


def test_a_bomb_is_not_unpacked(tmp_path, monkeypatch):
    monkeypatch.setattr(place, "MAX_UNPACKED", 10)
    with pytest.raises(place.ModelError) as e:
        place.unpack(zipped({"a.obj": "v" * 50}), ".obj", tmp_path / "1")
    assert e.value.kind == "unsafe"


def test_unit_from_the_declared_size():
    assert place.unit(850, (600, 850, 450), 1.0) == 0.001
    assert place.unit(85, (600, 850, 450), 1.0) == 0.01
    assert place.unit(0.85, (600, 850, 450), 9) == 1.0
    assert place.unit(7, (600, 850, 450), 0.5) == 0.5 and place.unit(7, (), 0.5) == 0.5


def test_obj_in_millimetres_comes_at_its_size(qapp, tmp_path):
    path = tmp_path / "a.obj"
    path.write_text(CUBE)
    _igz, across, solid = place.build(path, place.prepare(path), (600, 850, 450))
    assert across == pytest.approx(0.85, abs=1e-4) and solid
    assert place.build(path, None)[1] == pytest.approx(8.5, rel=1e-3)      # (850 units, nothing declared: a guess)


def test_the_materials_get_a_name(qapp, tmp_path):
    from core.scene import Scene
    from formats import igz
    (tmp_path / "a.mtl").write_text("newmtl mat0\nKd .8 0 0\n")
    path = tmp_path / "a.obj"
    path.write_text("mtllib a.mtl\nusemtl mat0\n" + CUBE)
    scene = Scene()
    igz.load_into(scene, place.build(path, None, (), "Basin")[0])
    assert list(scene.materials) == ["Basin"]


def test_an_empty_file_is_said(qapp, tmp_path):
    path = tmp_path / "a.obj"
    path.write_text("# nothing\n")
    with pytest.raises(place.ModelError) as e:
        place.build(path, None)
    assert e.value.kind == "empty"


def test_skp_from_the_tests_of_ingetrazo(qapp, tmp_path):
    sample = Path(os.environ["INGETRAZO_SRC"]) / "tests" / "data" / "test_export.skp"
    path = place.unpack(sample.read_bytes(), ".skp", tmp_path / "1")
    target, across, solid = place.build(path, place.prepare(path))
    assert target.is_file() and across > 0 and solid


def test_ifc_class(qapp):
    from core.bim import IFC_CLASSES
    for said, category, want in (("IfcSanitaryTerminalType", "", "IfcSanitaryTerminal"), ("Furnishing Element", "", "IfcFurniture"),
                                 ("", "Lighting", "IfcLightFixture"), ("?", "Other", "IfcBuildingElementProxy")):
        got = place.ifc_class(Details(ifc=said, category=category))
        assert got == want and got in IFC_CLASSES


# -- the panel -----------------------------------------------------------------------------------------------------------
class App:
    key = "bim_finder"

    def __init__(self):
        from core.scene import Scene
        self.scene, self.placed = Scene(), []

    def import_igz(self, path):
        from core.insert import import_document_as_component
        from core.scene import Scene
        from formats import igz
        temp = Scene()
        igz.load_into(temp, path)
        group = import_document_as_component(self.scene, temp, path.stem)
        self.placed.append(group)
        return group


@pytest.fixture
def panel(qapp):
    from bim_finder.panel import FinderPanel
    site = Site((Path(os.environ["INGETRAZO_SRC"]) / "tests" / "data" / "test_export.skp").read_bytes())
    p = FinderPanel(App(), site, site.post, site.browse, persist=False)
    p.site = site
    yield p
    p.deleteLater()
    qapp.processEvents()


def found(panel, qapp):
    panel.client.setText("me")
    panel.field.setText("washbasin")
    panel.search()
    wait(qapp, lambda: panel.list.count() == 24 and not panel._searching)


def test_search_signs_in_by_itself_and_places_the_skp(panel, qapp):
    found(panel, qapp)
    panel.list.setCurrentRow(0)
    wait(qapp, lambda: panel.files.count() == 2)
    assert panel.files.currentText().startswith("SketchUp")
    panel.insert()
    wait(qapp, lambda: not panel._busy)
    group = panel.app.placed[0]
    assert group.name == "Washbasin 0" and group.ifc["class"] == "IfcSanitaryTerminal" and group.source is None
    assert group.layer == "Sanitary" and panel.app.scene.layer("Sanitary").folder == "BIM objects"
    assert place.origin_of(group, "bim_finder")["page"].endswith("/wb0")
    assert "Washbasin 0" in panel.message.text()


def test_a_double_click_before_the_files_are_known(panel, qapp):
    found(panel, qapp)
    panel.list.setCurrentRow(2)
    panel.insert()
    wait(qapp, lambda: panel.app.placed and not panel._busy)
    assert "0.85 m" in panel.message.text()


def test_more_and_filter(panel, qapp):
    found(panel, qapp)
    assert panel.more.isEnabled()
    panel.search_more()
    wait(qapp, lambda: panel.list.count() == 30)
    assert not panel.more.isEnabled()
    panel.category.setCurrentIndex(2)
    wait(qapp, lambda: not panel._searching)
    assert "filter.category.id=11" in next(u for u in reversed(panel.site.asked) if "page=" in u)


def test_an_object_with_nothing_to_read(panel, qapp):
    found(panel, qapp)
    panel.list.setCurrentRow(1)
    wait(qapp, lambda: "Revit" in panel.message.text())
    assert not panel.place.isEnabled()


def test_an_ended_session_is_said_and_asked_again(panel, qapp):
    found(panel, qapp)
    panel.site.fail = "signin"
    panel.search()
    wait(qapp, lambda: not panel._searching)
    assert not panel._signed_in() and "sign in again" in panel.message.text()
    panel.site.fail = ""
    found(panel, qapp)


def test_without_a_key_it_says_the_way(panel, qapp):
    panel.field.setText("x")
    panel.search()
    assert not panel.site.asked and "File…" in panel.message.text()


def test_a_file_downloaded_by_hand_needs_no_key(panel, qapp, tmp_path, monkeypatch):
    import tempfile
    (tmp_path / "temp").mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "temp"))
    kept, real = [], place.build
    monkeypatch.setattr(place, "build", lambda path, *a: (kept.extend(p.name for p in path.parent.iterdir()), real(path, *a))[1])
    source = tmp_path / "My basin.obj"
    source.write_text(CUBE)
    (tmp_path / "a.mtl").write_text("newmtl m\nKd 1 0 0\n")
    panel.insert_file(source)
    wait(qapp, lambda: not panel._busy)
    assert panel.app.placed[0].name == "My basin" and not panel.site.asked
    assert "a.mtl" in kept and not list((tmp_path / "temp").glob("bim-finder-*"))
    source.write_text("# nothing")
    panel.insert_file(source)
    wait(qapp, lambda: not panel._busy)
    assert "no geometry" in panel.message.text() and not list((tmp_path / "temp").glob("bim-finder-*"))


def test_fits_in_240_px(panel, qapp):
    found(panel, qapp)
    assert panel.minimumSizeHint().width() <= 240
    panel.resize(240, 700)
    panel.show()
    qapp.processEvents()
    for b in (panel.more, panel.web, panel.open, panel.place, panel.connect_button, panel.key_help):
        need = b.iconSize().width() + b.GAP + b.fontMetrics().horizontalAdvance(b.text()) + 8
        assert b.isVisible() and b.width() >= need * 0.85, b.text()      # (letters are wider off screen)


def test_every_word_is_translated():
    from bim_finder import panel as module
    from bim_finder.terms import NOTICE
    used = set(module.WHY.values()) | {NOTICE, module.HELP, module.KEY_HELP, "Brand", "Category", "File", "All brands",
                                       "Only the objects of this category", "Only the objects of this brand"}
    for path in PACKAGE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "tr"
                    and node.args and isinstance(node.args[0], ast.Constant)):
                used.add(node.args[0].value)
    assert used <= set(texts._TABLE), used - set(texts._TABLE)
    import re
    for english, others in texts._TABLE.items():
        for other in others:
            assert set(re.findall(r"\{\w+\}", english)) == set(re.findall(r"\{\w+\}", other)), english


def test_context_menu_only_opens_their_pages(panel):
    menu = SimpleNamespace(added=[], addAction=lambda *a: menu.added.append(a))
    for page, n in (("https://evil.example/", 0), ("https://www.bimobject.com/en/a/product/b", 1)):
        menu.added.clear()
        panel.context_menu(menu, [SimpleNamespace(ext={"bim_finder": {"name": "x", "page": page}})])
        assert len(menu.added) == n


def test_nothing_until_the_notice_is_accepted(qapp, panel, tmp_path):
    from PySide6.QtCore import QSettings
    from bim_finder import terms
    was = QSettings.defaultFormat()
    QSettings.setDefaultFormat(QSettings.IniFormat)               # (never the person's own settings)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "ini"))
    names = qapp.organizationName(), qapp.applicationName()
    qapp.setOrganizationName("test")
    qapp.setApplicationName("test")
    try:
        guard = terms.Guard(panel)
        guard.resize(240, 700)
        guard.show()
        assert guard.page.isVisible() and not panel.isVisible() and not terms.accepted()
        assert not guard.go.isEnabled()
        guard.accept()                                            # (not ticked)
        assert not terms.accepted()
        guard.agree.setChecked(True)
        guard.go.click()
        assert terms.accepted() and panel.isVisible() and not guard.page.isVisible()
        QSettings().setValue(terms.KEY, terms.VERSION - 1)         # the words have changed since
        assert not terms.accepted()
        guard.hide()
        panel.setParent(None)                                      # (the fixture keeps it)
    finally:
        qapp.setOrganizationName(names[0])
        qapp.setApplicationName(names[1])
        QSettings.setDefaultFormat(was)
