# Decision log

Each entry says what was decided, why, and whether it held up when measured. The goal
behind all of them: **solve the whole game in as few ticks as possible**.

## 2022: the original submission

Reconstructed from the code, the [report](original/latex_report_A4.pdf) and the
[presentation](original/presentation.pdf) by Marco Almeida and Rui Machado. The git
history has a single code commit, so experiments that were not left in the code cannot
be replayed.

| # | Decision | Reason given | Verdict today |
| --- | --- | --- | --- |
| D1 | Separate search tree, problem domain and agent. | Structure taught in the course. | Kept: planner and executor are still separate. |
| D2 | The goal of the search is "red car unblocked", not "red car at the exit". | Shorter searches. | Changed in v2: the final drive belongs in the optimisation. |
| D3 | A board is compared and stored as a string. | 4-5× faster than comparing `Map` objects. | Right direction; v1 goes further (integers and bit masks). |
| D4 | Optimise hot functions found with a profiler; keep the `Map` class for readability. | Tuples would be faster but harder to read. | Object creation and list sorting stayed the bottleneck (v1). |
| D5 | Cost = cursor travel to the piece + 1. | Cursor moves are what take time. | Right idea, but select and release were not counted (v2). |
| D6 | Three heuristics: distance to exit, blocking cars, blocking cars that are stuck. | Expand fewer nodes. | The report found little gain. v2 uses a tighter bound. |
| D7 | A plan is a list of (car, **target position**), not (car, direction). | Absorbs random moves of that car; already-done moves are skipped. | Excellent. Every later version keeps it. |
| D8 | Replan only when the next move has become impossible. | Searching is expensive. | Right in 2022. With fast search, always replanning is slightly better (v7). |
| D9 | Strategy: uniform-cost gave the best score (report); the committed agent runs A*. | Best solutions in cursor moves. | Both can be replayed (`v0`, `v0-uniform`). |

### Found while replaying the original

These were noticed by reading and running the 2022 code. It is left untouched so that
v0 stays an exact replay.

1. **The search never knew where the cursor was.** `SearchTree` builds its root with
   `SearchNode(problem.initial, None, 0, 0, cursor)`; the fifth parameter of
   `SearchNode` is `heuristic`, not `cursor`. So every search assumed the cursor was at
   (0, 0).
2. **Old states are replayed after a search.** While searching, the server keeps sending
   states. The agent then works through the backlog one by one, pressing keys based on
   boards that are no longer current.
3. **The reported best score does not match.** The report says about 539 466. The same
   code committed to the repository finishes all 57 levels here with about 1 557 000.
   The report may predate the final code or level set; the repository cannot tell. The
   comparisons here therefore use the replay of v0, not the number in the report.

## 2026: beating it

| # | Decision | Reason | Outcome |
| --- | --- | --- | --- |
| D10 | Measure in ticks, using the real game class, faster than real time. | A full game takes about 20 minutes live; experiments need seconds. | Adopted. |
| D11 | Keep every version runnable and never edit a published one. | Any result can be replayed and compared. | Adopted. |
| D12 | Stay with pure Python, no solutions precomputed or cached between games. | A fair comparison; in the course the levels are not known in advance. | Adopted. |
| D13 | Board = one small integer per car, occupancy = bit mask, `heapq` instead of re-sorting. | Search time is lost game time. | **v1**: search 7-10× faster. |
| D14 | Count every key (travel, select, slide, release), slide many cells in one edge, goal at the exit. | Optimise the thing the clock measures. | **v2**: fewest keys, but far too slow to search. |
| D15 | After searching, drop the queued states and act on the newest. | Stale states cause wrong keys. | **v3**: effect too small to measure next to v2's search noise; kept, since acting on old data is never useful. |
| D16 | Weighted A*: accept slightly longer plans for much shorter searches. | Thinking time counts. | **v4**: compare in [benchmarks](benchmarks.md). |
| D17 | Keep one entry per board instead of one per (board, cursor). | The cursor multiplies the state space by up to 36-64×. | **v5**: the big win. |
| D18 | Weight 2 for v5 and later. | Weights 1 to 3 are within noise of each other; 2 searches quickly without losing keys. | Adopted (`v5-w2`). |
| D19 | Choose the grab cell of each car with hindsight. | The nearest cell might not be the best for the next move. | **v6**: rejected. Without random moves it needs exactly as many ticks as v5-w2. |
| D20 | Replan after every random move. | A random move can open a shortcut. | **v7**: adopted, narrowly. 34 ± 11 fewer key ticks over 20 seeds for about 2 s more thinking. |
| D21 | Re-solve the v5 plan exactly over only the cars it moves. | Those are nearly always the cars that matter. | **v8**: rejected. Reaches the optimal key count, but loses about 1 500 ticks to searching. |
| D22 | One label per (board, car just moved). | A middle ground between v5 and v2. | **v9**: rejected. Some keys saved, hundreds of ticks lost. |
| D23 | Send the key first, replan during the wait for the next state. | The wait is free time. | **v10**: kept as an alternative to v7. Equal on a fast machine, better on a slow one. |
| D24 | Use the spare part of the first tick to re-solve exactly. | It costs nothing. | Not built: within 0.09 s only 11 of 57 levels finish, saving 8 keys in total. |

## Ideas not tried

* A compiled search (C, Rust, Numba). It would make the exact search affordable, but
  stops being a like-for-like comparison with 2022.
* Following a quick first plan while a better one is computed in a second process. The
  most promising idea left in pure Python: up to about 100 keys could be saved, less in
  practice because random moves disturb the board in the meantime.
* Using the upcoming random move: not possible, the agent cannot know the server's seed.
