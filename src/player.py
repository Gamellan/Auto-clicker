import time
from threading import Thread, Event
from pynput import mouse, keyboard


class Player:
    def __init__(self):
        self._running = Event()
        self._thread = None
        self.events = []
        self.repetitions = 1  # -1 for infinite
        self.pause_between = 0.0  # seconds

        self._mouse = mouse.Controller()
        self._keyboard = keyboard.Controller()

    def load_events(self, events):
        self.events = events

    def _run_once(self):
        if not self.events:
            return
        start_t = time.time()
        base = self.events[0]['t'] if 't' in self.events[0] else 0
        for ev in self.events:
            if not self._running.is_set():
                break
            # compute when to play relative to start
            delay = ev.get('t', 0) - base
            target = start_t + delay
            to_wait = target - time.time()
            if to_wait > 0:
                time.sleep(to_wait)

            if ev['type'] == 'move':
                self._mouse.position = (ev['x'], ev['y'])
            elif ev['type'] == 'click':
                btn = getattr(mouse.Button, ev.get('button', 'left').split('.')[-1])
                if ev.get('pressed', True):
                    self._mouse.press(btn)
                else:
                    self._mouse.release(btn)
            elif ev['type'] == 'scroll':
                self._mouse.scroll(ev.get('dx', 0), ev.get('dy', 0))
            elif ev['type'] == 'key':
                k = ev.get('key')
                parsed = self._parse_key(k)
                if ev.get('event') == 'press':
                    try:
                        self._keyboard.press(parsed)
                    except Exception:
                        pass
                else:
                    try:
                        self._keyboard.release(parsed)
                    except Exception:
                        pass

    def _parse_key(self, k):
        """Convert stored key string back to a pynput.keyboard.Key or char.

        Stored forms from recorder are either a single character like 'a' or
        strings like 'Key.space' or "Key.enter". This helper attempts to map
        them back to keyboard.Key members when appropriate.
        """
        if k is None:
            return k
        if not isinstance(k, str):
            return k
        # handle 'Key.space' or 'keyboard.Key.space'
        if k.startswith('Key.') or k.startswith('keyboard.Key.'):
            name = k.split('.')[-1]
            try:
                return getattr(keyboard.Key, name)
            except Exception:
                # try lowercase variant
                try:
                    return getattr(keyboard.Key, name.lower())
                except Exception:
                    return k
        # otherwise return the character (single char expected)
        return k

    def _loop(self):
        count = 0
        while self._running.is_set():
            if self.repetitions >= 0 and count >= self.repetitions:
                break
            self._run_once()
            count += 1
            if not self._running.is_set():
                break
            # pause between repetitions
            if self.pause_between:
                time.sleep(self.pause_between)

    def start(self):
        if self._running.is_set():
            return
        self._running.set()
        self._thread = Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running.clear()
        if self._thread:
            self._thread.join(timeout=1)
            self._thread = None
