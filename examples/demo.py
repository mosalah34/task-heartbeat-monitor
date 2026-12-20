"""Run a simulated loop and watch which tasks stop reporting.

The task names and periods are made up for the example.

Run with:  python examples/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from heartbeat import Monitor

STEP_MS = 50
RUN_TO_MS = 800


def main():
    monitor = Monitor(now=0)
    monitor.register("sensor", period_ms=100, grace_ms=20)
    monitor.register("radio", period_ms=250)
    monitor.register("display", period_ms=300)

    print("Tasks")
    for task in monitor.tasks:
        print(
            "  %-8s period %4d ms, grace %3d ms, deadline %d ms after a kick"
            % (task.name, task.period_ms, task.grace_ms, task.period_ms + task.grace_ms)
        )
    print()
    print("The sensor kicks every step, the radio every 200 ms, the display once.")

    first_stale = {}
    print()
    print("     t   sensor   radio   display  stale")
    for now in range(0, RUN_TO_MS + 1, STEP_MS):
        monitor.kick("sensor", now)
        if now % 200 == 0:
            monitor.kick("radio", now)
        if now == 0:
            monitor.kick("display", now)
        stale = monitor.stale(now)
        for name in stale:
            first_stale.setdefault(name, now)
        marks = []
        for name in ("sensor", "radio", "display"):
            marks.append("stale" if name in stale else "ok")
        print(
            "  %5d   %-7s  %-6s  %-7s  %s"
            % (now, marks[0], marks[1], marks[2], ", ".join(stale) if stale else "-")
        )
    print()

    print("First stale sample")
    for name in ("sensor", "radio", "display"):
        if name in first_stale:
            task = monitor.task(name)
            print(
                "  %-8s at t=%d ms, %d ms after its last kick"
                % (name, first_stale[name], first_stale[name] - task.last_kick)
            )
        else:
            print("  %-8s never" % name)
    print()

    print("Status at t=%d ms" % RUN_TO_MS)
    for name, row in monitor.status(RUN_TO_MS).items():
        print(
            "  %-8s ok=%d overdue=%3d ms kicks=%d"
            % (name, row["ok"], row["overdue_ms"], row["kicks"])
        )


if __name__ == "__main__":
    main()
