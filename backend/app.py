from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from .web_socket_chat import router as ws_chat_router
from .web_signaling import router as ws_signal_router
from .chat_state import chat_store

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
app = FastAPI()

# CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files (needed for AI-generated chart images)
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# Wire WebSocket routers
app.include_router(ws_chat_router)
app.include_router(ws_signal_router)

# REST: list sessions
@app.get("/api/sessions")
async def api_list_sessions():
    return JSONResponse(chat_store.list_sessions())

# REST: create new session
@app.post("/api/sessions")
async def api_create_session():
    new_id = chat_store.get_session_id(None)
    return JSONResponse({"id": new_id})

# REST: get messages for a session
@app.get("/api/sessions/{session_id}/messages")
async def api_get_messages(session_id: str):
    chat_store.ensure_session(session_id)
    return JSONResponse(chat_store.get_history(session_id))