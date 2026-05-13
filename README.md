# AI-based-coffee-shop-chatbot
AI-powered coffee shop chatbot built with LangGraph ReAct agent, FastAPI, and Groq (LLaMA 3.3-70B). Features real-time WebSocket communication, 5 LangChain tools, PostgreSQL backend, and a React/Vite/Tailwind frontend.
# ☕ Coffee Shop Chatbot

**Stack:** Gemini 1.5 Flash · LangGraph · LangChain · FastAPI · PostgreSQL · React + Vite

---

## 📁 Structure

```
coffee_bot/
├── backend/
│   ├── agents/coffee_agent.py   ← LangGraph agent
│   ├── db/models.py             ← SQLAlchemy + PostgreSQL
│   ├── tools/coffee_tools.py    ← LangChain tools
│   ├── main.py                  ← FastAPI + WebSocket
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/App.tsx              ← Chat UI
    └── ...
```

---

## 🚀 Setup (follow in order)

### 1. Get Gemini API Key (free)
→ https://aistudio.google.com/app/apikey
→ Sign in → Create API Key → Copy it

### 2. Create PostgreSQL database
Open pgAdmin → right-click Databases → Create → name: `coffee_shop`

### 3. Backend setup

```cmd
cd coffee_bot\backend

python -m venv venv
venv\Scripts\activate

pip install uv
uv pip install -r requirements.txt --only-binary :all:

copy .env.example .env
```

Open `.env` and fill in:
```
GOOGLE_API_KEY=your_gemini_key_here
DATABASE_URL=postgresql://postgres:YOUR_PG_PASSWORD@localhost:5432/coffee_shop
```

Run backend:
```cmd
python main.py
```

✅ You should see:
```
Menu seeded!
Coffee Shop API is running!
Uvicorn running on http://0.0.0.0:8000
```

### 4. Frontend setup (new terminal)

```cmd
cd coffee_bot\frontend
npm install
npm run dev
```

Open → http://localhost:5173

---

## 💬 What you can say

| Intent | Example |
|---|---|
| See menu | "Show me the menu" |
| Hot drinks | "What hot drinks do you have?" |
| Place order | "I'd like a Latte and a Croissant" |
| Check availability | "Is Cold Brew available?" |
| Order status | "What's my order status?" |
| Get bill | "I need my bill for order #1" |
