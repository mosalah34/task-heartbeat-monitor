import pytest

from heartbeat import Monitor, Task


def test_registering_starts_the_clock():
    monitor = Monitor(now=1000)
    task = monitor.register("sensor", period_ms=50)
    assert task.last_kick == 1000
    assert task.deadline == 1050
    assert task.kicks == 0


def test_a_fresh_task_is_not_stale():
    monitor = Monitor(now=0)
    monitor.register("sensor", period_ms=100)
    assert monitor.stale() == []
    assert monitor.stale(100) == []
    assert monitor.all_ok(100) is True


def test_a_task_goes_stale_just_after_its_deadline():
    monitor = Monitor(now=0)
    monitor.register("sensor", period_ms=100)
    assert monitor.stale(101) == ["sensor"]


def test_a_kick_pushes_the_deadline():
    monitor = Monitor(now=0)
    monitor.register("sensor", period_ms=100)
    monitor.kick("sensor", 80)
    assert monitor.stale(120) == []
    assert monitor.stale(181) == ["sensor"]


def test_grace_delays_the_deadline():
    monitor = Monitor(now=0)
    monitor.register("worker", period_ms=10, grace_ms=40)
    assert monitor.task("worker").deadline == 50
    assert monitor.stale(50) == []
    assert monitor.stale(51) == ["worker"]


def test_overdue_is_reported_in_milliseconds():
    monitor = Monitor(now=0)
    monitor.register("sensor", period_ms=100)
    assert monitor.task("sensor").overdue_ms(120) == 20
    assert monitor.task("sensor").overdue_ms(90) == -10


def test_status_reports_each_task():
    monitor = Monitor(now=0)
    monitor.register("fast", period_ms=10)
    monitor.register("slow", period_ms=1000)
    monitor.kick("fast", 5)
    monitor.kick("fast", 9)
    report = monitor.status(30)
    assert report["fast"]["kicks"] == 2
    assert report["fast"]["ok"] == 0
    assert report["fast"]["overdue_ms"] == 30 - (9 + 10)
    assert report["slow"]["ok"] == 1
    fresh = monitor.status(15)
    assert fresh["fast"]["ok"] == 1
    assert fresh["fast"]["overdue_ms"] == 0


def test_only_the_stale_tasks_are_named():
    monitor = Monitor(now=0)
    monitor.register("a", period_ms=100)
    monitor.register("b", period_ms=50)
    monitor.register("c", period_ms=200)
    monitor.kick("a", 100)
    monitor.kick("b", 100)
    assert monitor.stale(160) == ["b"]
    assert sorted(monitor.stale(500)) == ["a", "b", "c"]


def test_advance_moves_the_clock_and_refuses_to_go_backwards():
    monitor = Monitor(now=0)
    monitor.advance(500)
    assert monitor.now == 500
    with pytest.raises(ValueError):
        monitor.advance(499)


def test_a_kick_cannot_go_backwards():
    monitor = Monitor(now=0)
    monitor.register("sensor", period_ms=100)
    monitor.kick("sensor", 50)
    with pytest.raises(ValueError):
        monitor.kick("sensor", 40)


def test_kicking_without_a_time_uses_the_monitor_clock():
    monitor = Monitor(now=0)
    monitor.register("sensor", period_ms=100)
    monitor.advance(70)
    monitor.kick("sensor")
    assert monitor.task("sensor").last_kick == 70
    assert monitor.stale(170) == []
    assert monitor.stale(171) == ["sensor"]


def test_unknown_tasks_are_reported():
    monitor = Monitor(now=0)
    with pytest.raises(KeyError):
        monitor.kick("nope")
    with pytest.raises(KeyError) as info:
        monitor.task("nope")
    assert "none" in str(info.value)


def test_duplicate_registration_is_refused():
    monitor = Monitor(now=0)
    monitor.register("sensor", period_ms=10)
    with pytest.raises(ValueError):
        monitor.register("sensor", period_ms=20)


def test_unregister_removes_a_task():
    monitor = Monitor(now=0)
    monitor.register("sensor", period_ms=10)
    monitor.unregister("sensor")
    assert monitor.tasks == []
    with pytest.raises(KeyError):
        monitor.unregister("sensor")


def test_task_validation():
    with pytest.raises(ValueError):
        Task("", 10)
    with pytest.raises(ValueError):
        Task("x", 0)
    with pytest.raises(ValueError):
        Task("x", 10, grace_ms=-1)


def test_monitor_validation():
    with pytest.raises(ValueError):
        Monitor(now=-1)
    monitor = Monitor(now=0)
    with pytest.raises(ValueError):
        monitor.register("x", 0)
