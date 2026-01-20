from collections import deque
from datetime import datetime
from pathlib import Path
import os


class AppLogger:
    def __init__(self, keep=500):
        appdata = Path(os.getenv('APPDATA') or Path.home()) / "AutoClicker"
        appdata.mkdir(parents=True, exist_ok=True)
        self.path = appdata / 'log.txt'
        self.keep = keep
        self._buf = deque(maxlen=keep)
        # load existing tail
        try:
            if self.path.exists():
                with open(self.path, 'r', encoding='utf-8') as f:
                    lines = f.read().splitlines()
                    for ln in lines[-keep:]:
                        self._buf.append(ln)
        except Exception:
            pass

    def _timestamp(self):
        return datetime.now().isoformat(sep=' ', timespec='seconds')

    def log(self, msg: str):
        line = f"[{self._timestamp()}] {msg}"
        try:
            with open(self.path, 'a', encoding='utf-8') as f:
                f.write(line + '\n')
        except Exception:
            pass
        self._buf.append(line)

    def tail(self, n=200):
        return list(self._buf)[-n:]

    def clear(self):
        try:
            self.path.write_text('', encoding='utf-8')
        except Exception:
            pass
        self._buf.clear()
