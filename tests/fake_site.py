"""BIMobject, made up, with the shapes of its published specification (search/openapi/v1.json). No network."""
import json
import re
import threading
import urllib.parse
import urllib.request

from bim_finder import auth, service
from bim_finder.service import ServiceError

IDS = [f"00000000-0000-4000-8000-{n:012d}" for n in range(40)]
CUBE = "mtllib a.mtl\n" + "".join(f"v {x} {y} {z}\n" for x in (0, 600) for y in (0, 450) for z in (0, 850)) + "".join(
    f"f {f}\n" for f in ("1 2 4 3", "5 7 8 6", "1 5 6 2", "3 4 8 7", "1 3 7 5", "2 6 8 4"))


def picture():
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QColor, QImage
    image = QImage(40, 30, QImage.Format_RGB32)
    image.fill(QColor(90, 140, 200))
    b = QBuffer()
    b.open(QIODevice.WriteOnly)
    image.save(b, "PNG")
    return bytes(b.data())


class Site:
    """Product 0 has ``files[0]`` (bytes) as a SketchUp, an OBJ and a Revit; product 1 only Revit; the rest an OBJ."""

    def __init__(self, skp=b"", total=30):
        self.skp, self.total, self.asked, self.fail = skp, total, [], ""

    def post(self, url, fields):
        assert url == auth.TOKEN
        assert auth.challenge(fields["code_verifier"]) == self.challenge and fields["redirect_uri"] == auth.REDIRECT
        assert "client_secret" not in fields
        return {"access_token": "T", "expires_in": 3600} if fields["code"] == "C" else {"error": "invalid_grant"}

    def browse(self, url):
        """The user signs in, at once, in another thread."""
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        self.challenge = query["code_challenge"]
        back = f"http://127.0.0.1:{auth.PORT}/callback?" + urllib.parse.urlencode({"code": "C", "state": query["state"]})
        threading.Thread(target=lambda: urllib.request.urlopen(back, timeout=10).read(), daemon=True).start()

    def __call__(self, url, token="", language="", most=0):
        self.asked.append(url)
        assert service.allowed(url)
        if self.fail:
            raise ServiceError(self.fail)
        if url.endswith(".png"):
            assert not token                     # the token is for the API alone
            return picture()
        assert token == "T"
        parts = urllib.parse.urlsplit(url)
        path, query = parts.path.removeprefix("/search/v1/products"), urllib.parse.parse_qs(parts.query)
        if path == "/filters/filetypes":
            rows = [(1, "Revit"), (2, "SketchUp"), ("3", "OBJ"), (4, "Ifc"), (5, "AutoCAD"), (6, "3ds Max")]
            return self._data([{"id": i, "name": n} for i, n in rows])
        if path == "/filters/categories":
            return self._data([{"id": 10, "name": "Sanitary", "numberOfProducts": self.total, "children": [
                {"id": 11, "name": "Washbasins", "numberOfProducts": 4, "children": []}]}])
        if path == "/filters/brands":
            return self._data([{"id": IDS[39], "name": "Roca <b>", "numberOfProducts": "7"}])
        if path == "":
            assert query["filter.fileType.id"] == ["2", "3", "5"]
            page, size = int(query["page"][0]), int(query["pageSize"][0])
            rows = [{"id": IDS[n], "name": f"Washbasin {n}", "permalink": f"wb{n}",
                     "imageUrl": "https://admincontent.bimobject.com/a.png",
                     "brand": {"id": IDS[39], "name": "Roca", "permalink": "roca"}}
                    for n in range((page - 1) * size, min(page * size, self.total))]
            return self._data(rows, {"page": page, "totalCount": self.total, "hasNextPage": page * size < self.total})
        n = IDS.index(re.match(r"/([0-9a-f-]+)", path)[1])
        if path.endswith("/binary"):
            return self.skp if path.split("/")[3] == IDS[20] else CUBE.encode()
        files = [(IDS[22], "basin.rfa", "Revit")]
        if n != 1:
            files.append((IDS[21], "basin.obj", "OBJ"))
        if n == 0:
            files.append((IDS[20], "basin.skp", "SketchUp"))
        return self._data({"id": IDS[n], "name": f"Washbasin {n}", "width": 600, "height": 850, "depth": "450",
                           "files": [{"id": i, "name": f, "fileType": {"id": 1, "name": k}} for i, f, k in files],
                           "ifc": {"id": 1, "name": "IfcSanitaryTerminalType"},
                           "classifications": {"bimObjectCategory": {"id": 11, "name": "Washbasins", "path": [
                               {"id": 10, "name": "Sanitary", "level": 1}, {"id": 11, "name": "Washbasins", "level": 2}]}}})

    @staticmethod
    def _data(data, meta=None):
        return json.dumps({"data": data, **({"meta": meta} if meta else {})}).encode()
