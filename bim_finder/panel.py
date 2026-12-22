# SPDX-License-Identifier: GPL-3.0-or-later
"""The tab: the account, a search, the products found, and the button that places the chosen one (or a file downloaded by hand
from the web site, which needs no key)."""
from __future__ import annotations

import html
import logging
import shutil
import tempfile
from pathlib import Path

from PySide6.QtCore import QRect, QSettings, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QImage, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QSizePolicy, QStyle, QStyledItemDelegate,
                               QStyleOptionViewItem, QToolButton, QVBoxLayout, QWidget)

from . import auth, icons, place, service, wheel_guard
from .header_tools import HeaderTools
from .service import Catalogue, Details, Product, ServiceError
from .texts import tr
from .ui import Card, CentredButton, flat_style
from .work import Workers

_log = logging.getLogger(__name__)
PRODUCT, PICTURE = Qt.UserRole, Qt.UserRole + 1
CLIENT_KEY = "bim_finder/client_id"


def _language() -> str:
    from . import texts
    return str(texts.LANGUAGE() or "en")[:2]


def _button(text: str, icon: str, tip: str, height: int, size: int) -> CentredButton:
    b = CentredButton()
    b.setText(text)
    b.setIcon(icons.icon(icon))
    b.setIconSize(QSize(size, size))
    b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    b.setToolTip(tip)
    b.setFixedHeight(height)
    b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    return b


def _slim(box: QComboBox) -> None:
    """As wide as the panel, never the other way round, however long its words."""
    box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    box.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    box.setMinimumWidth(80)


class _Row(QStyledItemDelegate):
    """Picture at the left; name (bold) and brand at the right."""
    SIDE, GAP = 60, 6

    def sizeHint(self, _option, _index) -> QSize:            # noqa: N802 (Qt)
        return QSize(120, self.SIDE + 2 * self.GAP)

    def paint(self, p, option, index) -> None:
        o = QStyleOptionViewItem(option)
        o.text = ""
        option.widget.style().drawControl(QStyle.CE_ItemViewItem, o, p, option.widget)
        product, picture = index.data(PRODUCT), index.data(PICTURE)
        box = QRect(option.rect.x() + self.GAP, option.rect.y() + self.GAP, self.SIDE, self.SIDE)
        p.save()
        p.fillRect(box, Qt.white)
        if picture is not None:
            size = picture.size().scaled(box.size(), Qt.KeepAspectRatio)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawPixmap(QRect(box.x() + (box.width() - size.width()) // 2, box.y() + (box.height() - size.height()) // 2,
                               size.width(), size.height()), picture)
        chosen = bool(option.state & QStyle.State_Selected)
        p.setPen(option.palette.color(QPalette.HighlightedText if chosen else QPalette.Text))
        x = box.right() + 10
        width = option.rect.right() - x - 6
        lines = [t for t in (product.name, product.brand) if t]
        step = option.fontMetrics.height() + 2
        y = option.rect.y() + (option.rect.height() - step * len(lines)) // 2
        for n, text in enumerate(lines):
            font = p.font()
            font.setBold(n == 0)
            p.setFont(font)
            p.drawText(QRect(x, y + n * step, width, step), Qt.AlignVCenter | Qt.AlignLeft,
                       p.fontMetrics().elidedText(text, Qt.ElideRight, width))
        p.restore()


