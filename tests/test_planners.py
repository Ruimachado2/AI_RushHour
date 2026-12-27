"""Every planner must produce legal plans, and the exact one must be truly optimal."""

from heapq import heappop, heappush

import pytest

from rushhour.registry import VERSIONS
from solvers.v1_bitboard.board import Board

PLANNERS = {name: v.planner for name, v in VERSIONS.items() if v.planner is not None}
SMALL_LEVELS = [1, 2, 3, 4, 6, 33]


def keys_to_execute(board, positions, cursor, moves):
    """Replay a plan, checking legality, and count the key presses it takes."""
    positions, cursor, keys, held = list(positions), tuple(cursor), 0, None
    for move in moves:
        assert board.is_free_path(move.piece, positions, move.target), f"illegal {move}"
        if held != move.piece:
            x, y = board.cell(move.piece, positions[move.piece], move.offset)
            keys += abs(cursor[0] - x) + abs(cursor[1] - y) + 1 + (held is not None)
        keys += abs(move.target - positions[move.piece])
        positions[move.piece] = move.target
        cursor = board.cell(move.piece, move.target, move.offset)
        held = move.piece
    assert positions[board.player] == board.exit, "red car did not reach the exit"
    return keys


def fewest_keys(grid, cursor):
    """Brute force: Dijkstra over single key presses, exactly as the game defines them."""
    board = Board(grid)
    start = (tuple(board.positions(grid)), tuple(cursor), None)
    queue, seen, order = [(0, 0, start)], {start}, 0
    while queue:
        keys, _, state = heappop(queue)
        positions, (x, y), held = state
        if positions[board.player] == board.exit:
            return keys
        cells = {
            board.cell(i, p, j): i for i, p in enumerate(positions) for j in range(board.length[i])
        }
        successors = []
        if held is not None:
            successors.append((positions, (x, y), None))
        elif (x, y) in cells:
            successors.append((positions, (x, y), cells[x, y]))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if not (0 <= x + dx < board.size and 0 <= y + dy < board.size):
                continue
            if held is None:
                successors.append((positions, (x + dx, y + dy), None))
            elif (board.step[held] == 1) == (dy == 0):
                target = positions[held] + dx + dy
                if 0 <= target < len(board.masks[held]) and board.is_free_path(
                    held, positions, target
                ):
                    moved = (*positions[:held], target, *positions[held + 1 :])
                    successors.append((moved, (x + dx, y + dy), held))
        for successor in successors:
            if successor not in seen:
                seen.add(successor)
                order += 1
                heappush(queue, (keys + 1, order, successor))
    return None


def solve(planner, grid):
    board = Board(grid)
    cursor = (board.size // 2, board.size // 2)
    positions = board.positions(grid)
    moves = planner(board, positions, cursor)
    return keys_to_execute(board, positions, cursor, moves)


@pytest.mark.parametrize("name", PLANNERS)
def test_plan_is_legal_and_reaches_the_exit(name, levels):
    for number in SMALL_LEVELS:
        solve(PLANNERS[name], levels[number - 1])


@pytest.mark.parametrize("number", SMALL_LEVELS)
def test_v2_uses_the_fewest_possible_keys(number, levels):
    grid = levels[number - 1]
    size = Board(grid).size
    assert solve(PLANNERS["v2"], grid) == fewest_keys(grid, (size // 2, size // 2))


@pytest.mark.parametrize("number", SMALL_LEVELS)
def test_later_planners_stay_close_to_optimal(number, levels):
    optimum = solve(PLANNERS["v2"], levels[number - 1])
    assert solve(PLANNERS["v5-w2"], levels[number - 1]) <= optimum * 1.25
