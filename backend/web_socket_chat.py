from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Cookie
from .chat_state import chat_store
from .llm_client import get_chatbot_response, get_chatbot_response_multimodal
from .llm_agent import run_agent_with_plotting
from . import video_state
import os

router = APIRouter()

# Keywords that indicate plotting request
PLOTTING_KEYWORDS = [
    'plot', 'chart', 'graph', 'bar chart', 'pie chart', 
    'visualize', 'visualization', 'show me a chart', 'create a graph'
]

def is_plotting_request(message: str) -> bool:
    """Check if the user message is requesting a plot/chart."""
    m = message.lower()
    return any(keyword in m for keyword in PLOTTING_KEYWORDS)

@router.websocket("/ws/chat")
async def chat_websocket(websocket: WebSocket, session_id: str = Cookie(default=None)):
    await websocket.accept()
    default_session_id = chat_store.get_session_id(session_id)
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "user_message":
                content = data.get("content", "")
                # Use session_id from message payload if provided, otherwise use default
                payload_session_id = data.get("session_id")
                if payload_session_id:
                    current_session_id = chat_store.get_session_id(payload_session_id)
                else:
                    current_session_id = default_session_id
                
                chat_store.add_message(current_session_id, "user", content)
                await websocket.send_json({
                    "type": "message", "role": "user",
                    "content": content, "ts": chat_store.get_history(current_session_id)[-1]["ts"]
                })

                # Check if this is a plotting request
                if is_plotting_request(content):
                    # For plotting, use the agent with tools
                    image_bytes = video_state.get_latest_frame_jpeg()
                    if not image_bytes:
                        latest_path = os.path.join(os.path.dirname(__file__), "latest_frame.jpg")
                        if os.path.exists(latest_path):
                            try:
                                with open(latest_path, 'rb') as f:
                                    image_bytes = f.read()
                            except OSError:
                                image_bytes = None
                    
                    if image_bytes:
                        # First get data extraction from multimodal
                        data_context = get_chatbot_response_multimodal(
                            f"Extract the relevant data for this request: {content}. Return as JSON.", 
                            image_bytes
                        )
                        reply = run_agent_with_plotting(content, data_context)
                    else:
                        reply = run_agent_with_plotting(content)
                else:
                    # Regular Q&A (non-plotting)
                    image_bytes = video_state.get_latest_frame_jpeg()
                    if not image_bytes:
                        latest_path = os.path.join(os.path.dirname(__file__), "latest_frame.jpg")
                        if os.path.exists(latest_path):
                            try:
                                with open(latest_path, 'rb') as f:
                                    image_bytes = f.read()
                            except OSError:
                                image_bytes = None
                    if image_bytes:
                        reply = get_chatbot_response_multimodal(content, image_bytes)
                    else:
                        reply = get_chatbot_response(content)

                chat_store.add_message(current_session_id, "assistant", reply)
                await websocket.send_json({
                    "type": "message", "role": "assistant",
                    "content": reply, "ts": chat_store.get_history(current_session_id)[-1]["ts"]
                })
    except WebSocketDisconnect:
        pass