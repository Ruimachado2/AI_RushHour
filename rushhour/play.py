"""Play one iteration against a real, running server (``python engine/server.py``).

python -m rushhour.play v5-w2
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import os
import time

import websockets

from rushhour.registry import VERSIONS


class RealSocket:
    """The same interface the simulator offers, on top of a websocket."""

    def __init__(self, websocket):
        self.websocket = websocket
        self.send = websocket.send
        self.recv = websocket.recv

    def pending_states(self) -> int:
        return len(self.websocket.messages)


async def play_new(version, url):
    async with websockets.connect(url) as websocket:
        with contextlib.suppress(websockets.exceptions.ConnectionClosed):
            await version.play_async(RealSocket(websocket))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", choices=list(VERSIONS))
    parser.add_argument("--server", default=os.environ.get("SERVER", "localhost"))
    parser.add_argument("--port", default=os.environ.get("PORT", "8000"))
    args = parser.parse_args()

    version = VERSIONS[args.version]
    started = time.perf_counter()
    if version.planner is None:
        # The original code reads its own settings from the environment.
        os.environ.update(SERVER=args.server, PORT=str(args.port))
        import runpy
        import sys

        from rushhour.original import FOLDER

        if version.strategy:
            raise SystemExit("Only plain v0 can be played live; variants are simulator-only.")
        sys.path.insert(0, str(FOLDER))
        with open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet):
            runpy.run_path(str(FOLDER / "student.py"), run_name="__main__")
    else:
        asyncio.run(play_new(version, f"ws://{args.server}:{args.port}/player"))
    print(f"{version.name} finished after {time.perf_counter() - started:.0f} s")


if __name__ == "__main__":
    main()
