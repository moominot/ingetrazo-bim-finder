# SPDX-License-Identifier: GPL-3.0-or-later
"""BIMobject's Search API v1, as its own specification describes it (https://api.bimobject.com/search/openapi/v1.json).
Pure Python (no Qt); every call blocks, so call it from a worker. One request per thing the user asks for: there is no bulk
download here, on purpose."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

API = "https://api.bimobject.com/search/v1/products"
SITE = "https://www.bimobject.com"
DEVELOPERS = "https://developer.bimobject.com"
OURS = ("bimobject.com", "bim.com")                      # the token only ever goes to the API's own host
STORAGE = (*OURS, "blob.core.windows.net")              # where a download may be sent on to
MAX_JSON, MAX_PICTURE, MAX_FILE = 8 << 20, 8 << 20, 300 << 20
TIMEOUT = 30
PAGE = 24

#: What IngeTrazo can read, best first: suffix -> words of BIMobject's names for that kind of file.
FORMATS = {".skp": ("sketchup",), ".glb": ("glb", "gltf"), ".dae": ("collada",), ".obj": ("obj",), ".stl": ("stl",),
           ".dxf": ("dxf",), ".dwg": ("autocad", "dwg")}
_UUID = re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


class ServiceError(Exception):
    """``kind``: "offline", "signin" (the token is not good any more), "forbidden", "missing", "busy", "http", "answer"."""

    def __init__(self, kind: str, detail: str = ""):
        super().__init__(detail or kind)
        self.kind = kind


@dataclass(frozen=True)
class File:
    id: str
    name: str
    suffix: str                                          # one of FORMATS
    kind: str = ""                                       # BIMobject's name for the format
    about: str = ""


@dataclass(frozen=True)
class Product:
    id: str
    name: str
    brand: str = ""
    image: str = ""
    page: str = ""


@dataclass(frozen=True)
class Details:
    files: tuple[File, ...] = ()
    others: tuple[str, ...] = ()                         # formats there are that IngeTrazo cannot read
    ifc: str = ""
    category: str = ""
    size: tuple[float, ...] = ()                         # width, height, depth as BIMobject gives them


@dataclass(frozen=True)
class Choice:
    """A line of a filter: a category or a brand, with how many products it has."""
    id: str
    name: str
    count: int
    depth: int = 0


@dataclass
class Found:
    products: list[Product]
    total: int
    more: bool
    categories: list[Choice] = field(default_factory=list)
    brands: list[Choice] = field(default_factory=list)


def allowed(url: str, hosts=OURS) -> bool:
    try:
        parts = urllib.parse.urlsplit(url or "")
        host, port = (parts.hostname or "").lower(), parts.port
    except ValueError:
        return False
    return (parts.scheme == "https" and port in (None, 443) and not parts.username
            and any(host == h or host.endswith("." + h) for h in hosts))


class _Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl, STORAGE):
            raise ServiceError("answer", "redirected elsewhere")
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urllib.parse.urlsplit(newurl).hostname != urllib.parse.urlsplit(req.full_url).hostname:
            new.remove_header("Authorization")           # (urllib would carry it along)
        return new


def _ask(request: urllib.request.Request, most: int) -> bytes:
    from core.tls import https_context
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=https_context()), _Redirects())
    try:
        with opener.open(request, timeout=TIMEOUT) as answer:
            data = answer.read(most + 1)
    except urllib.error.HTTPError as exc:
        kind = {401: "signin", 403: "forbidden", 404: "missing", 429: "busy"}.get(exc.code, "http")
        raise ServiceError(kind, str(exc.code)) from exc
    except OSError as exc:                               # URLError, timeouts, certificates
        raise ServiceError("offline", str(getattr(exc, "reason", exc))) from exc
    if len(data) > most:
        raise ServiceError("answer", "too large")
    return data


def _headers() -> dict:
    from core.version import USER_AGENT
    return {"User-Agent": USER_AGENT}


def fetch(url: str, token: str = "", language: str = "", most: int = MAX_JSON) -> bytes:
    if not allowed(url):
        raise ServiceError("answer", "unexpected address")
    headers = _headers()
    if token:
        if urllib.parse.urlsplit(url).hostname != "api.bimobject.com":
            raise ServiceError("answer", "unexpected address")
        headers["Authorization"] = "Bearer " + token
    if language:
        headers["Accept-Language"] = language
    return _ask(urllib.request.Request(url, headers=headers), most)


def post_form(url: str, fields: dict) -> dict:
    """For the token. A refusal comes back as its {"error": …}."""
    if not allowed(url):
        raise ServiceError("answer", "unexpected address")
    request = urllib.request.Request(url, urllib.parse.urlencode(fields).encode(), _headers())
    try:
        return _object(_ask(request, MAX_JSON))
    except ServiceError as exc:
        cause = exc.__cause__
        if isinstance(cause, urllib.error.HTTPError) and cause.code in (400, 401):
            try:
                return _object(cause.read(65536))
            except (ServiceError, OSError):
                pass
        raise


def _object(data: bytes) -> dict:
    try:
        value = json.loads(data)
    except ValueError as exc:
        raise ServiceError("answer", "not JSON") from exc
    if not isinstance(value, dict):
        raise ServiceError("answer", "not an object")
    return value


def _text(value) -> str:
    return " ".join(str(value).split()) if isinstance(value, (str, int, float)) else ""


def _int(value) -> int:
    try:
        return int(value)                                # (the specification allows a number written as a text)
    except (TypeError, ValueError):
        return 0


def _part(row, key: str) -> dict:
    value = row.get(key) if isinstance(row, dict) else None
    return value if isinstance(value, dict) else {}


def _rows(value) -> list[dict]:
    return [r for r in value if isinstance(r, dict)] if isinstance(value, list) else []


def suffix_of(name: str, kind: str) -> str:
    """Which of FORMATS a file is, "" when none: by its name, or by BIMobject's word for it (a .zip says nothing)."""
    end = re.search(r"\.[A-Za-z][A-Za-z0-9]{1,4}$", name.strip())
    end = end[0].lower() if end else ""
    if end in FORMATS:
        return end
    words = set(re.findall(r"[a-z0-9]+", kind.lower()))
    return next((s for s, names in FORMATS.items() if words & set(names)), "")


