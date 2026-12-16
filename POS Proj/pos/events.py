"""A tiny publish/subscribe helper so screens can react to each other without knowing each other."""

from collections import defaultdict


class EventBus:
    def __init__(self):
        self._handlers = defaultdict(list)

    def subscribe(self, event, handler):
        self._handlers[event].append(handler)

    def publish(self, event, *args):
        for handler in list(self._handlers[event]):
            handler(*args)
