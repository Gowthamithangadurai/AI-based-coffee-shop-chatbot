from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import json, uuid

from db.models import get_db, init_db, MenuItem, Order, Customer, OrderStatus
from agents.coffee_agent import chat

app = FastAPI(title="Coffee Shop Chatbot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    init_db()
    print("✅ Coffee Shop API is running!")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/menu")
def menu(category: str = None, db: Session = Depends(get_db)):
    q = db.query(MenuItem)
    if category:
        q = q.filter(MenuItem.category == category)
    return [
        {"id": i.id, "name": i.name, "category": i.category,
         "description": i.description, "price": i.price,
         "is_available": i.is_available, "prep_time": i.preparation_time}
        for i in q.all()
    ]


@app.get("/orders/{session_id}")
def orders(session_id: str, db: 
           Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.session_id == session_id).first()
    if not customer:
        return []
    return [
        {"id": o.id, "status": o.status.value, "total": o.total_amount,
         "created_at": o.created_at.isoformat(),
         "items": [{"name": oi.menu_item.name, "qty": oi.quantity, "subtotal": oi.subtotal}
                   for oi in o.items]}
        for o in db.query(Order).filter(Order.customer_id == customer.id)
                               .order_by(Order.created_at.desc()).all()
    ]


# ── WebSocket ──────────────────────────────────────────────────────

class Manager:
    def __init__(self):
        self.connections: dict[str, WebSocket] = {}
        self.histories:   dict[str, list]      = {}
        self.greeted:     set[str]             = set()   # track who got welcome

    async def connect(self, sid: str, ws: WebSocket):
        await ws.accept()
        self.connections[sid] = ws
        self.histories.setdefault(sid, [])

    def is_new(self, sid: str) -> bool:
        if sid in self.greeted:
            return False
        self.greeted.add(sid)
        return True

    def disconnect(self, sid: str):
        self.connections.pop(sid, None)

    async def send(self, sid: str, data: dict):
        ws = self.connections.get(sid)
        if ws:
            await ws.send_text(json.dumps(data))


manager = Manager()

WELCOME = (
    "☕ Welcome to our Coffee Shop! I'm Barista Bot.\n\n"
    "I can help you:\n"
    "• Browse the menu\n"
    "• Place an order\n"
    "• Check your order status\n"
    "• Get your bill\n\n"
    "What would you like today?"
)


@app.websocket("/ws/{session_id}")
async def ws_endpoint(websocket: WebSocket, session_id: str):
    await manager.connect(session_id, websocket)
    if manager.is_new(session_id):
        await manager.send(session_id, {"type": "bot", "content": WELCOME})

    try:
        while True:
            data    = await websocket.receive_text()
            payload = json.loads(data)
            user_msg = payload.get("content", "").strip()
            if not user_msg:
                continue

            await manager.send(session_id, {"type": "typing"})

            history  = manager.histories[session_id]
            response = await chat(user_msg, session_id, history)

            history.append({"role": "user",      "content": user_msg})
            history.append({"role": "assistant",  "content": response})
            manager.histories[session_id] = history[-20:]   # keep last 20

            await manager.send(session_id, {"type": "bot", "content": response})

    except WebSocketDisconnect:
        manager.disconnect(session_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)