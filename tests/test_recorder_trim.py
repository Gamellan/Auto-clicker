from src.recorder import Recorder


def test_trim_trailing_clicks_and_keys():
    r = Recorder()
    # synthetic events: good action, then stop key presses
    r.events = [
        {'type': 'key', 'event': 'press', 'key': 'a', 't': 0.0},
        {'type': 'key', 'event': 'press', 'key': 'f8', 't': 1.0},
        {'type': 'key', 'event': 'release', 'key': 'f8', 't': 1.05},
    ]
    removed = r.trim_trailing_events(threshold_seconds=0.8, stop_key_name='f8')
    assert removed == 2
    assert len(r.events) == 1


def test_trim_trailing_clicks_without_keyname():
    r = Recorder()
    r.events = [
        {'type': 'key', 'event': 'press', 'key': 'a', 't': 0.0},
        {'type': 'click', 'x': 10, 'y': 10, 't': 1.0},
    ]
    removed = r.trim_trailing_events(threshold_seconds=0.8, stop_key_name=None)
    assert removed == 1
    assert len(r.events) == 1
