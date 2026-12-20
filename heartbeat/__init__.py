"""Track task heartbeats against deadlines.

A task registers with a period, kicks while it is alive, and the monitor says
which tasks have missed their deadline. That is the piece a watchdog feed or a
status LED usually lacks: not "is anything running" but "which one stopped".

Pure Python, no dependencies, and no clock of its own: the caller passes the time.
"""

from .monitor import Monitor, Task

__all__ = ["Monitor", "Task"]

__version__ = "0.1.0"
