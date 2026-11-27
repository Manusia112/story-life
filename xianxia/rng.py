"""Deterministic RNG so a save can be replayed and tests stay reproducible.

Python's global `random` cannot be restored to an exact mid-sequence state across
processes, so we keep the seed and a draw counter and rebuild on load.
"""

import hashlib
import random


class Rng:
    def __init__(self, seed, counter=0):
        self.seed = str(seed)
        self.counter = counter
        self._random = random.Random()
        self._reseed()

    def _reseed(self):
        digest = hashlib.sha256(("%s:%d" % (self.seed, self.counter)).encode("utf-8")).digest()
        self._random.seed(int.from_bytes(digest[:8], "big"))

    def _draw(self):
        self.counter += 1
        value = self._random.random()
        self._reseed()
        return value

    def random(self):
        return self._draw()

    def randint(self, low, high):
        return low + int(self._draw() * (high - low + 1))

    def chance(self, percent):
        return self._draw() * 100.0 < percent

    def choice(self, items):
        if not items:
            raise ValueError("choice() needs a non-empty sequence")
        return items[int(self._draw() * len(items))]

    def to_dict(self):
        return {"seed": self.seed, "counter": self.counter}

    @classmethod
    def from_dict(cls, data):
        return cls(data["seed"], data.get("counter", 0))
