"""v1 planner: the 2022 uniform-cost search, on a faster engine.

The cost model is kept on purpose, so that the main variable against v0 is speed:

* a node moves one piece by one cell;
* the step cost is the cursor's distance to one end of that piece, plus 1
  (selecting and releasing are not counted);
* the goal is "nothing between the red car and the exit".

Two differences in behaviour, besides tie-breaking: it is plain uniform-cost (no
heuristic, unlike the committed v0), and it starts from the real cursor position, which
v0 meant to do but did not (see docs/decisions.md).

What changes is the data structures: a binary heap instead of re-sorting a list after
every expansion, integers instead of strings and ``Map`` objects for states.
"""

from __future__ import annotations

from heapq import heappop, heappush

from solvers.v1_bitboard.board import Board, pack, unpack
from solvers.v1_bitboard.executor import Move


def plan(board: Board, positions, cursor) -> list[Move]:
    count, size, player = len(board.letters), board.size, board.player
    masks, lengths = board.masks, board.length
    exit_row = [1 << (board.base[player] + x) for x in range(size)]
    path_to_exit = [sum(exit_row[p + lengths[player] :]) for p in range(board.exit + 1)]

    start = pack(positions)
    parents: dict[int, tuple] = {start: None}
    heap = [(0, 0, start, cursor)]
    order = 0

    while heap:
        cost, _, key, (cx, cy) = heappop(heap)
        here = unpack(key, count)
        occupied = board.occupancy(here)

        if not occupied & path_to_exit[here[player]]:
            moves = []
            while parents[key] is not None:
                key, move = parents[key]
                moves.append(move)
            moves.reverse()
            last_offset = lengths[player] - 1
            moves.append(Move(player, board.exit, last_offset))
            return moves

        for i in range(count):
            pos = here[i]
            others = occupied & ~masks[i][pos]
            for target in (pos - 1, pos + 1):
                if not 0 <= target < len(masks[i]) or masks[i][target] & others:
                    continue
                new_key = key + ((target - pos) << (3 * i))
                if new_key in parents:
                    continue
                # Same rule as 2022: cursor behind the piece -> grab the near end.
                head_x, head_y = board.cell(i, pos, 0)
                behind = cx <= head_x if board.step[i] == 1 else cy <= head_y
                offset = 0 if behind else lengths[i] - 1
                x, y = board.cell(i, pos, offset)
                new_cost = cost + abs(cx - x) + abs(cy - y) + 1
                parents[new_key] = (key, Move(i, target, offset))
                order += 1
                new_cursor = board.cell(i, target, offset)
                heappush(heap, (new_cost, order, new_key, new_cursor))
    return []
