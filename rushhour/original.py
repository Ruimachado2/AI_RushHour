"""Replay the untouched 2022 agent (solvers/v0_original) against any socket.

``student.py`` runs its main loop at import time and talks to ``websockets.connect``.
Rather than editing it, we hand it a fake ``websockets`` module and execute the file.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import runpy
import sys
from types import SimpleNamespace

from rushhour.sim import ROOT, GameOver

FOLDER = ROOT / "solvers" / "v0_original"


def run(socket, strategy: str | None = None):
    """Play a whole game. ``strategy`` overrides the hard-coded "a*" search."""

    @contextlib.asynccontextmanager
    async def connect(_url):
        yield socket

    fake = SimpleNamespace(connect=connect, exceptions=SimpleNamespace(ConnectionClosedOK=GameOver))
    saved = sys.modules.get("websockets")
    sys.modules["websockets"] = fake
    sys.path.insert(0, str(FOLDER))
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        import domain

        search_path = domain.search_path
        if strategy:
            domain.search_path = lambda _ignored, *args: search_path(strategy, *args)
        try:
            with open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet):
                runpy.run_path(str(FOLDER / "student.py"), run_name="__main__")
        finally:
            domain.search_path = search_path
    finally:
        loop.close()
        asyncio.set_event_loop(None)
        sys.path.remove(str(FOLDER))
        if saved is None:
            del sys.modules["websockets"]
        else:
            sys.modules["websockets"] = saved
