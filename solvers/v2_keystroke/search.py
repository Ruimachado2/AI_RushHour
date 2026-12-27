"""v2 planner: search for the fewest *key presses*, which is what the clock counts.

One game tick accepts one key, so solving fast means pressing as few keys as possible.

* A state is (board, cursor cell) - where the cursor is left matters for the next move.
* An edge is a whole move of one piece by any number of cells, costing exactly
  ``cursor travel + 1 (select) + cells + 1 (release)``. The last move needs no release,
  which is the same constant for every solution and therefore ignored.
* The goal is the red car *at* the exit, so the final drive is part of the optimisation.
* A* with an admissible lower bound: every car in the red car's way costs at least one
  select, the cells needed to clear the row and one release.

``weight`` > 1 makes the search greedier (used from v4): it finds a plan sooner that may
need a few more keys.
"""

from __future__ import annotations

from solvers.v1_bitboard.board import Board, pack, unpack
from solvers.v1_bitboard.executor import Move


def _blockers(board: Board):
    """For each other piece crossing the exit row: (piece, cells-to-clear per position)."""
    player, size = board.player, board.size
    row = board.base[player] // size
    result = []
    for i, step in enumerate(board.step):
        if step != size:
            continue
        x, length = board.base[i], board.length[i]
        needed = []
        for pos in range(size - length + 1):
            if not pos <= row < pos + length:
                needed.append(0)
                continue
            options = []
            up, down = row - length, row + 1
            if up >= 0 and not _wall_between(board, x, up, pos + length):
                options.append(pos - up)
            if down <= size - length and not _wall_between(board, x, pos, down + length):
                options.append(down - pos)
            needed.append(min(options, default=0))
        result.append((i, x, needed))
    return result


def _wall_between(board: Board, x: int, first_row: int, end_row: int) -> bool:
    return any(board.walls >> (y * board.size + x) & 1 for y in range(first_row, end_row))


def plan(board: Board, positions, cursor, weight: float = 1.0) -> list[Move]:
    count, size, player = len(board.letters), board.size, board.player
    masks, goal = board.masks, board.exit
    blockers = _blockers(board)
    pieces = [(i, masks[i], len(masks[i]), board.length[i]) for i in range(count)]
    # cells[i][p]: cell index of each of the piece's cells at position p
    cells = [
        [
            [board.base[i] + (p + j) * board.step[i] for j in range(board.length[i])]
            for p in range(len(masks[i]))
        ]
        for i in range(count)
    ]
    travel = [
        [abs(a % size - b % size) + abs(a // size - b // size) for b in range(size * size)]
        for a in range(size * size)
    ]
    player_row = board.base[player] // size

    def estimate(key: int, at: int) -> int:
        pos = (key >> (3 * player)) & 7
        total = goal - pos + 1  # select the red car and drive it out
        nearest = None
        front = pos + board.length[player]
        for i, x, needed in blockers:
            where = (key >> (3 * i)) & 7
            cells_needed = needed[where]
            if cells_needed and x >= front:
                total += cells_needed + 2
                gap = player_row - where
                length = board.length[i]
                dy = -gap if gap < 0 else max(0, gap - length + 1)
                distance = abs(at % size - x) + dy
                if nearest is None or distance < nearest:
                    nearest = distance
        if nearest is None:
            nearest = min(travel[at][c] for c in cells[player][pos])
        return total + nearest

    start_key = pack(positions)
    start_cursor = cursor[1] * size + cursor[0]
    start = start_key << 6 | start_cursor
    best = {start: 0}
    parents: dict[int, tuple] = {start: None}
    # Costs are small integers, so a list of stacks beats a binary heap.
    buckets: list[list] = [[] for _ in range(64)]
    first = int(weight * estimate(start_key, start_cursor))
    while first >= len(buckets):
        buckets.append([])
    buckets[first].append((0, start))
    current = 0

    while True:
        while current < len(buckets) and not buckets[current]:
            current += 1
        if current == len(buckets):
            return []
        cost, state = buckets[current].pop()
        if cost > best[state]:
            continue
        key, at = state >> 6, state & 63
        here = unpack(key, count)
        if here[player] == goal:
            moves = []
            while parents[state] is not None:
                state, move = parents[state]
                moves.append(move)
            moves.reverse()
            return moves

        occupied = board.occupancy(here)
        distances = travel[at]
        for i, mask, positions_count, _length in pieces:
            pos = here[i]
            others = occupied & ~mask[pos]
            shift = 3 * i
            piece_cells = cells[i]
            for direction in (-1, 1):
                target = pos + direction
                while 0 <= target < positions_count and not mask[target] & others:
                    slid = direction * (target - pos)
                    new_key = key + ((target - pos) << shift)
                    for offset, held in enumerate(piece_cells[pos]):
                        cursor_after = piece_cells[target][offset]
                        new_state = new_key << 6 | cursor_after
                        new_cost = cost + distances[held] + slid + 2
                        if new_cost >= best.get(new_state, 1 << 30):
                            continue
                        best[new_state] = new_cost
                        parents[new_state] = (state, Move(i, target, offset))
                        priority = new_cost + int(weight * estimate(new_key, cursor_after))
                        while priority >= len(buckets):
                            buckets.append([])
                        buckets[priority].append((new_cost, new_state))
                        # The bound is not consistent: a child may rank below its parent.
                        if priority < current:
                            current = priority
                    target += direction
