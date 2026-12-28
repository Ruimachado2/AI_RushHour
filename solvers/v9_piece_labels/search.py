"""v9 planner: one label per (board, car just moved).

Between v5 (one label per board: fast, loses some keys) and v2 (one per board and cursor
cell: exact, slow). Where the cursor is left is mostly decided by *which car* was moved
last, so keeping one entry per such pair keeps the alternatives that matter. Both ends of
that car are still tried as grab cells.
"""

from __future__ import annotations

from solvers.v1_bitboard.board import Board, pack
from solvers.v1_bitboard.executor import Move
from solvers.v2_keystroke.search import _blockers


def plan(board: Board, positions, cursor, weight: float = 1.0) -> list[Move]:
    size, player, goal = board.size, board.player, board.exit
    count = len(board.letters)
    front_length = board.length[player]
    player_row = board.base[player] // size
    travel = [
        [abs(a % size - b % size) + abs(a // size - b // size) for b in range(size * size)]
        for a in range(size * size)
    ]
    pieces = [
        (
            i,
            3 * i,
            board.masks[i],
            len(board.masks[i]),
            [
                tuple(board.base[i] + (p + j) * board.step[i] for j in range(board.length[i]))
                for p in range(len(board.masks[i]))
            ],
        )
        for i in range(count)
    ]
    player_cells = pieces[player][4]
    blockers = []
    for i, x, needed in _blockers(board):
        length = board.length[i]
        rows = []
        for where in range(len(needed)):
            gap = player_row - where
            rows.append(-gap if gap < 0 else max(0, gap - length + 1))
        blockers.append((3 * i, x, needed, rows))

    # board key -> (cars in the way, their keys, red car position): shared by all cursors
    fixed: dict[int, tuple] = {}

    def estimate(key: int, at: int) -> int:
        known = fixed.get(key)
        if known is None:
            pos = (key >> (3 * player)) & 7
            total = goal - pos + 1
            front = pos + front_length
            ahead = []
            for shift, x, needed, rows in blockers:
                where = (key >> shift) & 7
                if needed[where] and x >= front:
                    total += needed[where] + 2
                    ahead.append((x, rows[where]))
            known = fixed[key] = (total, ahead, pos)
        total, ahead, pos = known
        if not ahead:
            distances = travel[at]
            return total + min(distances[c] for c in player_cells[pos])
        column = at % size
        nearest = 99
        for x, row_distance in ahead:
            distance = (column - x if column > x else x - column) + row_distance
            if distance < nearest:
                nearest = distance
        return total + nearest

    start = pack(positions)
    start_cursor = cursor[1] * size + cursor[0]
    root = start << 5 | count
    best = {root: 0}
    parents: dict[int, tuple] = {root: None}
    buckets: list[list] = [[] for _ in range(64)]
    first = int(weight * estimate(start, start_cursor))
    while first >= len(buckets):
        buckets.append([])
    buckets[first].append((0, root, start_cursor, board.occupancy(positions)))
    current = 0

    while True:
        while current < len(buckets) and not buckets[current]:
            current += 1
        if current == len(buckets):
            return []
        cost, label, at, occupied = buckets[current].pop()
        if cost > best[label]:
            continue
        key = label >> 5
        if (key >> (3 * player)) & 7 == goal:
            moves = []
            while parents[label] is not None:
                label, move = parents[label]
                moves.append(move)
            moves.reverse()
            return moves

        distances = travel[at]
        last = label & 31
        for i, shift, mask, positions_count, cells in pieces:
            if i == last:
                continue  # one edge already slides any distance
            pos = (key >> shift) & 7
            others = occupied ^ mask[pos]
            held = cells[pos]
            ends = (0, len(held) - 1)
            for direction in (-1, 1):
                target = pos + direction
                while 0 <= target < positions_count and not mask[target] & others:
                    new_key = key + ((target - pos) << shift)
                    slid = direction * (target - pos)
                    new_label = new_key << 5 | i
                    cells_after = cells[target]
                    chosen = None
                    for j in ends:
                        new_cost = cost + distances[held[j]] + slid + 2
                        if new_cost >= best.get(new_label, 1 << 30):
                            continue
                        cursor_after = cells_after[j]
                        priority = new_cost + int(weight * estimate(new_key, cursor_after))
                        # Of the two ends, keep the one that looks best from here.
                        if chosen is None or priority < chosen[0]:
                            chosen = (priority, new_cost, cursor_after, j)
                    if chosen is not None:
                        priority, new_cost, cursor_after, j = chosen
                        best[new_label] = new_cost
                        parents[new_label] = (label, Move(i, target, j))
                        while priority >= len(buckets):
                            buckets.append([])
                        buckets[priority].append(
                            (new_cost, new_label, cursor_after, others | mask[target])
                        )
                        if priority < current:
                            current = priority
                    target += direction
