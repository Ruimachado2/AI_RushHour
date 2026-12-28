# Architecture

    engine/            course code: rules, server, viewer, keyboard client
    solvers/
      v0_original/     the 2022 submission, byte for byte
      v1_bitboard/     board model, executor, first fast planner
      v2_keystroke/    exact key-press planner (also v3 and v4)
      v5_board_labels/ one label per board (also v5-w*)
      v6_grip/         grab-cell optimisation on top of v5
      v7_replan/       executor that replans after random moves
      v8_polish/       exact re-solve over the cars that matter
      v9_piece_labels/ one label per (board, car just moved)
      v10_press_first/ executor that sends the key before replanning
    rushhour/
      registry.py      name -> how to build and run each iteration
      sim.py           headless simulator around engine/game.py
      original.py      runs v0 unmodified against any socket
      bench.py         command line benchmark
      play.py          command line agent for a real server
    tests/

## The two halves of an agent

* **Planner**: `planner(board, positions, cursor) -> [Move(piece, target, offset)]`.
  Pure function, no I/O.
* **Executor** (`Agent`): receives each game state, skips finished moves, asks the
  planner for a new plan when the next move is impossible, and returns one key.

A version is a planner plus a few switches in [`registry.py`](../rushhour/registry.py).

## Adding an iteration

1. Create `solvers/v11_something/`. Import from earlier folders if useful; do not edit
   them.
2. Add one `Version(...)` line to the registry. The tests pick it up.
3. Run `python -m rushhour.bench v7 v11 --seeds 1 2 3 4 5`.
4. Record the decision and its outcome in [decisions.md](decisions.md), adopted or not.

The folders that later versions import from (`v1_bitboard`, `v2_keystroke`,
`v5_board_labels`) are frozen too: a change there would silently change old results.
`tests/test_agents.py` checks that every version still finishes, and the planner tests
check that every plan is legal and that v2 really is optimal on small levels (against a
brute-force search over single key presses).
