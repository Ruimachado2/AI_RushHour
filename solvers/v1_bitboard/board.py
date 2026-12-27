"""Compact board model, introduced in v1 and reused by later iterations.

A piece never leaves its row or column, so a whole board is just one number per piece:
its position along that line. Positions are packed 3 bits each into an integer (boards
are at most 8x8 and pieces at least 2 long, so a position is never above 6). Occupancy
is a bit mask, which turns "can this piece move?" into a single ``&``.
"""

from __future__ import annotations

import math

EMPTY, WALL, PLAYER = "o", "x", "A"


class Board:
    """The parts of a level that never change while it is being played."""

    def __init__(self, grid: str):
        self.size = size = math.isqrt(len(grid))
        self.walls = 0
        cells: dict[str, list[int]] = {}
        for index, letter in enumerate(grid):
            if letter == WALL:
                self.walls |= 1 << index
            elif letter != EMPTY:
                cells.setdefault(letter, []).append(index)

        self.letters = sorted(cells)
        self.player = self.letters.index(PLAYER)
        self.length = []
        self.step = []  # index distance between two cells of the piece: 1 or size
        self.base = []  # cell index of position 0 on the piece's line
        for letter in self.letters:
            first = cells[letter][0]
            horizontal = cells[letter][1] - first == 1
            self.length.append(len(cells[letter]))
            self.step.append(1 if horizontal else size)
            self.base.append(first - first % size if horizontal else first % size)

        # masks[i][p]: cells covered by piece i when it is at position p
        self.masks = [
            [
                sum(1 << (base + (pos + j) * step) for j in range(length))
                for pos in range(size - length + 1)
            ]
            for base, step, length in zip(self.base, self.step, self.length, strict=True)
        ]
        self.exit = size - self.length[self.player]

    def positions(self, grid: str) -> list[int]:
        """Position of every piece in ``grid`` (same level, pieces possibly moved)."""
        result = []
        for i, letter in enumerate(self.letters):
            offset = grid.index(letter) - self.base[i]
            result.append(offset // self.step[i])
        return result

    def cell(self, piece: int, position: int, offset: int) -> tuple[int, int]:
        """(x, y) of the ``offset``-th cell of a piece standing at ``position``."""
        index = self.base[piece] + (position + offset) * self.step[piece]
        return index % self.size, index // self.size

    def occupancy(self, positions) -> int:
        occupied = self.walls
        for i, position in enumerate(positions):
            occupied |= self.masks[i][position]
        return occupied

    def is_free_path(self, piece: int, positions, target: int) -> bool:
        """Can ``piece`` slide from where it is to ``target``?"""
        here = positions[piece]
        others = self.occupancy(positions) & ~self.masks[piece][here]
        low, high = sorted((here, target))
        return not any(self.masks[piece][p] & others for p in range(low, high + 1))


def pack(positions) -> int:
    key = 0
    for i, position in enumerate(positions):
        key |= position << (3 * i)
    return key


def unpack(key: int, count: int) -> list[int]:
    return [(key >> (3 * i)) & 7 for i in range(count)]
