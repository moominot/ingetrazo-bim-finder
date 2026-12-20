# SPDX-License-Identifier: GPL-3.0-or-later
"""The notice: whose the models are and who answers for their use. The extension's panel is not there, and nothing is asked
of the site, until the person accepts it. Accepted once; asked again when ``VERSION`` goes up (the words have changed)."""
from __future__ import annotations

from PySide6.QtCore import QSettings, QSize, Qt
from PySide6.QtWidgets import QCheckBox, QFrame, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from . import icons
from .texts import tr
from .ui import CentredButton, flat_style

VERSION = 1
KEY = "bim_finder/terms"
OWNER = "BIMobject"
CONDITIONS = "https://business.bimobject.com/terms-of-service-eula"
NOTICE = ("This module is not official and has no relation with {owner}. It includes no model: each user downloads them "
          "directly from {owner}, under its terms of use. The models and the trade marks belong to their owners.<br><br>"
          "You are responsible for complying with those terms, also if you share a drawing that has one of the models."
          "<br><br>The module is offered without any warranty and may stop working.")


def accepted() -> bool:
    try:
        return int(QSettings().value(KEY, 0) or 0) >= VERSION
    except (TypeError, ValueError):
        return False


class Guard(QWidget):
    """The notice or, once accepted, ``panel`` (both are its children from the start: no widget changes parent)."""

    def __init__(self, panel: QWidget) -> None:
        super().__init__()
        self.panel = panel
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.page = QWidget()
        col = QVBoxLayout(self.page)
        col.setContentsMargins(10, 10, 10, 10)
        col.setSpacing(8)
        title = QLabel(f"<b>{tr('Before you start')}</b>")
        self.words = QLabel(tr(NOTICE).format(owner=OWNER)
                            + f'<br><br><a href="{CONDITIONS}">{tr("Terms of use of {owner}").format(owner=OWNER)}</a>')
        self.words.setTextFormat(Qt.RichText)
        self.words.setWordWrap(True)
        self.words.setOpenExternalLinks(True)
        self.words.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        area.setWidget(self.words)
        self.agree = QCheckBox(tr("I understand and want to go on"))
        self.agree.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.go = CentredButton()
        self.go.setText(tr("Accept"))
        self.go.setIcon(icons.icon("finder"))
        self.go.setIconSize(QSize(22, 22))
        self.go.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.go.setFixedHeight(42)
        self.go.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.go.setStyleSheet(flat_style())
        self.go.setEnabled(False)
        self.agree.toggled.connect(self.go.setEnabled)
        self.go.clicked.connect(self.accept)
        col.addWidget(title)
        col.addWidget(area, 1)
        col.addWidget(self.agree)
        col.addWidget(self.go)
        lay.addWidget(self.page)
        lay.addWidget(panel)
        self._show()

    def _show(self) -> None:
        yes = accepted()
        self.page.setVisible(not yes)
        self.panel.setVisible(yes)

    def accept(self) -> None:
        if self.agree.isChecked():
            QSettings().setValue(KEY, VERSION)
            self._show()
