"""v10 executor: press the key first, think afterwards.

After a key is sent the server does nothing for up to 0.1 s. v7 searches *before*
sending, so every replan delays the key and can cost ticks. Here, when a random move
changed the board but the current plan still works, its next key goes out immediately and
the new search runs in the idle time that follows. Only a plan that no longer works is
searched for before pressing.
"""

from __future__ import annotations

from solvers.v1_bitboard.executor import Agent


class PressFirstAgent(Agent):
    def __init__(self, planner):
        super().__init__(planner)
        self._seen = (None, None)  # level, piece positions at the last state
        self._rethink = None  # arguments for the search to run after sending

    def act(self, state: dict) -> str:
        grid = state["grid"].split(" ")[1]
        level, before = self._seen
        changed = False
        if level == state["level"] and self.plan:
            now = self.board.positions(grid)
            ours = self.plan[0].piece  # the only piece our own keys can have moved
            changed = any(
                a != b for i, (a, b) in enumerate(zip(before, now, strict=True)) if i != ours
            )
        key = super().act(state)
        positions = self.board.positions(grid)
        self._seen = (self.level, positions)
        self._rethink = (positions, tuple(state["cursor"])) if changed else None
        return key

    def after_send(self):
        if self._rethink is not None:
            self.plan = self.planner(self.board, *self._rethink) or self.plan
            self._rethink = None
