# ⚓ Battleship — FastAPI + WebSockets

![Screenshot](screenshot.png)

A tiny real-time Battleship game you can play in the browser.  
**Backend:** FastAPI + WebSockets.  
**Frontend:** a single static `client.html`.

---

## ✨ Features
- Create a room → share a 5-character code → two players join → play in real time
- 10×10 boards, click to fire on the Target Board
- Shows **Your Turn** / **Opponent’s Turn**
- Works locally in two browser tabs, or with friends when deployed

---

## 🧪 Run locally
### 1. Install
```bash     <— this starts the code block
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install fastapi "uvicorn[standard]"
```         

### 2. Run
```bash
uvicorn main:app --reload
```
### 3. Open
```bash
Backend docs: http://127.0.0.1:8000/docs
Client: just open client.html in your browser