class FinderPanel(QWidget):
    _browse = Signal(str)                         # (the sign-in waits in a worker; the browser is opened from here)

    def __init__(self, app, get=service.fetch, post=service.post_form, browse=None, persist: bool = True,
                 embedded: bool = False) -> None:
        """``embedded``: inside the Library's window, whose margins and header are not ours."""
        super().__init__()
        self.app, self._get, self._post, self._persist = app, get, post, persist
        self._browse.connect(browse or (lambda url: QDesktopServices.openUrl(QUrl(url))), Qt.QueuedConnection)
        self.workers = Workers(self)
        self._session: auth.Session | None = None
        self._types: list[str] | None = None      # BIMobject's numbers of the formats IngeTrazo reads
        self._details: dict[str, Details] = {}
        self._round = 0                           # each search has its number: late answers of another are dropped
        self._text, self._page, self._total, self._more = "", 0, 0, False
        self._signing = self._searching = self._busy = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(*(0, 2, 0, 0) if embedded else (6, 8, 6, 6))
        lay.setSpacing(8)
        self.help = QToolButton()
        self.help.setIcon(icons.icon("help"))
        self.help.setIconSize(QSize(18, 18))
        self.help.setAutoRaise(True)
        self.help.setToolTip(tr("What this is, and whose the objects are"))
        self.help.clicked.connect(lambda: QMessageBox.information(self, tr("BIM Finder"), tr(HELP)))
        self.header = None if embedded else HeaderTools(self, [self.help])
        if self.header is not None:
            lay.addWidget(self.header.own_row)

        top = QWidget()
        top.setStyleSheet(flat_style())
        row = QHBoxLayout(top)
        row.setContentsMargins(0, 0, 0, 0)
        self.field = QLineEdit()
        self.field.setPlaceholderText(tr("Object, brand…"))
        self.field.setToolTip(tr("What to look for at BIMobject, for instance «roca washbasin»"))
        self.field.returnPressed.connect(self.search)
        self.go = QToolButton()
        self.go.setIcon(icons.icon("search"))
        self.go.setIconSize(QSize(18, 18))
        self.go.setFixedSize(32, 28)
        self.go.setToolTip(tr("Search"))
        self.go.clicked.connect(self.search)
        row.addWidget(self.field, 1)
        row.addWidget(self.go)
        if embedded:
            row.addWidget(self.help)
        lay.addWidget(top)

        self.account = Card(tr("Account"), "account" if persist else "", icon="account", kind="column")
        self.client = QLineEdit(str(QSettings().value(CLIENT_KEY, "") or "") if persist else "")
        self.client.setPlaceholderText("Client ID")
        self.client.setToolTip(tr("The Client ID of your application at developer.bimobject.com"))
        self.client.textChanged.connect(self._client_changed)
        self.account.body_layout.addWidget(self.client)
        buttons = QWidget()
        buttons.setStyleSheet(flat_style())
        row = QHBoxLayout(buttons)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self.connect_button = _button("", "account", tr("Sign in to BIMobject in your browser"), 28, 18)
        self.connect_button.clicked.connect(self._toggle_session)
        self.key_help = _button(tr("The key…"), "help", tr("How to get a Client ID"), 28, 18)
        self.key_help.clicked.connect(self._show_key_help)
        row.addWidget(self.connect_button, 1)
        row.addWidget(self.key_help, 1)
        self.account.body_layout.addWidget(buttons)
        lay.addWidget(self.account)

        self.narrow = Card(tr("Filter"), "filter" if persist else "", icon="filter", kind="column")
        self.category, self.brand = QComboBox(), QComboBox()
        for box, tip in ((self.category, "Only the objects of this category"), (self.brand, "Only the objects of this brand")):
            _slim(box)
            box.setToolTip(tr(tip))
            box.currentIndexChanged.connect(self._filter_changed)
            self.narrow.body_layout.addWidget(box)
        lay.addWidget(self.narrow)

        self.list = QListWidget()
        self.list.setItemDelegate(_Row(self.list))
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setMinimumSize(120, 140)
        self.list.currentItemChanged.connect(lambda *_: self._chosen_changed())
        self.list.itemDoubleClicked.connect(lambda *_: self.insert())
        lay.addWidget(self.list, 1)
        self._look = QTimer(self)                 # (going down the list with the arrows asks for the last one only)
        self._look.setSingleShot(True)
        self._look.setInterval(300)
        self._look.timeout.connect(self._ask_details)

        self.files = QComboBox()
        _slim(self.files)
        self.files.setToolTip(tr("The file to insert: those of this object that IngeTrazo can read, the best first"))
        lay.addWidget(self.files)

        foot = QWidget()
        foot.setStyleSheet(flat_style())
        col = QVBoxLayout(foot)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(6)
        self.more = _button(tr("More"), "more", tr("Look for more objects"), 28, 18)
        self.more.clicked.connect(self.search_more)
        self.web = _button(tr("Web"), "web", tr("Open the object at bimobject.com, or the search if none is chosen"), 28, 18)
        self.web.clicked.connect(self._open_web)
        self.open = _button(tr("File…"), "file", tr("Insert a file already downloaded from bimobject.com (no key needed)"),
                            42, 22)
        self.open.clicked.connect(self._choose_file)
        self.place = _button(tr("Insert"), "insert", tr("Download the file and place it with a click (or double-click the "
                                                        "object)"), 42, 22)
        self.place.clicked.connect(self.insert)
        for pair in ((self.more, self.web), (self.open, self.place)):
            row = QHBoxLayout()
            row.setSpacing(6)
            for button in pair:
                row.addWidget(button, 1)
            col.addLayout(row)
        lay.addWidget(foot)

        self.message = QLabel()
        self.message.setTextFormat(Qt.PlainText)  # (names written by anybody)
        self.message.setWordWrap(True)
        self.message.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        lay.addWidget(self.message)
        self._say(tr("Unofficial extension. The objects belong to their makers."))
        self._fill(self.category, [], "All categories")
        self._fill(self.brand, [], "All brands")
        self._refresh()
        wheel_guard.watch(self)

    # -- state ----------------------------------------------------------------------------------
    def _say(self, text: str) -> None:
        self.message.setText(text)

    def _chosen(self) -> Product | None:
        item = self.list.currentItem()
        return item.data(PRODUCT) if item is not None else None

    def _signed_in(self) -> bool:
        return self._session is not None and self._session.signed_in()

    def _refresh(self) -> None:
        self.connect_button.setText(tr("Cancel") if self._signing else tr("Sign out") if self._signed_in() else tr("Sign in"))
        self.connect_button.setEnabled(bool(self.client.text().strip()))
        self.client.setEnabled(not self._signing)
        self.more.setEnabled(self._more and not self._searching)
        self.files.setEnabled(self.files.count() > 0)
        self.place.setEnabled(self.files.count() > 0 and not self._busy)
        self.open.setEnabled(not self._busy)
        for box in (self.category, self.brand):
            box.setEnabled(box.count() > 1)

    def _catalogue(self) -> Catalogue:
        return Catalogue(self._session.token() if self._session else "", _language(), self._get)

    # -- the account ------------------------------------------------------------------------------
    def _client_changed(self, text: str) -> None:
        if self._persist:
            QSettings().setValue(CLIENT_KEY, text.strip())
        self._session = None                      # (it was another application's)
        self._types = None
        self._refresh()

    def _toggle_session(self) -> None:
        if self._signing:
            self._session.cancelled.set()
        elif self._signed_in():
            self._session.forget()
            self._say(tr("Signed out of this extension. Your browser may still be signed in to BIMobject."))
            self._refresh()
        else:
            self._sign_in(lambda: self._say(tr("Signed in. You can search now.")))

    def _sign_in(self, then) -> None:
        if self._signing:
            return
        session = self._session = auth.Session(self.client.text().strip(), self._post, self._browse.emit,
                                               tr("Done: you can close this page and go back to IngeTrazo."))
        self._signing = True
        self._say(tr("Sign in to BIMobject in the browser window that has opened…"))
        self._refresh()

        def done(_none) -> None:
            self._signing = False
            self._refresh()
            then()

        def failed(exc: Exception) -> None:
            self._signing = False
            self._say(self._why(exc))
            self._refresh()

        self.workers.run(session.sign_in, done, failed, urgent=True)

    def _show_key_help(self) -> None:
        box = QMessageBox(QMessageBox.Information, tr("How to get a Client ID"),
                          tr(KEY_HELP).format(site=service.DEVELOPERS, redirect=html.escape(auth.REDIRECT)),
                          QMessageBox.Ok, self)
        box.setTextFormat(Qt.RichText)
        box.setTextInteractionFlags(Qt.TextBrowserInteraction)
        box.exec()

    # -- searching --------------------------------------------------------------------------------
    def search(self) -> None:
        text = self.field.text().strip()
        if not text:
            return
        if not self.client.text().strip():
            self.account.set_open(True)
            self._say(tr("Searching here needs a BIMobject key (see «The key…»). Without one: Web, download the file there, "
                         "and File…"))
            return
        if not self._signed_in():
            self._sign_in(self.search)
            return
        self._text = text
        self._fill(self.category, [], "All categories")
        self._fill(self.brand, [], "All brands")
        self._start(1, choices=True)

    def search_more(self) -> None:
        if not self._signed_in():
            self._sign_in(self.search_more)
            return
        self._start(self._page + 1)

    def _filter_changed(self, _index: int) -> None:
        if not self._text:
            return
        if self._signed_in():
            self._start(1)
        else:
            self._sign_in(lambda: self._start(1))

    def _start(self, page: int, choices: bool = False) -> None:
        self._round += 1
        self._searching = True
        self.workers.forget_waiting()
        if page == 1:
            self.list.clear()
            self._more = False
        self._say(tr("Searching…"))
        self._refresh()
        now, catalogue, text, types = self._round, self._catalogue(), self._text, self._types
        category, brand = self.category.currentData() or "", self.brand.currentData() or ""

        def job():
            known = types if types is not None else catalogue.file_types()
            return known, catalogue.search(text, page, known, category, brand, choices)

        def found(answer) -> None:
            if now != self._round:
                return
            self._types, got = answer
            self._searching = False
            self._page, self._total, self._more = page, got.total, got.more
            if choices:
                self._fill(self.category, got.categories, "All categories")
                self._fill(self.brand, got.brands, "All brands")
            have = {self.list.item(n).data(PRODUCT).id for n in range(self.list.count())}
            for product in got.products:
                if product.id not in have:
                    self._add(now, catalogue, product)
            n = self.list.count()
            self._say(tr("{n} of {m} objects that can be inserted.").format(n=n, m=max(n, self._total)) if n
                      else tr("Nothing found in a format IngeTrazo can read."))
            self._refresh()

        def failed(exc: Exception) -> None:
            if now == self._round:
                self._searching = False
                self._say(self._why(exc))
                self._refresh()

        self.workers.run(job, found, failed, urgent=True)

    def _add(self, now: int, catalogue: Catalogue, product: Product) -> None:
        item = QListWidgetItem()
        item.setData(PRODUCT, product)
        words = ", ".join(t for t in (product.name, product.brand) if t)
        item.setData(Qt.AccessibleTextRole, words)
        item.setToolTip(f"<span>{html.escape(words)}</span>")
        self.list.addItem(item)

        def shown(data: bytes) -> None:
            if now <= self._round and self.list.row(item) >= 0:
                picture = QImage.fromData(data)
                if not picture.isNull():          # (kept small: a search can bring many)
                    item.setData(PICTURE, QPixmap.fromImage(picture.scaled(160, 160, Qt.KeepAspectRatio,
                                                                           Qt.SmoothTransformation)))

        if product.image:
            self.workers.run(lambda: catalogue.picture(product), shown, lambda exc: None)

    def _fill(self, box: QComboBox, choices, everything: str) -> None:
        box.blockSignals(True)
        box.clear()
        box.addItem(tr(everything), "")
        for c in choices:
            box.addItem(f"{'      ' * c.depth}{c.name} ({c.count})", c.id)
        box.blockSignals(False)

    # -- the chosen one ---------------------------------------------------------------------------
    def _chosen_changed(self) -> None:
        self.files.clear()
        self._look.stop()
        product = self._chosen()
        if product is not None:
            if product.id in self._details:
                self._show_files(product)
            else:
                self._look.start()
        self._refresh()

    def _ask_details(self, then=None) -> None:
        product = self._chosen()
        if product is None or not self._signed_in():
            return
        catalogue = self._catalogue()

        def known(details: Details) -> None:
            self._details[product.id] = details
            if self._chosen() == product:
                self._show_files(product)
                if then is not None and self.files.count():
                    then()

        def failed(exc: Exception) -> None:
            if self._chosen() == product:
                self._say(self._why(exc))
                self._refresh()

        self.workers.run(lambda: catalogue.details(product.id), known, failed, urgent=True)

    def _show_files(self, product: Product) -> None:
        details = self._details[product.id]
        self.files.clear()
        for file in details.files:
            self.files.addItem(f"{file.kind or file.suffix[1:].upper()} · {file.name}", file)
        if not details.files:
            self._say(tr("IngeTrazo cannot read the files of this object ({formats}).").format(
                formats=", ".join(details.others) or "—"))
        self._refresh()

    # -- placing ----------------------------------------------------------------------------------
    def insert(self) -> None:
        product = self._chosen()
        if product is None or self._busy:
            return
        if not self._signed_in():
            self._sign_in(self.insert)
            return
        if product.id not in self._details:       # a double click before the files are known
            self._look.stop()
            self._ask_details(self.insert)
            return
        file = self.files.currentData()
        if file is None:
            return
        details, catalogue = self._details[product.id], self._catalogue()
        origin = place.Origin(product.name, product.brand, product.id, file.name, product.page, details.category)

        def job(folder: Path):
            path = place.unpack(catalogue.download(product.id, file), file.suffix, folder)
            return path, place.prepare(path)

        self._run(job, origin, details, tr("Downloading «{name}»…"))

    def _choose_file(self) -> None:
        kinds = " ".join("*" + s for s in (*service.FORMATS, ".zip"))
        name, _ = QFileDialog.getOpenFileName(self, tr("Insert a downloaded file"), "", f"{tr('3D objects')} ({kinds})")
        if name:
            self.insert_file(Path(name))

    def insert_file(self, source: Path) -> None:
        if self._busy:
            return

        def job(folder: Path):
            if source.stat().st_size > service.MAX_FILE:
                raise place.ModelError("unsafe")
            path = place.unpack(source.read_bytes(), source.suffix.lower(), folder)
            if path.suffix.lower() == ".obj" and source.suffix.lower() == ".obj":
                _beside(source, path.parent)
            return path, place.prepare(path)

        self._run(job, place.Origin(source.stem, file=source.name), Details(), tr("Opening «{name}»…"))

    def _run(self, job, origin: place.Origin, details: Details, words: str) -> None:
        """``job(folder)`` in a worker, then the component in hand. The folder goes at once, placed or not: nothing downloaded
        is kept (and IngeTrazo ends without a chance to tidy up)."""
        self._busy = True
        self._say(words.format(name=origin.name))
        self._refresh()
        folder = Path(tempfile.mkdtemp(prefix="bim-finder-"))

        def ready(got) -> None:
            try:
                self._ready(got, origin, details)
            finally:
                shutil.rmtree(folder, ignore_errors=True)

        def failed(exc: Exception) -> None:
            shutil.rmtree(folder, ignore_errors=True)
            self._insert_failed(exc)

        self.workers.run(lambda: job(folder), ready, failed, urgent=True)

    def _ready(self, got, origin: place.Origin, details: Details) -> None:
        try:
            target, across, solid = place.build(*got, details.size, origin.name)
            placed = self.app.import_igz(target)
            if placed is None:
                raise place.ModelError("empty")
            place.show_box(getattr(getattr(self.app, "viewport", None), "active_tool", None), placed)
            layer = place.finish(self.app.scene, placed, origin, details, self.app.key)
        except Exception as exc:  # noqa: BLE001 - told in the panel
            self._insert_failed(exc)
            return
        self._busy = False
        words = [tr("Click where «{name}» goes; Esc to cancel.").format(name=origin.name),
                 tr("It is {size} m across.").format(size=f"{across:.2f}".replace(".", "," if _language() != "en" else "."))]
        if layer:
            words.append(tr("Layer: {layer}.").format(layer=layer))
        if not solid:
            words.append(tr("The file only has lines: try another one."))
        self._say(" ".join(words))
        self._refresh()

    def _insert_failed(self, exc: Exception) -> None:
        self._busy = False
        self._say(self._why(exc))
        self._refresh()

    def _why(self, exc: Exception) -> str:
        kind = getattr(exc, "kind", "")
        if kind == "signin" and self._session is not None:
            self._session.forget()
        if isinstance(exc, (ServiceError, auth.SignInError, place.ModelError)) and kind in WHY:
            return tr(WHY[kind]).format(why=exc, port=auth.PORT)
        _log.warning("BIM Finder", exc_info=exc)
        if isinstance(exc, ServiceError):
            return tr("BIMobject's service has changed or refused the request ({why}).").format(why=exc)
        return tr("The file could not be opened: {why}").format(why=exc)

    # -- the rest ---------------------------------------------------------------------------------
    def _open_web(self) -> None:
        product = self._chosen()
        page = product.page if product is not None else ""
        QDesktopServices.openUrl(QUrl(page if service.allowed(page) else service.search_page(self.field.text().strip())))

    def context_menu(self, menu, selection) -> None:
        if len(selection) != 1:
            return
        page = str((place.origin_of(selection[0], self.app.key) or {}).get("page") or "")
        if service.allowed(page):                 # (the drawing may come from anybody)
            menu.addAction(icons.icon("web"), tr("See it at bimobject.com"),
                           lambda: QTimer.singleShot(0, lambda: QDesktopServices.openUrl(QUrl(page))))


