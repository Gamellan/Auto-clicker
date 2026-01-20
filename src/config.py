import json
from pathlib import Path
import os


class Config:
    def __init__(self):
        appdata = Path(os.getenv('APPDATA') or Path.home()) / "AutoClicker"
        appdata.mkdir(parents=True, exist_ok=True)
        self.path = appdata / 'config.json'
        self._data = {}
        if self.path.exists():
            try:
                self._data = json.loads(self.path.read_text(encoding='utf-8'))
            except Exception:
                self._data = {}

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value
        try:
            self.path.write_text(json.dumps(self._data, indent=2), encoding='utf-8')
        except Exception:
            pass
