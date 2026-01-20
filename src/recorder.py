import time
from threading import Thread, Event
from pynput import mouse, keyboard


class Recorder:
    def __init__(self):
        self.events = []
        self._running = Event()
        self._start_time = None
        self._mouse_listener = None
        self._kb_listener = None
        # whether to capture continuous mouse movements
        self.capture_moves = True
        # whether to capture mouse clicks
        self.capture_clicks = True
        # whether to capture keyboard events
        self.capture_keys = True

    def _handle_move(self, x, y):
        """Public handler so tests can exercise move handling.
        Only records when running and capture_moves is True."""
        if not self._running.is_set():
            return
        if not self.capture_moves:
            return
        self.events.append({'type': 'move', 'x': x, 'y': y, 't': self._timestamp()})

    def _handle_click(self, x, y, button, pressed):
        """Handle mouse click events, respecting capture_clicks flag."""
        if not self._running.is_set():
            return
        if not self.capture_clicks:
            return
        self.events.append({'type': 'click', 'x': x, 'y': y, 'button': str(button), 'pressed': pressed, 't': self._timestamp()})

    def _handle_key_press(self, key):
        """Handle key press events, respecting capture_keys flag."""
        if not self._running.is_set():
            return
        if not self.capture_keys:
            return
        try:
            k = key.char
        except AttributeError:
            k = str(key)
        self.events.append({'type': 'key', 'event': 'press', 'key': k, 't': self._timestamp()})

    def _handle_key_release(self, key):
        """Handle key release events, respecting capture_keys flag."""
        if not self._running.is_set():
            return
        if not self.capture_keys:
            return
        try:
            k = key.char
        except AttributeError:
            k = str(key)
        self.events.append({'type': 'key', 'event': 'release', 'key': k, 't': self._timestamp()})

    def _timestamp(self):
        return time.time() - self._start_time

    def start(self):
        if self._running.is_set():
            return
        self.events = []
        self._start_time = time.time()
        self._running.set()

        def on_move(x, y):
            # delegate to handler for consistency and testability
            self._handle_move(x, y)

        def on_click(x, y, button, pressed):
            # delegate to handler for testability
            self._handle_click(x, y, button, pressed)

        def on_scroll(x, y, dx, dy):
            if not self._running.is_set():
                return False
            self.events.append({'type': 'scroll', 'x': x, 'y': y, 'dx': dx, 'dy': dy, 't': self._timestamp()})

        def on_press(key):
            # delegate to handler for testability
            self._handle_key_press(key)

        def on_release(key):
            # delegate to handler for testability
            self._handle_key_release(key)

        self._mouse_listener = mouse.Listener(on_move=on_move, on_click=on_click, on_scroll=on_scroll)
        self._kb_listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        self._mouse_listener.start()
        self._kb_listener.start()

    def stop(self):
        if not self._running.is_set():
            return
        # record stop time for later trimming
        self._stop_time = time.time()
        self._running.clear()
        if self._mouse_listener:
            self._mouse_listener.stop()
            self._mouse_listener = None
        if self._kb_listener:
            self._kb_listener.stop()
            self._kb_listener = None

    def trim_trailing_events(self, threshold_seconds: float = 0.8, stop_key_name: str | None = None) -> int:
        """Trim trailing click/key events that occurred within the given threshold
        from the last recorded event. Returns number of events removed.

        If stop_key_name is provided, then key events are only trimmed when the
        recorded key string includes the stop_key_name (case-insensitive).
        """
        if not self.events:
            return 0
        removed = 0
        last_t = self.events[-1].get('t', 0)
        # iterate backwards while conditions match
        while self.events:
            ev = self.events[-1]
            ev_t = ev.get('t', 0)
            if (last_t - ev_t) <= threshold_seconds and ev.get('type') in ('click', 'key'):
                # for key events optionally check the stop key name
                if ev.get('type') == 'key' and stop_key_name:
                    k = str(ev.get('key', '')).lower()
                    if stop_key_name.lower() in k:
                        self.events.pop()
                        removed += 1
                        continue
                    else:
                        break
                else:
                    # remove click or unspecified key
                    self.events.pop()
                    removed += 1
                    continue
            break
        return removed

    def get_events(self):
        return list(self.events)
