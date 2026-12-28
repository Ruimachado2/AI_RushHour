# Iterations

Replay any of them with `python -m rushhour.bench <name>` or, except for the v0 search
variants, live with `python -m rushhour.play <name>`. Numbers are in
[benchmarks.md](benchmarks.md); reasons are in [decisions.md](decisions.md).

## v0: the 2022 submission

[`solvers/v0_original`](../solvers/v0_original), unchanged. A* with a blocking-cars
heuristic on boards of side 7 and up (distance to exit on smaller ones), cost = cursor
travel + 1, one cell per move.

Variants of the same code: `v0-uniform`, `v0-breadth`, `v0-greedy`. In these replays
uniform-cost, the best in the 2022 tests, is the slowest: its search alone takes minutes.

## v1: same idea, faster engine

[`v1_bitboard`](../solvers/v1_bitboard)

* Board stored as one small integer per car; occupancy as a bit mask.
* Binary heap instead of sorting the whole open list after every expansion.
* Keeps the 2022 cost model, but as plain uniform-cost and with the real cursor position.
* New executor that drops finished moves and replans when the next one is blocked.

**Result:** search drops from about 33 s to 4.5 s. 3.7 % fewer ticks. Without random
moves and thinking time it presses almost as many keys as v0, so the gain is speed.

## v2: minimise key presses

[`v2_keystroke`](../solvers/v2_keystroke)

* The state includes the cursor cell.
* One edge moves a car any number of cells; its cost is exactly the keys needed.
* The goal is the red car at the exit.
* A* with a lower bound: each car in the way needs a select, some cells and a release.

**Result:** the fewest keys of any version (tested against brute force on small levels),
but the search is so large that it loses overall. Kept as the yardstick.

## v3: ignore stale states

v2's planner; after thinking, the agent skips to the newest state.

**Result:** inconclusive. In two single runs it was once 4.5 % better and once 3 % worse
than v2; search time noise is larger than the effect.

## v4: weighted A*

`v4-w1.5`, `-w2`, `-w3`, `-w5`: v3 with the lower bound multiplied by a weight.

**Result:** searches get shorter and totals improve, up to a point (w=3 was best), but
the state space is still too big.

## v5: one label per board

[`v5_board_labels`](../solvers/v5_board_labels)

* Each board is kept once, with the cheapest way found to reach it, instead of once per
  cursor position.
* Occupancy is carried with the node and the estimate is cheaper.

**Result:** the breakthrough. About 5 s of thinking and within 1.1 % of the optimal key
count. `v5-w2` is the reference for later versions; it is also the version checked
against the real server.

## v6: choose where to grab

[`v6_grip`](../solvers/v6_grip)

A dynamic programme over the finished plan picks which cell of each car to grab.

**Result:** rejected. No measurable difference: grabbing the nearest cell was already
right.

## v7: replan after random moves (fastest)

[`v7_replan`](../solvers/v7_replan)

v6, but any random move triggers a new search, not only one that blocks the plan.

**Result:** fewest ticks on average on a fast, idle machine, by a small margin (about 0.4 % over v5-w2 on an
idle machine). It buys fewer keys with more thinking, so on a slower machine the
advantage disappears.

## v8: re-solve exactly over the cars that matter

[`v8_polish`](../solvers/v8_polish)

v5-w2 finds a plan, then v2's exact search runs again with every car the plan never moves
turned into a wall.

**Result:** rejected. With no time limit it needs 11 126 keys over all levels, against
11 127 for the exact search and 11 250 for v5-w2. Searching costs far more than it saves.

## v9: one label per board and car just moved

[`v9_piece_labels`](../solvers/v9_piece_labels)

**Result:** rejected. 11 160 keys, but about a minute of search.

## v10: press first, think afterwards

[`v10_press_first`](../solvers/v10_press_first)

v7, except that when the current plan still works, its next key is sent before the new
search starts.

**Result:** matches v7 when searches fit inside a tick, and loses fewer ticks when they
do not.

