"""End to end: each iteration can still be replayed against the real game logic."""

import pytest

from rushhour.bench import run
from rushhour.registry import VERSIONS
from solvers.v1_bitboard.executor import Agent, Move

LEVELS = [1, 2, 3, 4, 5, 6]


@pytest.mark.parametrize("name", VERSIONS)
def test_every_iteration_still_plays(name):
    result = run(name, seed=3, compute_scale=0, levels=LEVELS, max_ticks=3000)
    assert result.finished, f"{name} stopped after {result.levels_completed} levels"


def test_logical_replays_are_deterministic():
    first = run("v5-w2", seed=7, compute_scale=0, levels=LEVELS)
    second = run("v5-w2", seed=7, compute_scale=0, levels=LEVELS)
    assert (first.ticks, first.level_ticks) == (second.ticks, second.level_ticks)


def test_best_version_beats_the_original():
    ticks = {name: run(name, seed=2, compute_scale=0, levels=LEVELS).ticks for name in ("v0", "v7")}
    assert ticks["v7"] <= ticks["v0"]


def test_agent_releases_the_wrong_piece_before_moving_on():
    agent = Agent(lambda board, positions, cursor: [Move(0, 2, 0)])
    state = {"level": 1, "grid": "01 BoooBAAoCoooCooo 0", "cursor": (0, 0), "selected": "B"}
    assert agent.act(state) == " "
