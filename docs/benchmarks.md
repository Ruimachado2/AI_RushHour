# Benchmarks

All levels = 57. One tick = one key = 0.1 s of game time. Lower is better. Every run below
finished all levels. Raw data, including ticks per level, is in [`results/`](results/).

## Headline: five random-move seeds, idle machine

`python -m rushhour.bench v0 v1 v5-w2 v6 v7 --seeds 1 2 3 4 5`

| Version | Mean ticks | Range | Game time | Thinking | vs v0 |
| --- | ---: | ---: | ---: | ---: | ---: |
| v0 (2022) | 12 465 | 12 414 – 12 531 | 20:46 | 33 s | |
| v1 | 12 008 | 11 935 – 12 083 | 20:01 | 4.5 s | −3.7 % |
| v5-w2 | 11 503 | 11 467 – 11 545 | 19:10 | 4.8 s | −7.7 % |
| v6 | 11 525 | 11 454 – 11 580 | 19:13 | 4.9 s | −7.5 % |
| **v7** | **11 462** | 11 428 – 11 506 | **19:06** | 7.2 s | **−8.0 %** |

## Against the real server

One game each, `--seed 1`, real websockets, both running at the same time.

| Version | Score | Ticks |
| --- | ---: | ---: |
| v0 (2022) | 1 558 027 | 12 735 |
| v5-w2 | 1 559 218 | 11 550 (−9.3 %) |

The simulator gave 11 545 for v5-w2 with the same seed. v7 has not been run live.

## The machine matters, mostly for v0

v0 spends much of its time searching, so its total moves with machine speed and load.
Across the sessions on the same computer, v0 with seed 1 gave:

| Thinking | Ticks |
| ---: | ---: |
| 33 s | 12 438 |
| 66 s | 12 649 |
| 89 s | 12 976 |
| 143 s | 13 618 |

The advantage of the new versions is therefore **about 8 % at the least** here, and larger
on a slower or busy machine.

## Every version, one seed

`python -m rushhour.bench --seeds 1`, in a session where the machine was slower than in
the headline table (v0 needed 66 s of thinking). Compare rows with each other only.
One seed is not enough to separate versions that are less than about 1 % apart.

| Version | Ticks | Thinking |
| --- | ---: | ---: |
| v0 | 12 649 | 67 s |
| v0-uniform | 18 307 | 639 s |
| v0-breadth | 14 027 | 64 s |
| v0-greedy | 14 374 | 72 s |
| v1 | 12 125 | 16 s |
| v2 | 13 359 | 199 s |
| v3 | 12 755 | 142 s |
| v4-w1.5 | 12 457 | 108 s |
| v4-w2 | 12 297 | 94 s |
| v4-w3 | 12 124 | 74 s |
| v4-w5 | 12 343 | 75 s |
| v5 | 11 526 | 7.6 s |
| v5-w1.5 | 11 513 | 6.2 s |
| v5-w2 | 11 544 | 5.3 s |
| v5-w3 | 11 534 | 4.9 s |
| v5-w5 | 11 626 | 5.2 s |
| v6 | 11 484 | 4.8 s |
| v7 | 11 455 | 7.4 s |

## Key presses only: no random moves, no thinking time

`python -m rushhour.bench v0 v1 v5 v5-w2 v6 v2 --logical --no-crazy`

| Version | Ticks | Above optimum |
| --- | ---: | ---: |
| v2 (exact) | 11 127 | 0 |
| v5 | 11 211 | 0.8 % |
| v5-w2 | 11 251 | 1.1 % |
| v6 | 11 251 | 1.1 % |
| v1 | 11 801 | 6.1 % |
| v0 | 11 883 | 6.8 % |

v2 gives the fewest keys for each level taken on its own, starting with the cursor in the
middle. So about 11 100 ticks is the floor without help from random moves.

## The three best over twenty seeds

`python -m rushhour.bench v5-w2 v6 v7 --logical --seeds 1 ... 20`: key presses only,
thinking time added afterwards at 10 ticks per second. That overstates the cost, since a
search shorter than a tick is free; treat the total as an upper bound.

| Version | Ticks, keys only | Thinking | Total | Difference in keys from v5-w2 |
| --- | ---: | ---: | ---: | ---: |
| v5-w2 | 11 475 | 5.0 s | 11 525 | |
| v6 | 11 484 | 5.0 s | 11 534 | +9 ± 10 (noise) |
| v7 | 11 441 | 7.0 s | 11 511 | −34 ± 11 (fewer on 15 of 20 seeds) |

(± is one standard error.)

## v8 to v10, three seeds, slower machine

`python -m rushhour.bench v5-w2 v7 v8 v9 v10 --seeds 1 2 3`. "Lost" counts ticks that
went by while the agent was still searching.

| Version | Mean ticks | Lost to thinking | Search |
| --- | ---: | ---: | ---: |
| v10 | 11 517 | 62 | 12 s |
| v5-w2 | 11 527 | 39 | 8 s |
| v7 | 11 585 | 114 | 18 s |
| v9 | 11 985 | 644 | 69 s |
| v8 | 13 027 | 1 613 | 166 s |

v5-w2, v7 and v10 are within 1 % of each other, and their order depends on the machine.

## How much is left

The exact search with thinking time ignored and no extra replanning (`v3 --logical`,
seeds 1 to 3) averages 11 454 ticks, about the same as v7 gets by replanning. Combining
both could save perhaps another 1 %.

