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


def test_recorder_ignores_further_clicks_after_scenario_limit(monkeypatch) -> None:
    monkeypatch.setattr("taploom.core.recorder.MAX_SCENARIO_STEPS", 2)
    factory = ListenerFactory()
    recorder = ClickRecorder(factory)
    recorder.start()
    callback = factory.listener.callback
    left = type("Button", (), {"name": "left"})()
    assert callback(1, 2, left, True) is None
    assert callback(3, 4, left, True) is None
    assert callback(5, 6, left, True) is None
    assert recorder.is_recording
    assert recorder.limit_reached
    assert len(recorder.stop()) == 2
    assert not recorder.is_recording


def test_stop_waits_for_an_inflight_callback_before_returning_snapshot() -> None:
    import threading

    callback_entered = threading.Event()
    continue_callback = threading.Event()
    factory = ListenerFactory()
    recorder = ClickRecorder(
        factory,
        ignore_point=lambda _x, _y: (
            callback_entered.set(),
            continue_callback.wait(timeout=2),
            False,
        )[-1],
    )
    recorder.start()
    left = type("Button", (), {"name": "left"})()
    callback_thread = threading.Thread(
        target=factory.listener.callback,
        args=(10, 20, left, True),
    )
    callback_thread.start()
    assert callback_entered.wait(timeout=1)

    result: list[tuple] = []
    stop_thread = threading.Thread(target=lambda: result.append(recorder.stop()))
    stop_thread.start()
    continue_callback.set()
    callback_thread.join(timeout=1)
    stop_thread.join(timeout=1)

    assert not callback_thread.is_alive()
    assert not stop_thread.is_alive()
    assert len(result) == 1
    assert len(result[0]) == 1
    assert recorder.stop() == result[0]
