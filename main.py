from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import json

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

waiting: list = []
pairs: dict = {}

@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.get("/online")
async def online_count():
    return {"count": len(pairs) + len(waiting)}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    user_id = id(websocket)

    try:
        if waiting:
            partner_ws = waiting.pop(0)
            partner_id = id(partner_ws)
            pairs[user_id] = partner_ws
            pairs[partner_id] = websocket
            await websocket.send_text(json.dumps({"type": "matched", "role": "caller"}))
            await partner_ws.send_text(json.dumps({"type": "matched", "role": "receiver"}))
        else:
            waiting.append(websocket)
            await websocket.send_text(json.dumps({"type": "waiting"}))

        while True:
            data = await websocket.receive_text()
            if user_id in pairs:
                partner_ws = pairs[user_id]
                await partner_ws.send_text(data)

    except WebSocketDisconnect:
        if websocket in waiting:
            waiting.remove(websocket)
        if user_id in pairs:
            partner_ws = pairs.pop(user_id)
            partner_id = id(partner_ws)
            if partner_id in pairs:
                del pairs[partner_id]
            try:
                await partner_ws.send_text(json.dumps({"type": "disconnected"}))
            except:
                pass