def page_of(brand: str, product: str) -> str:
    if allowed(product):
        return product
    if not brand or not product or "/" in brand + product:
        return ""
    return f"{SITE}/en/{urllib.parse.quote(brand, safe='')}/product/{urllib.parse.quote(product, safe='')}"


def search_page(text: str) -> str:
    """The same search at the web site, where no key is needed."""
    return f"{SITE}/en/search?" + urllib.parse.urlencode({"fullText": text, "sort": "trending", "page": 1})


class Catalogue:
    def __init__(self, token: str, language: str = "en", get=fetch):
        self._token, self._language, self._get = token, language, get

    def _json(self, path: str, query=()) -> dict:
        url = API + path + ("?" + urllib.parse.urlencode(list(query)) if query else "")
        return _object(self._get(url, self._token, self._language, MAX_JSON))

    def file_types(self) -> list[str]:
        """BIMobject's numbers for the kinds of file IngeTrazo can read."""
        rows = _rows(self._json("/filters/filetypes").get("data"))
        return [_text(r.get("id")) for r in rows if suffix_of("", _text(r.get("name"))) and _text(r.get("id"))]

    def search(self, text: str, page: int = 1, types=(), category: str = "", brand: str = "",
               choices: bool = False) -> Found:
        """``choices``: also the categories and the brands there are in the whole answer."""
        about = [("filter.fullText", text)] + [("filter.fileType.id", t) for t in types]
        narrow = about + ([("filter.category.id", category)] if category else []) + (
            [("filter.brand.id", brand)] if brand else [])
        got = self._json("", [("page", page), ("pageSize", PAGE), *narrow])
        products, seen = [], set()
        for row in _rows(got.get("data")):
            ident, name, maker = _text(row.get("id")), _text(row.get("name")), _part(row, "brand")
            if not _UUID.fullmatch(ident) or not name or ident in seen:
                continue
            seen.add(ident)
            image = _text(row.get("imageUrl"))
            products.append(Product(ident, name, _text(maker.get("name")), image if allowed(image) else "",
                                    page_of(_text(maker.get("permalink")), _text(row.get("permalink")))))
        meta = _part(got, "meta")
        found = Found(products, _int(meta.get("totalCount")) or len(products), meta.get("hasNextPage") is True)
        if choices:
            found.categories = self._tree(_rows(self._json("/filters/categories", about).get("data")))
            found.brands = sorted((Choice(_text(r.get("id")), _text(r.get("name")), _int(r.get("numberOfProducts")))
                                   for r in _rows(self._json("/filters/brands", about).get("data"))
                                   if r.get("id") and r.get("name")), key=lambda c: c.name.casefold())
        return found

    def _tree(self, rows, depth: int = 0) -> list[Choice]:
        out = []
        for row in rows:
            if row.get("id") is not None and row.get("name") and _int(row.get("numberOfProducts")):
                out.append(Choice(_text(row["id"]), _text(row["name"]), _int(row["numberOfProducts"]), depth))
                if depth < 1:                            # two levels are enough for a list in a narrow panel
                    out += self._tree(_rows(row.get("children")), depth + 1)
        return out

    def details(self, product: str) -> Details:
        data = _part(self._json("/" + self._id(product)), "data")
        files, others = [], []
        for row in _rows(data.get("files")):
            ident, name, kind = _text(row.get("id")), _text(row.get("name")), _text(_part(row, "fileType").get("name"))
            suffix = suffix_of(name, kind)
            if suffix and _UUID.fullmatch(ident):
                files.append(File(ident, name or kind, suffix, kind, _text(row.get("description"))))
            elif kind and kind not in others:
                others.append(kind)
        order = list(FORMATS)
        files.sort(key=lambda f: order.index(f.suffix))  # (stable: the maker's order within a format)
        mine = _part(_part(data, "classifications"), "bimObjectCategory")
        path = [_text(p.get("name")) for p in _rows(mine.get("path")) if p.get("name")]
        size = []
        for key in ("width", "height", "depth"):
            try:
                size.append(float(data.get(key) or 0))
            except (TypeError, ValueError):
                size.append(0.0)
        return Details(tuple(files), tuple(others), _text(_part(data, "ifc").get("name")),
                       path[0] if path else _text(mine.get("name")), tuple(size) if max(size) > 0 else ())

    @staticmethod
    def _id(value: str) -> str:
        if not _UUID.fullmatch(value):
            raise ServiceError("answer", "bad id")
        return value

    def download(self, product: str, file: File) -> bytes:
        data = self._get(f"{API}/{self._id(product)}/files/{self._id(file.id)}/binary", self._token, self._language,
                         MAX_FILE)
        if not data:
            raise ServiceError("answer", "empty file")
        return data

    def picture(self, product: Product) -> bytes:
        return self._get(product.image, "", "", MAX_PICTURE)
