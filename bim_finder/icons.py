# SPDX-License-Identifier: GPL-3.0-or-later
"""Icons in the style of IngeTrazo's own, drawn by code in a 48 box (the base is the style guide's): the theme's ink
and one detail in the accent colour. No emoji, no pictures."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QIconEngine, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QApplication

_PX = 48
_WIDTH = 3.0 * 0.65                   # as IngeTrazo draws it: about 1 px at 24 px


def _ink() -> QColor:
    try:
        from views.theme import icon_ink
        return icon_ink()
    except Exception:  # noqa: BLE001 - outside the app
        app = QApplication.instance()
        if app is not None:
            c = app.palette().windowText().color()
            return QColor(c.red(), c.green(), c.blue())
        return QColor(40, 44, 52)


def _accent() -> QColor:
    try:
        from views.theme import accent_color
        return accent_color()
    except Exception:  # noqa: BLE001
        return QColor(232, 116, 42)


def _pen(color: QColor, width: float = _WIDTH) -> QPen:
    pen = QPen(color, width)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def _fill(p: QPainter, shape, alpha: int = 70) -> None:
    """``shape`` (a path) filled with the accent, faint, then outlined with the ink."""
    c = _accent()
    c.setAlpha(alpha)
    p.fillPath(shape, c)
    p.drawPath(shape)


def _dot(p: QPainter, x: float, y: float, r: float = 3.0) -> None:
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(_accent())
    p.drawEllipse(QPointF(x, y), r, r)
    p.restore()


def _rounded(x, y, w, h, r=4.0) -> QPainterPath:
    path = QPainterPath()
    path.addRoundedRect(QRectF(x, y, w, h), r, r)
    return path


def _finder(p, ink):                     # the panel's icon: a box and a glass
    path = QPainterPath(QPointF(20, 6))
    for x, y in ((35, 13), (35, 29), (20, 37), (5, 29), (5, 13)):
        path.lineTo(QPointF(x, y))
    path.closeSubpath()
    _fill(p, path, 80)
    p.drawPolyline([QPointF(5, 13), QPointF(20, 20), QPointF(35, 13)])
    p.drawLine(QPointF(20, 20), QPointF(20, 37))
    p.drawEllipse(QPointF(35, 35), 6, 6)
    p.drawLine(QPointF(39.5, 39.5), QPointF(45, 45))


def _account(p, ink):
    path = QPainterPath()
    path.addEllipse(QPointF(24, 15), 8, 8)
    _fill(p, path, 80)
    p.drawPolyline([QPointF(8, 42), QPointF(10, 33), QPointF(17, 28), QPointF(31, 28), QPointF(38, 33), QPointF(40, 42),
                    QPointF(8, 42)])


def _file(p, ink):
    path = QPainterPath(QPointF(5, 10))
    for x, y in ((18, 10), (22, 16), (43, 16), (43, 39), (5, 39)):
        path.lineTo(QPointF(x, y))
    path.closeSubpath()
    _fill(p, path, 80)


def _search(p, ink):
    path = QPainterPath()
    path.addEllipse(QPointF(20, 20), 13, 13)
    _fill(p, path, 60)
    p.drawLine(QPointF(30, 30), QPointF(42, 42))


def _insert(p, ink):                     # dropped on the ground
    p.drawLine(QPointF(24, 5), QPointF(24, 29))
    p.drawPolyline([QPointF(15, 20), QPointF(24, 29), QPointF(33, 20)])
    path = QPainterPath(QPointF(24, 29))
    path.lineTo(QPointF(43, 36))
    path.lineTo(QPointF(24, 43))
    path.lineTo(QPointF(5, 36))
    path.closeSubpath()
    _fill(p, path, 80)


def _web(p, ink):
    path = QPainterPath()
    path.addEllipse(QPointF(24, 24), 18, 18)
    _fill(p, path, 50)
    p.drawEllipse(QPointF(24, 24), 8, 18)
    p.drawLine(QPointF(6, 24), QPointF(42, 24))


def _help(p, ink):
    path = QPainterPath()
    path.addEllipse(QPointF(24, 24), 18, 18)
    _fill(p, path, 40)
    mark = QPainterPath(QPointF(18, 19))
    mark.cubicTo(QPointF(18, 11), QPointF(31, 11), QPointF(31, 19))
    mark.cubicTo(QPointF(31, 24), QPointF(24, 24), QPointF(24, 29))
    p.drawPath(mark)
    _dot(p, 24, 35, 2.0)


def _more(p, ink):
    p.drawLine(QPointF(24, 10), QPointF(24, 38))
    p.drawLine(QPointF(10, 24), QPointF(38, 24))
    _dot(p, 24, 24, 4.0)


def _filter(p, ink):
    path = QPainterPath(QPointF(6, 8))
    for x, y in ((42, 8), (28, 25), (28, 41), (20, 36), (20, 25)):
        path.lineTo(QPointF(x, y))
    path.closeSubpath()
    _fill(p, path, 80)


_DRAW = {"finder": _finder, "search": _search, "insert": _insert, "web": _web, "account": _account, "help": _help,
         "more": _more, "filter": _filter, "file": _file}


class _Engine(QIconEngine):
    """Paints the drawing at whatever size is asked, with the ink and the accent of the moment."""

    def __init__(self, key: str) -> None:
        super().__init__()
        self._key = key

    def clone(self):
        return _Engine(self._key)

    def key(self):
        return "ingetrazo-ext-icon"

    def paint(self, painter, rect, mode, state):
        draw = _DRAW.get(self._key)
        if draw is None:
            return
        ink = _ink()
        painter.save()
        if mode == QIcon.Disabled:
            painter.setOpacity(painter.opacity() * 0.35)        # all of it: half of it lit looks usable
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.translate(rect.x(), rect.y())
        painter.scale(rect.width() / _PX, rect.height() / _PX)
        painter.setPen(_pen(ink))
        painter.setBrush(Qt.NoBrush)
        draw(painter, ink)
        painter.restore()

    def pixmap(self, size, mode, state):
        pm = QPixmap(size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        self.paint(p, QRect(QPoint(0, 0), size), mode, state)
        p.end()
        return pm


def icon(key: str) -> QIcon:
    """The icon for ``key`` (a null icon for an unknown key)."""
    return QIcon(_Engine(key)) if key in _DRAW else QIcon()


def panel_icon(app, key: str) -> dict:
    """``{"icon": icon(key)}`` to splat into ``app.add_panel(...)`` when this IngeTrazo takes one."""
    import inspect
    try:
        if "icon" in inspect.signature(app.add_panel).parameters:
            return {"icon": icon(key)}
    except (TypeError, ValueError):
        pass
    return {}