def _beside(source: Path, folder: Path) -> None:
    """The .mtl an .obj names, and the pictures that one names, when they are in the same folder as it."""
    def names(path: Path, words) -> list[str]:
        out = []
        with open(path, encoding="utf-8", errors="replace") as lines:
            for line in lines:
                word, _, rest = line.strip().partition(" ")
                if word.lower().startswith(words) and rest.strip():
                    out.append(rest.strip())
        return out

    def copy(name: str) -> Path | None:
        mine = source.parent / name
        if Path(name).name != name or not mine.is_file() or mine.stat().st_size > service.MAX_FILE:
            return None
        (folder / name).write_bytes(mine.read_bytes())
        return folder / name

    for library in dict.fromkeys(names(source, ("mtllib",))):
        kept = copy(library)
        for picture in dict.fromkeys(names(kept, ("map_",))) if kept else ():
            copy(picture)


WHY = {
    "offline": "BIMobject does not answer. Is there a connection?",
    "signin": "The session has ended: sign in again.",
    "forbidden": "Your key has no access to this object's brand. BIMobject decides it.",
    "missing": "BIMobject no longer has this object or file.",
    "busy": "BIMobject asks to wait a little before asking for more.",
    "cancelled": "Sign-in cancelled.",
    "timeout": "Nobody signed in within five minutes.",
    "refused": "BIMobject refused the sign-in ({why}). Check the Client ID, its type and its permissions in «The key…».",
    "port": "Another program is using port {port}, needed to sign in.",
    "format": "There is nothing IngeTrazo can read in this file.",
    "empty": "The file has no geometry IngeTrazo can read. Try another one.",
    "unsafe": "The file is too big or is not safe to unpack.",
    "dwg": "The DWG could not be converted ({why}).",
}

