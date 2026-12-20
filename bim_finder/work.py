# SPDX-License-Identifier: GPL-3.0-or-later
"""A few daemon threads for what waits on the network; the answers come back on the main thread."""
from __future__ import annotations

import queue
import threading

from PySide6.QtCore import QObject, Qt, Signal


class Workers(QObject):
    _done = Signal(object)                        # (object: a tuple handed over whole, not copied)

    def __init__(self, parent=None, threads: int = 4):
        super().__init__(parent)
        self._jobs: queue.PriorityQueue = queue.PriorityQueue()
        self._count, self._threads, self._running = 0, threads, 0
        self._done.connect(self._finish, Qt.QueuedConnection)

    def run(self, job, then, failed, urgent: bool = False) -> None:
        """``job()`` in a thread; then ``then(result)`` or ``failed(exception)`` here."""
        self._count += 1
        self._jobs.put((0 if urgent else 1, self._count, job, then, failed))
        if self._running < self._threads:         # started when first needed: opening IngeTrazo costs nothing
            self._running += 1
            threading.Thread(target=self._loop, daemon=True, name="bim-finder").start()

    def forget_waiting(self) -> None:
        """Drop the jobs not started yet that are not urgent (another search has made them useless)."""
        kept = []
        try:
            while True:
                entry = self._jobs.get_nowait()
                if entry[0] == 0:
                    kept.append(entry)
        except queue.Empty:
            pass
        for entry in kept:
            self._jobs.put(entry)

    def _loop(self) -> None:
        while True:
            _rank, _n, job, then, failed = self._jobs.get()
            try:
                answer = (then, job())
            except Exception as exc:  # noqa: BLE001 - told to whoever asked
                answer = (failed, exc)
            try:
                self._done.emit(answer)
            except RuntimeError:                  # the window is gone
                return

    def _finish(self, answer) -> None:
        call, value = answer
        call(value)
