from __future__ import annotations

try:
    from PySide6.QtCore import QSettings
except Exception:  # pragma: no cover
    QSettings = None  # type: ignore


class SettingsManager:
    def __init__(self):
        if QSettings is None:
            self._settings = None
        else:
            self._settings = QSettings("LocalTools", "PDFCorpusWorkstation")

    def value(self, key: str, default=None):
        if self._settings is None:
            return default
        return self._settings.value(key, default)

    def set_value(self, key: str, value) -> None:
        if self._settings is not None:
            self._settings.setValue(key, value)

    def sync(self) -> None:
        if self._settings is not None:
            self._settings.sync()