KEY_HELP = ("BIMobject gives each person their own key, free to ask for, and approves them one by one.<ol>"
            "<li>Register at <a href=\"{site}\">developer.bimobject.com</a> and wait for their approval.</li>"
            "<li>Create an application of type <b>AuthorizationCodeWithProofKey</b> with this redirect address:<br>"
            "<code>{redirect}</code></li>"
            "<li>Ask them for the permissions <b>search_api</b> and <b>search_api_downloadbinary</b>.</li>"
            "<li>Paste its <b>Client ID</b> here. No secret is needed: do not give it to anybody.</li></ol>"
            "Meanwhile, <b>Web</b> opens the search at bimobject.com; what you download there goes in with <b>File…</b>")

HELP = ("<b>BIM Finder</b> searches BIMobject's catalogue and places its objects in the drawing as components. It reads "
        "SketchUp, GLB, COLLADA, OBJ, STL, DXF and DWG files; IngeTrazo cannot open Revit or IFC ones, so objects that only "
        "have those are left out. Each object goes on the layer of its category, in the folder <b>BIM objects</b>, with its "
        "IFC class.<br><br>"
        "It is <b>not an official BIMobject extension</b>. The objects belong to their makers and may not be handed on: the "
        "download is deleted as soon as it is placed, and only the copy in your drawing stays. Check BIMobject's terms before "
        "sharing a drawing that has one.")
