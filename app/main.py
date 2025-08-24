import json
from typing import Dict
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from .game import Room, gen_room_code

app = FastAPI(title="Battleship Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

# In-memory store (swap with Redis later if you want persistence)
ROOMS: Dict[str, Room] = {}

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/rooms")
def create_room():
    code = gen_room_code()
    ROOMS[code] = Room(code=code)
    return {"room": code}

@app.get("/rooms/{code}")
def room_info(code: str):
    room = ROOMS.get(code)
    if not room:
        return JSONResponse({"error": "room not found"}, status_code=404)
    return {
        "room": code,
        "players": list(room.players.keys()),
        "started": room.started
    }

@app.websocket("/ws/{room_code}/{player_id}")
async def ws_room(websocket: WebSocket, room_code: str, player_id: str):
    await websocket.accept()
    # quick name = player_id for MVP (you can pass ?name= later)
    name = player_id

    # get room
    room = ROOMS.get(room_code)
    if not room:
        # create if not exist (handy for demos)
        room = Room(code=room_code)
        ROOMS[room_code] = room

    # add player & notify
    room.add_player(player_id, name, websocket)
    await websocket.send_text(json.dumps({
        "type": "joined", "room": room_code, "player": player_id,
        "board_size": 10
    }))

    # if 2 players, start and notify both
    if room.enough_to_start() and not room.started:
        room.start()
        for pid, p in room.players.items():
            await p.ws.send_text(json.dumps({
                "type": "start",
                "room": room.code,
                "player": pid,
                "your_turn": (pid == room.current_player())
            }))

    try:
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)

            # Only handle "fire" in MVP
            if msg.get("type") == "fire":
                x, y = int(msg["x"]), int(msg["y"])
                # validate turn
                if room.current_player() != player_id:
                    await websocket.send_text(json.dumps({
                        "type": "error", "message": "Not your turn", "room": room.code
                    }))
                    continue

                opp_id = room.opponent_of(player_id)
                if not opp_id:
                    await websocket.send_text(json.dumps({
                        "type": "error", "message": "Waiting for opponent", "room": room.code
                    }))
                    continue

                opp = room.players[opp_id]
                res = opp.board.fire(x, y)
                if not res["valid"]:
                    await websocket.send_text(json.dumps({
                        "type": "error", "message": "Invalid shot", "room": room.code
                    }))
                    continue

                # broadcast result to both
                payload = {
                    "type": "result", "room": room.code,
                    "player": player_id, "x": x, "y": y,
                    "hit": res["hit"], "sunk": res["sunk"], "ship_name": res["ship_name"]
                }
                for p in room.players.values():
                    await p.ws.send_text(json.dumps(payload))

                # check win
                if opp.board.all_sunk():
                    for p in room.players.values():
                        await p.ws.send_text(json.dumps({
                            "type": "over", "room": room.code, "winner": player_id
                        }))
                    break  # end socket

                # next turn
                room.advance_turn()
                for pid, p in room.players.items():
                    await p.ws.send_text(json.dumps({
                        "type": "turn", "room": room.code,
                        "player": pid, "your_turn": (pid == room.current_player())
                    }))

            else:
                await websocket.send_text(json.dumps({
                    "type": "error", "message": "Unknown message type", "room": room.code
                }))

    except WebSocketDisconnect:
        # mark player disconnected; keep room in memory
        pass