"""Every iteration of the solver, by name. Once published, an entry is never changed."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from rushhour import original
from rushhour.sim import GameOver
from solvers.v1_bitboard import search as v1_search
from solvers.v1_bitboard.executor import Agent
from solvers.v2_keystroke import search as v2_search
from solvers.v5_board_labels import search as v5_search
from solvers.v6_grip import search as v6_search
from solvers.v7_replan.executor import ReplanningAgent
from solvers.v8_polish import search as v8_search
from solvers.v9_piece_labels import search as v9_search
from solvers.v10_press_first.executor import PressFirstAgent


@dataclass(frozen=True)
class Version:
    name: str
    summary: str
    planner: object = None  # None means the original 2022 code
    strategy: str | None = None  # only for the original
    drop_stale: bool = False
    agent: type = Agent

    def play(self, socket):
        """Play a whole game on ``socket`` (simulated or real)."""
        if self.planner is None:
            original.run(socket, self.strategy)
        else:
            import asyncio

            asyncio.run(self.play_async(socket))

    async def play_async(self, socket):
        import json

        agent = self.agent(self.planner)
        await socket.send(json.dumps({"cmd": "join", "name": self.name}))
        try:
            while True:
                state = json.loads(await socket.recv())
                if self.drop_stale:
                    while socket.pending_states():
                        state = json.loads(await socket.recv())
                if "highscores" in state:
                    return
                key = agent.act(state)
                if key:
                    await socket.send(json.dumps({"cmd": "key", "key": key}))
                if hasattr(agent, "after_send"):
                    agent.after_send()
        except GameOver:
            return


_ALL = [
    Version("v0", "2022 submission as committed (A*, blocking-cars heuristic)"),
    Version(
        "v0-uniform", "2022 code, uniform-cost search (best in the report)", strategy="uniform"
    ),
    Version("v0-breadth", "2022 code, breadth-first search", strategy="breadth"),
    Version("v0-greedy", "2022 code, greedy search", strategy="greedy"),
    Version("v1", "2022 cost model on a bitboard engine", v1_search.plan),
    Version("v2", "optimal key presses (A* over board + cursor)", v2_search.plan),
    Version("v3", "v2 + ignore stale states after thinking", v2_search.plan, drop_stale=True),
    *[
        Version(
            f"v4-w{w}",
            f"v3 + weighted A* (w={w})",
            partial(v2_search.plan, weight=w),
            drop_stale=True,
        )
        for w in (1.5, 2, 3, 5)
    ],
    Version("v5", "v3 + one label per board", v5_search.plan, drop_stale=True),
    *[
        Version(
            f"v5-w{w}", f"v5 weighted (w={w})", partial(v5_search.plan, weight=w), drop_stale=True
        )
        for w in (1.5, 2, 3, 5)
    ],
    Version("v6", "v5-w2 + best grab cell per move", v6_search.plan, drop_stale=True),
    Version(
        "v7",
        "v6 + replan after every random move",
        v6_search.plan,
        drop_stale=True,
        agent=ReplanningAgent,
    ),
    Version(
        "v8", "v5-w2, then exact search over the cars it moved", v8_search.plan, drop_stale=True
    ),
    Version("v9", "one label per (board, car just moved)", v9_search.plan, drop_stale=True),
    Version(
        "v10",
        "v7, but send the key before replanning",
        v6_search.plan,
        drop_stale=True,
        agent=PressFirstAgent,
    ),
]

VERSIONS = {version.name: version for version in _ALL}
