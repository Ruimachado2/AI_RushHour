from solvers.v1_bitboard.board import Board, pack, unpack

GRID = "BoooBAAoCoooCooo"  # 4x4: B and C vertical, A horizontal


def test_pieces_are_read_from_the_grid():
    board = Board(GRID)
    assert board.size == 4
    assert board.letters == ["A", "B", "C"]
    assert board.length == [2, 2, 2]
    assert board.step == [1, 4, 4]
    assert board.positions(GRID) == [1, 0, 2]


def test_cell_returns_grid_coordinates():
    board = Board(GRID)
    assert board.cell(0, 1, 0) == (1, 1)
    assert board.cell(0, 1, 1) == (2, 1)
    assert board.cell(2, 2, 1) == (0, 3)


def test_blocked_and_free_paths():
    board = Board(GRID)
    positions = board.positions(GRID)
    assert board.is_free_path(0, positions, 2)  # A can drive to the exit
    assert not board.is_free_path(0, positions, 0)  # B is on its left
    assert not board.is_free_path(1, positions, 1)  # B cannot drop onto C


def test_walls_block_movement():
    board = Board("AAxooooooooooooo")
    assert not board.is_free_path(0, [0], 1)


def test_pack_round_trip():
    positions = [0, 6, 3, 5, 1]
    assert unpack(pack(positions), len(positions)) == positions
