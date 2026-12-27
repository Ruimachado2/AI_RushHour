"""Turns a plan into key presses, one per game state. Introduced in v1.

A plan is a list of ``Move(piece, target, offset)``: "slide ``piece`` until it is at
``target``, holding it by its ``offset``-th cell". Targets are absolute positions (the
2022 idea), so a random "crazy" move of that same piece is absorbed for free.
"""

from __future__ import annotations

from typing import NamedTuple

from solvers.v1_bitboard.board import Board


class Move(NamedTuple):
    piece: int
    target: int
    offset: int


class Agent:
    """Keeps a plan for the current level and picks the next key.

    ``planner(board, positions, cursor)`` returns a list of :class:`Move`.
    """

    def __init__(self, planner):
        self.planner = planner
        self.level = None
        self.board: Board | None = None
        self.plan: list[Move] = []

    def act(self, state: dict) -> str:
        grid = state["grid"].split(" ")[1]
        if state["level"] != self.level:
            self.level = state["level"]
            self.board = Board(grid)
            self.plan = []

        board = self.board
        positions = board.positions(grid)
        cursor = tuple(state["cursor"])

        while self.plan and positions[self.plan[0].piece] == self.plan[0].target:
            self.plan.pop(0)
        if not self.plan or not board.is_free_path(
            self.plan[0].piece, positions, self.plan[0].target
        ):
            self.plan = self.planner(board, positions, cursor)
            if not self.plan:
                return ""

        return self.key_for(self.plan[0], positions, cursor, state["selected"])

    def key_for(self, move: Move, positions, cursor, selected: str) -> str:
        board = self.board
        horizontal = board.step[move.piece] == 1
        if selected == board.letters[move.piece]:
            if move.target > positions[move.piece]:
                return "d" if horizontal else "s"
            return "a" if horizontal else "w"
        if selected:
            return " "
        x, y = board.cell(move.piece, positions[move.piece], move.offset)
        if cursor[0] != x:
            return "d" if cursor[0] < x else "a"
        if cursor[1] != y:
            return "s" if cursor[1] < y else "w"
        return " "
