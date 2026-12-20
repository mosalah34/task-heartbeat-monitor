"""A heartbeat monitor driven by a caller-supplied time.

Time is an integer in milliseconds, monotonic, supplied by the caller, so the
same code runs against a device tick and against a test.

A task is stale when ``now`` passes its last kick plus its period plus its grace.
The grace is the point of the whole thing: a task that is allowed to take 50 ms
should not be reported stale at 51 ms if its period is 10 ms, so the deadline is
``period + grace``, not ``period``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Task:
    """One supervised task."""

    name: str
    period_ms: int
    grace_ms: int = 0
    last_kick: int = 0
    kicks: int = 0

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("task name must not be empty")
        if self.period_ms < 1:
            raise ValueError("period_ms must be >= 1 for %s" % self.name)
        if self.grace_ms < 0:
            raise ValueError("grace_ms must be >= 0 for %s" % self.name)

    @property
    def deadline(self) -> int:
        return self.last_kick + self.period_ms + self.grace_ms

    def overdue_ms(self, now: int) -> int:
        """How far past the deadline the task is; zero or less means on time."""
        return int(now) - self.deadline


class Monitor:
    """A set of tasks, each with its own deadline."""

    def __init__(self, now: int = 0) -> None:
        if now < 0:
            raise ValueError("time must not be negative")
        self.now = int(now)
        self._tasks: Dict[str, Task] = {}

    # -- registration ------------------------------------------------------

    def register(self, name: str, period_ms: int, grace_ms: int = 0) -> Task:
        """Add a task. Its clock starts now, so it is on time until the deadline."""
        if name in self._tasks:
            raise ValueError("task %r is already registered" % (name,))
        task = Task(
            name=name,
            period_ms=int(period_ms),
            grace_ms=int(grace_ms),
            last_kick=self.now,
        )
        self._tasks[name] = task
        return task

    def unregister(self, name: str) -> None:
        try:
            del self._tasks[name]
        except KeyError:
            raise KeyError("no task named %r" % (name,)) from None

    @property
    def tasks(self) -> List[Task]:
        return list(self._tasks.values())

    def task(self, name: str) -> Task:
        try:
            return self._tasks[name]
        except KeyError:
            raise KeyError(
                "no task named %r, known: %s"
                % (name, ", ".join(sorted(self._tasks)) or "none")
            ) from None

    # -- running -----------------------------------------------------------

    def kick(self, name: str, now: Optional[int] = None) -> Task:
        """Record that a task is alive. Defaults to the monitor's current time."""
        task = self.task(name)
        stamp = self.now if now is None else int(now)
        if stamp < task.last_kick:
            raise ValueError(
                "time must not go backwards for %s (%d < %d)"
                % (name, stamp, task.last_kick)
            )
        task.last_kick = stamp
        task.kicks += 1
        if now is not None and stamp > self.now:
            self.now = stamp
        return task

    def advance(self, now: int) -> None:
        now = int(now)
        if now < self.now:
            raise ValueError(
                "time must not go backwards (now=%d, requested=%d)" % (self.now, now)
            )
        self.now = now

    # -- reporting ---------------------------------------------------------

    def stale(self, now: Optional[int] = None) -> List[str]:
        """Names of tasks past their deadline, in registration order."""
        stamp = self.now if now is None else int(now)
        return [task.name for task in self._tasks.values() if task.overdue_ms(stamp) > 0]

    def status(self, now: Optional[int] = None) -> Dict[str, Dict[str, int]]:
        """Per-task numbers, which is what a status line or a log wants."""
        stamp = self.now if now is None else int(now)
        report = {}
        for task in self._tasks.values():
            overdue = task.overdue_ms(stamp)
            report[task.name] = {
                "period_ms": task.period_ms,
                "grace_ms": task.grace_ms,
                "overdue_ms": overdue if overdue > 0 else 0,
                "kicks": task.kicks,
                "ok": 1 if overdue <= 0 else 0,
            }
        return report

    def all_ok(self, now: Optional[int] = None) -> bool:
        return not self.stale(now)
