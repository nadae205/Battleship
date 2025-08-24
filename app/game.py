import random
import string
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field

Coord = Tuple[int, int]

BOARD_SIZE = 10
SHIPS = [("Carrier", 5), ("Battleship", 4), ("Cruiser", 3), ("Submarine", 3), ("Destroyer", 2)]

def gen_room_code(n: int = 5) -> str:
    return "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(n))

@dataclass
class Board:
    size: int = BOARD_SIZE
    grid: List[List[str]] = field(default_factory=lambda: [["~"] * BOARD_SIZE for _ in range(BOARD_SIZE)])
    ships: Dict[str, List[Coord]] = field(default_factory=dict)        # ship_name -> coords
    hits_taken: Dict[str, List[Coord]] = field(default_factory=dict)   # ship_name -> hit coords

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.size and 0 <= y < self.size

    def place_random_ships(self):
        for name, length in SHIPS:
            placed = False
            while not placed:
                horizontal = random.choice([True, False])
                if horizontal:
                    x = random.randint(0, self.size - length)
                    y = random.randint(0, self.size - 1)
                    coords = [(x+i, y) for i in range(length)]
                else:
                    x = random.randint(0, self.size - 1)
                    y = random.randint(0, self.size - length)
                    coords = [(x, y+i) for i in range(length)]

                if all(self.grid[yy][xx] == "~" for xx, yy in coords):
                    for xx, yy in coords:
                        self.grid[yy][xx] = "S"
                    self.ships[name] = coords
                    self.hits_taken[name] = []
                    placed = True

    def fire(self, x: int, y: int):
        if not self.in_bounds(x, y):
            return {"hit": False, "sunk": False, "ship_name": None, "valid": False}
        cell = self.grid[y][x]
        if cell in ("X", "O"):  # already shot
            return {"hit": False, "sunk": False, "ship_name": None, "valid": False}

        if cell == "S":
            self.grid[y][x] = "X"
            # find ship
            for name, coords in self.ships.items():
                if (x, y) in coords:
                    self.hits_taken[name].append((x, y))
                    sunk = len(self.hits_taken[name]) == len(coords)
                    return {"hit": True, "sunk": sunk, "ship_name": name, "valid": True}
        else:
            self.grid[y][x] = "O"
            return {"hit": False, "sunk": False, "ship_name": None, "valid": True}

    def all_sunk(self) -> bool:
        for name, coords in self.ships.items():
            if len(self.hits_taken[name]) != len(coords):
                return False
        return True

@dataclass
class Player:
    name: str
    ws: any  # WebSocket
    board: Board = field(default_factory=Board)

@dataclass
class Room:
    code: str
    players: Dict[str, Player] = field(default_factory=dict)
    turn_order: List[str] = field(default_factory=list)
    current_idx: int = 0
    started: bool = False

    def add_player(self, player_id: str, name: str, ws):
        if player_id in self.players:
            # replace socket (reconnect)
            self.players[player_id].ws = ws
            return
        p = Player(name=name, ws=ws)
        p.board.place_random_ships()
        self.players[player_id] = p
        self.turn_order.append(player_id)

    def opponent_of(self, player_id: str) -> Optional[str]:
        for pid in self.players.keys():
            if pid != player_id:
                return pid
        return None

    def enough_to_start(self) -> bool:
        return len(self.players) == 2

    def start(self):
        self.started = True
        # randomize who starts
        random.shuffle(self.turn_order)
        self.current_idx = 0

    def current_player(self) -> str:
        return self.turn_order[self.current_idx]

    def advance_turn(self):
        self.current_idx = (self.current_idx + 1) % len(self.turn_order)