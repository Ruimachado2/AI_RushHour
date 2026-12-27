"""The rules that shape every solver decision, asserted against the real engine."""

from rushhour.sim import SimulatedSocket


def tick(socket, key=None):
    if key is not None:
        socket._pending_key = key
    socket._tick()
    return socket.game


def test_one_key_per_tick():
    socket = SimulatedSocket(crazy=False)
    x, y = socket.game.cursor.x, socket.game.cursor.y
    game = tick(socket, "a")
    assert (game.cursor.x, game.cursor.y) == (x - 1, y)


def test_select_move_release():
    socket = SimulatedSocket(levels=[2], crazy=False)
    game = socket.game
    game.cursor.x, game.cursor.y = game.grid.piece_coordinates("B")[0].x, 1
    tick(socket, " ")
    assert game._selected == "B"
    tick(socket, "s")
    assert game.grid.piece_coordinates("B")[0].y == 2
    tick(socket, " ")
    assert game._selected is None


def test_level_is_won_when_red_car_touches_the_right_edge():
    socket = SimulatedSocket(levels=[1, 2], crazy=False)
    game = socket.game  # level 1: AA on row 2, columns 0-1, cursor at (3, 3)
    for key in ["a", "a", "a", "w", " ", "d", "d", "d"]:
        tick(socket, key)
    assert game.level == 1
    tick(socket, "d")
    assert game.level == 2
    assert socket.result.levels_completed == 1
