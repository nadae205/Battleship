from typing import Literal, Optional, TypedDict, List, Tuple

Cell = Literal["~", "S", "X", "O"]  # water, ship, hit, miss

class Shot(TypedDict):
    x: int
    y: int

class FireMsg(TypedDict):
    type: Literal["fire"]
    x: int
    y: int

class JoinMsg(TypedDict):
    type: Literal["join"]
    room: str
    player: str

class ServerEvent(TypedDict, total=False):
    type: Literal["joined", "start", "result", "turn", "over", "error"]
    room: str
    player: Optional[str]
    board_size: Optional[int]
    your_turn: Optional[bool]
    x: Optional[int]
    y: Optional[int]
    hit: Optional[bool]
    sunk: Optional[bool]
    ship_name: Optional[str]
    winner: Optional[str]
    message: Optional[str]

Coord = Tuple[int, int]