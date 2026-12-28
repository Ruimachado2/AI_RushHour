# AI Rush Hour

An agent that plays [Rush Hour](https://en.wikipedia.org/wiki/Rush_Hour_(puzzle)) through
a cursor, one key every 0.1 s, while random moves disturb the board. The goal: **finish
all 57 levels as fast as possible**.

Originally an Artificial Intelligence course project at Universidade de Aveiro (2022) by
Marco Almeida (103440) and Rui Machado (65081). Every iteration since is kept in the
repository and can be replayed.

## Results

| | Ticks (mean of 5 seeds) | Game time |
| --- | ---: | ---: |
| 2022 submission (`v0`) | 12 465 | 20:46 |
| Fastest version (`v7`) | 11 462 | 19:06 |

8 % faster. On a slower machine v7 loses its narrow lead to `v5-w2` and `v10`. See
[benchmarks](docs/benchmarks.md) for how this was measured.

## Setup

Python 3.10 or newer. Everything is installed in a virtual environment inside the project.

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\Activate.ps1
```

```powershell
pip install -r requirements-dev.txt
```

On Linux or macOS, activate with `source .venv/bin/activate`.

## Replay any iteration

Simulated, much faster than real time:

```powershell
python -m rushhour.bench v0 v7 --seeds 1 2 3
```

Live, with graphics, in three terminals:

```powershell
python engine/server.py --seed 1
```

```powershell
python engine/viewer.py
```

```powershell
python -m rushhour.play v7
```

To play by hand instead, run `python engine/client.py` and use the arrows and space.
Run the server, viewer and client from the project folder.

## Develop

```powershell
pytest
```

```powershell
ruff format .
```

```powershell
ruff check .
```

`solvers/v0_original` is excluded from formatting and linting on purpose.

## Documentation

* [The game and what the clock counts](docs/game-and-clock.md)
* [Iterations: what changed in each version](docs/iterations.md)
* [Benchmarks](docs/benchmarks.md)
* [Decision log](docs/decisions.md)
* [Architecture, and how to add an iteration](docs/architecture.md)
* [Original report and presentation (Portuguese)](docs/original/)
