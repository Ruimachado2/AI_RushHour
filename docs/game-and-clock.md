# The game and what the clock counts

Every decision in this project follows from these rules, all taken from
[`engine/game.py`](../engine/game.py).

| Rule | Consequence for a solver |
| --- | --- |
| The server advances one **tick** every 0.1 s and accepts **one key per tick**. | Time to solve = number of ticks. |
| Keys are `w a s d` (move the cursor, or the selected car) and space (select / release). | Cursor travel and selecting cost as much as moving cars. |
| A car only moves along its own axis, one cell per key. | A long slide of one car is cheap: one select, then one key per cell. |
| A level is won the moment the red car `A` touches the right edge. | The last move needs no release. |
| Every 10th tick a random car is pushed one cell, if it can (the *crazy step*). | A plan can be spoiled, or helped, at any time. |
| The server does not wait for the agent. | A search costs the whole ticks it overruns. One shorter than a tick is free. |
| A level times out after `movements + 600` ticks. | Not a concern for any current version. |

So, for a whole game:

    ticks = keys pressed + ticks spent thinking + ticks lost to random moves

The score is `sum(2 × movements of each completed level) − ticks`, roughly. The first
term is fixed by `levels.txt`, so beating a score is the same as using fewer ticks.
(One quirk: the ticks of the very last level are subtracted twice.)

## How time is measured here

[`rushhour/sim.py`](../rushhour/sim.py) drives the real `Game` class without sleeping.
Only the network is simulated: unread states queue up like on a websocket, and the
agent's measured thinking time is converted into ticks with no key press.

* Results depend a little on the machine, because thinking time is real.
* `--logical` ignores thinking time; runs are then deterministic for a given seed.
* `--seeds` picks the random-move sequence. The same seed does not give two different
  solvers identical random moves, because the choice depends on the board.
* The simulator does not model network latency.
