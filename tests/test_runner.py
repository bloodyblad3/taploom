import threading
import time

from taploom.core.models import ClickAction, ClickSettings, RunState
from taploom.core.runner import ExecutionEngine


class FakeBackend:
    def __init__(self, accept_positions=True):
        self.clicks = []
        self.actions = []
        self.accept_positions = accept_positions
        self.lock = threading.Lock()

    def click(self, button: str, click_kind: str) -> None:
        with self.lock:
            self.clicks.append((button, click_kind))

    def click_at(self, action: ClickAction) -> bool:
        with self.lock:
            self.actions.append(action)
        return self.accept_positions


def wait_for(predicate, timeout=2.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.005)
    return predicate()


def test_finite_run_executes_exact_repeat_count_and_completes() -> None:
    backend = FakeBackend()
    states = []
    finished = threading.Event()

    def on_state(state, message):
        states.append((state, message))
        if state == RunState.COMPLETED:
            finished.set()

    engine = ExecutionEngine(backend, on_state=on_state)
    engine.start_clicking(ClickSettings(interval_ms=25, repeats=4))
    assert finished.wait(2)
    assert len(backend.clicks) == 4
    assert engine.state == RunState.COMPLETED
    assert states[0][0] == RunState.RUNNING
    engine.shutdown()


def test_pause_then_resume_preserves_remaining_repeats() -> None:
    backend = FakeBackend()
    engine = ExecutionEngine(backend)
    engine.start_clicking(ClickSettings(interval_ms=100, repeats=3))
    assert wait_for(lambda: len(backend.clicks) >= 1)
    engine.pause()
    assert wait_for(lambda: engine.state == RunState.PAUSED)
    count_when_paused = len(backend.clicks)
    time.sleep(0.15)
    assert len(backend.clicks) == count_when_paused
    engine.resume()
    assert wait_for(lambda: engine.state == RunState.COMPLETED)
    assert len(backend.clicks) == 3
    engine.shutdown()


def test_infinite_run_stops_promptly() -> None:
    backend = FakeBackend()
    engine = ExecutionEngine(backend)
    engine.start_clicking(ClickSettings(interval_ms=25, repeats=1, infinite=True))
    assert wait_for(lambda: len(backend.clicks) >= 2)
    engine.stop()
    assert wait_for(lambda: engine.state == RunState.READY)
    assert len(backend.clicks) < 10
    engine.shutdown()


def test_scenario_playback_counts_steps_and_skips_out_of_bounds_points() -> None:
    backend = FakeBackend(accept_positions=False)
    engine = ExecutionEngine(backend)
    actions = (ClickAction(1, 2), ClickAction(4, 5, delay_ms=25))
    engine.start_scenario(actions, repeats=2)
    assert wait_for(lambda: engine.state == RunState.COMPLETED)
    assert len(backend.actions) == 4
    assert engine.progress == (4, 4)
    assert engine.skipped_count == 4
    engine.shutdown()


def test_stop_interrupts_a_long_wait_without_waiting_for_the_interval() -> None:
    backend = FakeBackend()
    engine = ExecutionEngine(backend)
    engine.start_clicking(ClickSettings(interval_ms=60_000, repeats=100, infinite=True))
    assert wait_for(lambda: len(backend.clicks) == 1)
    started = time.monotonic()
    engine.stop()
    assert wait_for(lambda: engine.state == RunState.READY, timeout=0.25)
    assert time.monotonic() - started < 0.25
    engine.shutdown()


def test_backend_failure_moves_runner_to_error_state() -> None:
    class BrokenBackend(FakeBackend):
        def click(self, button: str, click_kind: str) -> None:
            raise PermissionError("details that must not be shown")

    states = []
    finished = threading.Event()

    def on_state(state, message):
        states.append((state, message))
        if state == RunState.ERROR:
            finished.set()

    engine = ExecutionEngine(BrokenBackend(), on_state=on_state)
    engine.start_clicking(ClickSettings(interval_ms=25, repeats=1))
    assert finished.wait(1)
    assert engine.state == RunState.ERROR
    assert states[-1][1] == "Input operation failed. Check permissions and the log."
    engine.shutdown()


def test_stop_while_paused_finishes_without_resuming_or_extra_clicks() -> None:
    backend = FakeBackend()
    engine = ExecutionEngine(backend)
    engine.start_clicking(ClickSettings(interval_ms=100, repeats=100, infinite=True))
    assert wait_for(lambda: len(backend.clicks) >= 1)
    engine.pause()
    assert wait_for(lambda: engine.state == RunState.PAUSED)
    engine.stop()
    assert wait_for(lambda: engine.state == RunState.READY)
    count = len(backend.clicks)
    time.sleep(0.05)
    assert len(backend.clicks) == count
    engine.shutdown()


def test_pause_and_stop_after_completion_do_not_reopen_run_state() -> None:
    backend = FakeBackend()
    engine = ExecutionEngine(backend)
    engine.start_clicking(ClickSettings(interval_ms=25, repeats=1))
    assert wait_for(lambda: engine.state == RunState.COMPLETED)

    engine.pause()
    engine.stop()

    assert engine.state == RunState.COMPLETED
    assert len(backend.clicks) == 1
    engine.shutdown()
