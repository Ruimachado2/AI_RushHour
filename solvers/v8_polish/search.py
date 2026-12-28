"""v8 planner: find a plan fast, then re-solve it exactly over the cars it uses.

v5 answers in milliseconds but keeps one label per board, so it can miss shorter
solutions. The exact search of v2 is too slow on the whole board, but the cars that v5
never touches rarely matter. Turning them into walls shrinks the state space enough to
run v2 on what is left. Both searches see the same level, so the result is never worse.
"""

from __future__ import annotations

from solvers.v1_bitboard.board import EMPTY, WALL, Board
from solvers.v1_bitboard.executor import Move
from solvers.v2_keystroke import search as v2
from solvers.v5_board_labels import search as v5


def only(board: Board, positions, active: set[int]) -> tuple[Board, list[int]]:
    """A board on which every car outside ``active`` is a wall."""
    cells = [EMPTY] * (board.size * board.size)
    for index in range(len(cells)):
        if board.walls >> index & 1:
            cells[index] = WALL
    for i, position in enumerate(positions):
        for j in range(board.length[i]):
            index = board.base[i] + (position + j) * board.step[i]
            cells[index] = board.letters[i] if i in active else WALL
    grid = "".join(cells)
    smaller = Board(grid)
    return smaller, smaller.positions(grid)


def plan(board: Board, positions, cursor) -> list[Move]:
    quick = v5.plan(board, positions, cursor, weight=2)
    if not quick:
        return quick
    active = sorted({move.piece for move in quick} | {board.player})
    smaller, smaller_positions = only(board, positions, set(active))
    exact = v2.plan(smaller, smaller_positions, cursor)
    # Piece numbers on the smaller board are the ranks within `active`.
    return [move._replace(piece=active[move.piece]) for move in exact]
