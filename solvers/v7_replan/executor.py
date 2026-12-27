"""v7 executor: replan whenever a random move changes the board.

Earlier versions only replan when the next move becomes impossible. A random move can
also open a shortcut, or undo a move that was already done, long before anything is
blocked. With search this cheap it may pay to look again straight away.
"""

from __future__ import annotations

from solvers.v1_bitboard.executor import Agent


class ReplanningAgent(Agent):
    def __init__(self, planner):
        super().__init__(planner)
        self._seen = (None, None)  # level, piece positions at the last state

    def act(self, state: dict) -> str:
        level, before = self._seen
        if level == state["level"] and self.plan:
            now = self.board.positions(state["grid"].split(" ")[1])
            ours = self.plan[0].piece  # the only piece our own keys can have moved
            if any(a != b for i, (a, b) in enumerate(zip(before, now, strict=True)) if i != ours):
                self.plan = []
        key = super().act(state)
        self._seen = (self.level, self.board.positions(state["grid"].split(" ")[1]))
        return key
