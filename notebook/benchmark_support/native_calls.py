"""Count entries into the unmodified School 04 functions, using Python 3.12+."""
import sys
from collections import Counter
from pathlib import Path


class NativeCalls:
    def __init__(self, school, functions):
        self.methods = {}
        self.history = {}
        self.tool = None
        for function in functions:
            code = function.__code__
            path = Path(code.co_filename).resolve()
            if not path.is_relative_to(school.resolve()):
                raise ImportError(f"Outside the School 04 distribution: {path}")
            self.methods[code] = function.__qualname__

    def start(self, number):
        self.stop()
        self.number = number
        self.counts = Counter()
        monitor = sys.monitoring
        for slot in (3, 4, 2, 1, 0, 5):
            if monitor.get_tool(slot) is None:
                monitor.use_tool_id(slot, "School 04 call counts")
                self.tool = slot
                break
        else:
            raise RuntimeError("No monitoring slot available. Restart the kernel.")
        monitor.register_callback(slot, monitor.events.PY_START, self._record)
        for code in self.methods:
            monitor.set_local_events(slot, code, monitor.events.PY_START)

    def _record(self, code, offset):
        self.counts[self.methods[code]] += 1

    def stop(self):
        if self.tool is not None:
            monitor = sys.monitoring
            for code in self.methods:
                monitor.set_local_events(self.tool, code, 0)
            monitor.register_callback(self.tool, monitor.events.PY_START, None)
            monitor.free_tool_id(self.tool)
            self.tool = None

    def finish(self, required):
        self.stop()
        for method, minimum in required.items():
            if self.counts[method] < minimum:
                raise RuntimeError(f"Study {self.number}: expected at least {minimum} calls to {method}")
        self.history[self.number] = dict(self.counts)
        print(f"School 04 · {self.number:02d}", dict(self.counts))

