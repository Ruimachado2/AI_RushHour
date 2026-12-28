"""Headless, faster-than-real-time replay of the real game.

The rules are not re-implemented: the unmodified ``engine/game.py`` is driven one tick at a
time. Only the network is faked, with a socket that keeps a virtual clock:

* the server produces one state per tick (0.1 s of game time);
* states the agent has not read yet queue up, exactly as on a websocket;
* time the agent spends thinking is converted into ticks during which no key is pressed.

``compute_scale=0`` ignores thinking time, which makes a run fully deterministic.
"""

from __future__ import annotations

import json
import logging
import os
import random
import sys
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))

import game as game_module  # noqa: E402

TICKS_PER_SECOND = game_module.GAME_SPEED


class GameOver(Exception):
    """The simulated server closed the connection."""


async def _no_sleep(_seconds):
    return None


@dataclass
class Result:
    ticks: int = 0
    score: int = 0
    levels_completed: int = 0
    levels_total: int = 0
    compute_seconds: float = 0.0
    late_ticks: int = 0  # ticks that passed while the agent was still thinking
    level_ticks: dict[int, int] = field(default_factory=dict)

    @property
    def finished(self) -> bool:
        return self.levels_completed == self.levels_total

    @property
    def game_seconds(self) -> float:
        return self.ticks / TICKS_PER_SECOND


class SimulatedSocket:
    """Stands in for the websocket between an agent and the game server."""

    def __init__(self, seed=1, compute_scale=1.0, levels=None, max_ticks=None, crazy=True):
        game_module.asyncio = SimpleNamespace(sleep=_no_sleep)
        game_module.CRAZY_STEP = 10 if crazy else 10**12
        logging.getLogger("Game").setLevel(logging.CRITICAL)
        random.seed(seed)

        previous = os.getcwd()
        os.chdir(ROOT)  # game.py opens "levels.txt" relative to the working directory
        try:
            self.game = game_module.Game()
        finally:
            os.chdir(previous)

        if levels is not None:
            self.game.levels = {i: self.game.levels[n] for i, n in enumerate(levels, start=1)}
            self.game.level, self.game.grid, self.game._score = 0, None, 0
            self.game.next_level()

        self.compute_scale = compute_scale
        self.max_ticks = max_ticks
        self.result = Result(levels_total=len(self.game.levels))
        self._queue: deque[str] = deque()
        self._pending_key = None
        self._clock = 0.0  # agent time, in ticks
        self._received_at = None
        self._level_started = 0

    @property
    def closed(self) -> bool:
        over_budget = self.max_ticks is not None and self.result.ticks >= self.max_ticks
        return over_budget or not self.game.running

    def pending_states(self) -> int:
        return len(self._queue)

    def _tick(self):
        if self._pending_key is not None:
            self.game.keypress(self._pending_key)
            self._pending_key = None

        level = self.game.level
        loop = self.game.loop()
        try:
            loop.send(None)
        except StopIteration as done:
            state = done.value
        else:
            raise RuntimeError("Game.loop() awaited something unexpected")

        self.result.ticks += 1
        if self.game.level != level:
            self.result.levels_completed += 1
            self.result.level_ticks[level] = self.result.ticks - self._level_started
            self._level_started = self.result.ticks
        self.result.score = self.game.score
        self._queue.append(json.dumps(state))

    def _account_thinking(self):
        if self._received_at is None:
            return
        elapsed = time.perf_counter() - self._received_at
        self._received_at = None
        self.result.compute_seconds += elapsed
        self._clock += elapsed * TICKS_PER_SECOND * self.compute_scale
        while self.result.ticks + 1 <= self._clock and not self.closed:
            self._tick()
            self.result.late_ticks += 1

    async def recv(self) -> str:
        self._account_thinking()
        if not self._queue:
            if self.closed:
                raise GameOver
            self._tick()
        message = self._queue.popleft()
        self._clock = max(self._clock, self.result.ticks - len(self._queue))
        self._received_at = time.perf_counter()
        return message

    async def send(self, message: str):
        self._account_thinking()
        data = json.loads(message)
        if data.get("cmd") == "key":
            key = data.get("key") or ""
            self._pending_key = key[:1]
        # Work done after sending also takes time; it is only free while the agent
        # would have been waiting for the next state anyway.
        self._received_at = time.perf_counter()
