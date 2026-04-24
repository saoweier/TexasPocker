from enum import Enum


class UserStatus(Enum):
    NORMAL = 1
    FROZEN = 2
    BANNED = 3


class RoomStatus(Enum):
    WAITING = "waiting"
    STARTING = "starting"
    PLAYING = "playing"
    SETTLING = "settling"
    CLOSED = "closed"


class GamePhase(Enum):
    INIT = "init"
    PREFLOP = "preflop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"
    SHOWDOWN = "showdown"
    SETTLED = "settled"


class PlayerStatus(Enum):
    ACTIVE = "active"
    FOLDED = "folded"
    ALL_IN = "all_in"
    DISCONNECTED = "disconnected"
    OUT = "out"
