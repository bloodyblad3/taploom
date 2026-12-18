from taploom.core.recorder import ClickRecorder


class FakeListener:
    def __init__(self, on_click):
        self.callback = on_click
        self.started = False
        self.stopped = False

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True

    def join(self, timeout=None):
        return None


class ListenerFactory:
    def __init__(self):
        self.listener = None

    def __call__(self, *, on_click):
        self.listener = FakeListener(on_click)
        return self.listener


def test_recorder_captures_supported_presses_and_ignores_app_surface(monkeypatch) -> None:
    factory = ListenerFactory()
    times = iter([10.0, 10.25, 10.5])
    monkeypatch.setattr("taploom.core.recorder.time.monotonic", lambda: next(times))
    recorder = ClickRecorder(factory, ignore_point=lambda x, y: x == 99 and y == 99)
    recorder.start()
    callback = factory.listener.callback
    callback(99, 99, type("Button", (), {"name": "left"})(), True)
    callback(20, 30, type("Button", (), {"name": "left"})(), False)
    callback(20, 30, type("Button", (), {"name": "left"})(), True)
    callback(40, 50, type("Button", (), {"name": "right"})(), True)
    actions = recorder.stop()

    assert len(actions) == 2
    assert (actions[0].x, actions[0].y, actions[0].delay_ms) == (20, 30, 0)
    assert (actions[1].x, actions[1].y, actions[1].delay_ms) == (40, 50, 250)
    assert factory.listener.stopped
