from src.recorder import Recorder


def test_clicks_not_recorded_when_disabled():
    r = Recorder()
    r._start_time = 0
    r._running.set()
    r.capture_clicks = False
    r._handle_click(10, 20, 'Button.left', True)
    assert all(ev['type'] != 'click' for ev in r.events)

    r.capture_clicks = True
    r._handle_click(11, 21, 'Button.left', True)
    assert any(ev['type'] == 'click' and ev['x'] == 11 and ev['y'] == 21 for ev in r.events)

    r._running.clear()


def test_keys_not_recorded_when_disabled():
    r = Recorder()
    r._start_time = 0
    r._running.set()
    class DummyKey:
        def __init__(self, char=None):
            self.char = char

    r.capture_keys = False
    r._handle_key_press(DummyKey('a'))
    r._handle_key_release(DummyKey('a'))
    assert all(ev['type'] != 'key' for ev in r.events)

    r.capture_keys = True
    r._handle_key_press(DummyKey('b'))
    r._handle_key_release(DummyKey('b'))
    assert any(ev['type'] == 'key' and ev['key'] == 'b' for ev in r.events)

    r._running.clear()
