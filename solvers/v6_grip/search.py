"""v6 planner: v5 (w=2), then choose *where to grab* each car with hindsight.

v5 always grabs the cell nearest to the cursor. Once the whole list of moves is known, a
tiny dynamic programme finds the grab cells that minimise total cursor travel - a far
cell is sometimes better because it leaves the cursor closer to the next car.
"""

from __future__ import annotations

from solvers.v1_bitboard.board import Board
from solvers.v1_bitboard.executor import Move
from solvers.v5_board_labels import search as v5


def best_grips(board: Board, positions, cursor, moves: list[Move]) -> list[Move]:
    """Same moves, with the offsets that minimise cursor travel."""
    where = list(positions)
    # cursor cell -> (keys spent travelling, offsets chosen so far)
    frontier = {tuple(cursor): (0, [])}
    for move in moves:
        reached = {}
        for offset in range(board.length[move.piece]):
            x, y = board.cell(move.piece, where[move.piece], offset)
            end = board.cell(move.piece, move.target, offset)
            reached[end] = min(
                (spent + abs(cx - x) + abs(cy - y), [*offsets, offset])
                for (cx, cy), (spent, offsets) in frontier.items()
            )
        frontier = reached
        where[move.piece] = move.target
    offsets = min(frontier.values())[1]
    return [move._replace(offset=offset) for move, offset in zip(moves, offsets, strict=True)]


def plan(board: Board, positions, cursor) -> list[Move]:
    moves = v5.plan(board, positions, cursor, weight=2)
    return best_grips(board, positions, cursor, moves)
