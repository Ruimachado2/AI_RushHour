import pytest

from rushhour.sim import ROOT


@pytest.fixture(scope="session")
def levels() -> list[str]:
    """Grid strings of all levels, index 0 being level 1."""
    lines = (ROOT / "levels.txt").read_text().split("\n")
    return [line.split(" ")[1] for line in lines if line.strip()]
