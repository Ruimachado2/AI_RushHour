"""v5 planner: v2's exact key-press cost, but only one label per board.

v2 treats "same board, cursor somewhere else" as different states, which multiplies the
search space by up to the number of cells. Here a board is kept once, with the cheapest
way found to reach it (and the cursor position that came with it). That can miss a
solution a few keys shorter, in exchange for a far smaller search.

Also faster per node than v2: occupancy travels with the node instead of being rebuilt,
and the board part of the estimate is computed once per board.
"""

from __future__ import annotations

from solvers.v1_bitboard.board import Board, pack
from solvers.v1_bitboard.executor import Move
from solvers.v2_keystroke.search import _blockers


def plan(board: Board, positions, cursor, weight: float = 1.0) -> list[Move]:
    size, player, goal = board.size, board.player, board.exit
    count = len(board.letters)
    masks = board.masks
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
            masks[i],
            len(masks[i]),
            [
                tuple(board.base[i] + (p + j) * board.step[i] for j in range(board.length[i]))
                for p in range(len(masks[i]))
            ],
        )
        for i in range(count)
    ]
    player_cells = pieces[player][4]
    # per blocker: column, cells to clear and cursor rows-distance, by position
    blockers = []
    for i, x, needed in _blockers(board):
        length = board.length[i]
        rows = []
        for where in range(len(needed)):
            gap = player_row - where
            rows.append(-gap if gap < 0 else max(0, gap - length + 1))
        blockers.append((3 * i, x, needed, rows))

    def estimate(key: int, at: int) -> int:
        pos = (key >> (3 * player)) & 7
        total = goal - pos + 1
        column = at % size
        nearest = 99
        front = pos + front_length
        for shift, x, needed, rows in blockers:
            where = (key >> shift) & 7
            cells_needed = needed[where]
            if cells_needed and x >= front:
                total += cells_needed + 2
                distance = (column - x if column > x else x - column) + rows[where]
                if distance < nearest:
                    nearest = distance
        if nearest == 99:
            nearest = min(travel[at][c] for c in player_cells[pos])
        return total + nearest

    start = pack(positions)
    start_cursor = cursor[1] * size + cursor[0]
    best = {start: 0}
    parents: dict[int, tuple] = {start: None}
    buckets: list[list] = [[] for _ in range(64)]
    first = int(weight * estimate(start, start_cursor))
    while first >= len(buckets):
        buckets.append([])
    buckets[first].append((0, start, start_cursor, board.occupancy(positions)))
    current = 0

    while True:
        while current < len(buckets) and not buckets[current]:
            current += 1
        if current == len(buckets):
            return []
        cost, key, at, occupied = buckets[current].pop()
        if cost > best[key]:
            continue
        if (key >> (3 * player)) & 7 == goal:
            moves = []
            while parents[key] is not None:
                key, move = parents[key]
                moves.append(move)
            moves.reverse()
            return moves

        distances = travel[at]
        for i, shift, mask, positions_count, cells in pieces:
            pos = (key >> shift) & 7
            here = mask[pos]
            others = occupied ^ here
            held = cells[pos]
            for direction in (-1, 1):
                target = pos + direction
                while 0 <= target < positions_count and not mask[target] & others:
                    new_key = key + ((target - pos) << shift)
                    slid = direction * (target - pos)
                    known = best.get(new_key, 1 << 30)
                    # Cheapest way to grab the piece for this move.
                    offset, travelled = 0, distances[held[0]]
                    for j in range(1, len(held)):
                        if distances[held[j]] < travelled:
                            offset, travelled = j, distances[held[j]]
                    new_cost = cost + travelled + slid + 2
                    if new_cost < known:
                        best[new_key] = new_cost
                        cursor_after = cells[target][offset]
                        parents[new_key] = (key, Move(i, target, offset))
                        priority = new_cost + int(weight * estimate(new_key, cursor_after))
                        while priority >= len(buckets):
                            buckets.append([])
                        buckets[priority].append(
                            (new_cost, new_key, cursor_after, others | mask[target])
                        )
                        if priority < current:
                            current = priority
                    target += direction
