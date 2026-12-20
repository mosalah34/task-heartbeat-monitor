# task-heartbeat-monitor

Track task heartbeats against deadlines and report which are stale, in pure Python.

A watchdog tells you the whole system is alive because something fed it. That is
not the same as knowing that the sensor task is still running. This package is the
smaller, more useful question: each task registers with a period and a grace, kicks
while it is alive, and the monitor says which tasks have missed their deadline.

No dependencies, and no clock of its own: the caller passes the time, which is
what makes it testable and what makes it usable from a device tick as well as from
a desktop loop.

## What is in the box

| Module | Purpose |
| --- | --- |
| `heartbeat/monitor.py` | `Monitor` and `Task`: register, kick, stale, status |

## Quick start

```python
from heartbeat import Monitor

monitor = Monitor(now=0)
monitor.register("sensor", period_ms=100, grace_ms=20)
monitor.register("radio", period_ms=250)

monitor.kick("sensor", 90)
monitor.kick("radio", 90)

print(monitor.stale(200))    # []          sensor deadline 210, radio 340
print(monitor.stale(215))    # ['sensor']  sensor is 5 ms past its deadline
print(monitor.status(215)["sensor"])
# {'period_ms': 100, 'grace_ms': 20, 'overdue_ms': 5, 'kicks': 1, 'ok': 0}
```

## How a deadline works

A task's deadline is `last_kick + period_ms + grace_ms`, and it is stale when
`now` is past that deadline. The grace is the point of the whole thing: a task
allowed to take 50 ms should not be reported stale at 51 ms when its period is
10 ms, so the deadline is the period plus the grace, not the period alone.

`register` starts the clock at the monitor's current time, so a task is on time
until its first deadline even if it has not kicked yet. `kick` with no argument
uses the monitor's current time; `kick(name, now)` with an explicit time lets a
producer stamp its own sample. Time never goes backwards: a kick or an `advance`
with an earlier time raises instead of silently doing nothing.

## Example output

`python examples/demo.py` runs a simulated 800 ms loop where the sensor kicks
every step, the radio every 200 ms, and the display only once:

```
Tasks
  sensor   period  100 ms, grace  20 ms, deadline 120 ms after a kick
  radio    period  250 ms, grace   0 ms, deadline 250 ms after a kick
  display  period  300 ms, grace   0 ms, deadline 300 ms after a kick

The sensor kicks every step, the radio every 200 ms, the display once.

     t   sensor   radio   display  stale
      0   ok       ok      ok       -
     50   ok       ok      ok       -
    100   ok       ok      ok       -
    150   ok       ok      ok       -
    200   ok       ok      ok       -
    250   ok       ok      ok       -
    300   ok       ok      ok       -
    350   ok       ok      stale    display
    400   ok       ok      stale    display
    450   ok       ok      stale    display
    500   ok       ok      stale    display
    550   ok       ok      stale    display
    600   ok       ok      stale    display
    650   ok       ok      stale    display
    700   ok       ok      stale    display
    750   ok       ok      stale    display
    800   ok       ok      stale    display

First stale sample
  sensor   never
  radio    never
  display  at t=350 ms, 350 ms after its last kick

Status at t=800 ms
  sensor   ok=1 overdue=  0 ms kicks=17
  radio    ok=1 overdue=  0 ms kicks=5
  display  ok=0 overdue=500 ms kicks=1
```

The task names and periods are made up for the example. The run is deterministic:
fixed times, no clock, no randomness.

## Tests

```
python -m pytest -q
```

The suite covers the clock starting at registration, on-time and just-late
deadlines, a kick pushing the deadline, grace delaying it, overdue in
milliseconds, per-task status, only the stale tasks being named, the clock rules
in both directions, kicking on the monitor clock, unknown and duplicate task
names, unregistering, and the validation on both `Task` and `Monitor`.

## Notes and limits

- Milliseconds, integers. There is no wrap-around handling: on a device whose
  tick counter rolls over, rebase it before handing it to the monitor.
- No callbacks and no recovery. The monitor reports; deciding to restart a task,
  blink a LED or reset the device is the caller's policy, and it should be
  written down somewhere.
- No history and no rates. `kicks` is a counter, not a rate; if you need to know
  how often a task runs, sample `kicks` yourself.
- Nothing here has been run on hardware, and no claims are made about timing
  accuracy on a device.

## Layout

```
heartbeat/           package
tests/               pytest suite
examples/demo.py     the run above
```
