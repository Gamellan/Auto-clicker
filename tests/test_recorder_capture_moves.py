import time
from src.recorder import Recorder


def test_handle_move_respects_capture_flag():
    r = Recorder()
    # set as running and a start_time so timestamps are computed
    r._start_time = time.time()
    r._running.set()
    r.capture_moves = False
    r._handle_move(10, 20)
    assert all(ev['type'] != 'move' for ev in r.events)

    r.capture_moves = True
    r._handle_move(11, 21)
    assert any(ev['type'] == 'move' and ev['x'] == 11 and ev['y'] == 21 for ev in r.events)

    r._running.clear()
