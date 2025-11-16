# Screen Analytics AI

A real-time AI-powered chat application that analyzes shared screen content using WebRTC video streaming, OCR, and Google Gemini's multimodal capabilities. Ask questions about your screen data, generate charts, and get intelligent insights.

## 🚀 Quick Start

```bash
# 1. Set up backend
cd chat-application
uv venv --python=3.11 venv
source venv/bin/activate
pip install -r backend/requirements.txt

# Create .env file in backend/ with your Gemini API key
echo "GEMINI_API_KEY=your_key_here" > backend/.env

# 2. Start backend servers (in separate terminals)
# Terminal 1:
python backend/webrtc_video_server.py

# Terminal 2:
daphne backend.app:app --port 8000

# 3. Set up frontend (new terminal)
cd frontend
npm install
npm run dev

# 4. Open http://localhost:3000 in Chrome/Edge
```

## Setup and Installation

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm
- Google Gemini API key
- Tesseract OCR (optional, for text extraction)

### 1. Create Virtual Environment
```bash
# Using uv (recommended)
uv venv --python=3.11 chat_app_with_screenshare
source chat_app_with_screenshare/bin/activate  # On Windows: chat_app_with_screenshare\Scripts\activate

# Or using venv
python3.11 -m venv chat_app_with_screenshare
source chat_app_with_screenshare/bin/activate
```

### 2. Install Dependencies
```bash
cd chat-application # If not already in directory
uv pip install -r backend/requirements.txt

# Or with pip
pip install -r backend/requirements.txt
```

### 3. Set Up Environment Variables
Create a `.env` file in the `backend/` directory:
```bash
GEMINI_API_KEY=your_gemini_api_key_here
```

### 4. Install Tesseract (Optional)
For OCR functionality:
```bash
# macOS
brew install tesseract

# Ubuntu/Debian
sudo apt-get install tesseract-ocr

# Windows
# Download from https://github.com/UB-Mannheim/tesseract/wiki
```

## Running the Application

### Backend Setup

**Terminal 1 - WebRTC Video Server:**
```bash
# Activate virtual environment first
source venv/bin/activate  # or chat_app_with_screenshare/bin/activate

# Start WebRTC server (port 8081)
python backend/webrtc_video_server.py
```

**Terminal 2 - Main Application Server:**
```bash
# Activate virtual environment
source venv/bin/activate

# Start FastAPI backend (port 8000)
daphne backend.app:app --port 8000
```

### Frontend Setup (Next.js)

**Terminal 3 - Next.js Development Server:**
```bash
cd frontend

# Install dependencies (first time only)
npm install

# Start development server (port 3000)
npm run dev
```

### Access the Application
Open your browser and navigate to:
```
http://localhost:3000
```

The Next.js frontend will communicate with:
- Backend API: `http://localhost:8000`
- WebRTC Server: `http://localhost:8081`
- WebSocket: `ws://localhost:8000/ws/chat`

**Note:** Use Chrome or Edge for best WebRTC compatibility.


## Features

- 🎥 **Real-time Screen Sharing** via WebRTC with adaptive frame throttling
- 🤖 **Multimodal AI Analysis** using Google Gemini 2.5 Pro (text + image)
- 📊 **Dynamic Chart Generation** with LangChain agents (bar charts, pie charts)
- 💬 **Persistent Chat History** with SQLite storage and session management
- 🎨 **Modern Dark UI** with collapsible sidebar and responsive design
- 🔄 **WebSocket Communication** for real-time bidirectional messaging

## Architecture

### Backend Stack
- **FastAPI** with Daphne ASGI server for WebSocket support
- **aiortc** for WebRTC video stream handling
- **Google Gemini API** for multimodal LLM inference
- **LangChain** for tool-calling agents
- **SQLite** for chat persistence
- **Tesseract OCR** for text extraction (optional)
- **Matplotlib + Pandas** for chart generation

### Frontend Stack
- **Next.js 16** with App Router and TypeScript
- **Tailwind CSS v4** with inline theme configuration
- **Radix UI** for accessible component primitives
- **Framer Motion** for smooth animations
- **React Markdown** with GitHub Flavored Markdown support
- **Native WebRTC and WebSocket APIs** for real-time communication


## Usage

### Screen Sharing
1. Click **"Start Screen Share"** button
2. Select the window/screen you want to share
3. The video stream will appear on the right panel
4. Frames are captured and sent to the backend every 500ms

### Asking Questions
- Type questions about visible data in the chat input
- The AI will analyze the latest screen frame and provide answers
- Examples:
  - "What is the average price of GOOG across 5 years?"
  - "Which company has the highest market cap?"
  - "Show a bar chart of companies founded by year"

### Chart Generation
- Ask for visualizations using keywords like:
  - "plot a bar chart of..."
  - "create a pie chart showing..."
  - "visualize..."
- Charts are automatically generated and displayed inline in the chat

### Chat History
- All conversations are saved to SQLite
- Click on past sessions in the left sidebar to load them
- Click **"New"** to start a fresh conversation
- Use the **☰** button to collapse/expand the sidebar

## Project Structure

```
chat-application/
├── backend/
│   ├── app.py                    # FastAPI main application
│   ├── chat_state.py             # SQLite chat persistence
│   ├── llm_client.py             # Gemini API integration
│   ├── llm_agent.py              # LangChain plotting agent
│   ├── llm_utils.py              # Chart generation utilities
│   ├── web_socket_chat.py        # WebSocket chat handler
│   ├── webrtc_video_server.py    # WebRTC video server (port 8081)
│   ├── video_state.py            # In-memory frame storage
│   ├── requirements.txt          # Python dependencies
│   └── chat_history.sqlite3      # Chat database (auto-created)
├── frontend/                     # Next.js frontend (NEW!)
│   ├── app/
│   │   ├── globals.css           # Global styles + Tailwind config
│   │   ├── layout.tsx            # Root layout
│   │   └── page.tsx              # Main page
│   ├── components/
│   │   ├── ui/                   # Reusable UI components
│   │   └── chat/                 # Chat-specific components
│   ├── hooks/
│   │   └── useWebSocket.ts       # WebSocket hook
│   ├── lib/
│   │   └── utils.ts              # Utility functions
│   ├── package.json              # Node dependencies
│   └── README.md                 # Frontend documentation
├── static/
│   ├── barchart.png              # Generated bar charts
│   └── piechart.png              # Generated pie charts
├── templates/                    # Legacy HTML (optional)
│   └── index.html                # Old vanilla JS frontend
├── venv/                         # Python virtual environment
└── README.md                     # This file
```

## How It Works

### Video Stream Pipeline
1. **Frontend:** WebRTC `getDisplayMedia()` captures screen
2. **WebRTC Peer Connection:** Streams video to backend via SDP offer/answer
3. **Backend (aiortc):** Receives video frames, throttles to 2 fps
4. **Frame Processing:** 
   - Encodes frames as JPEG
   - Saves to `latest_frame.jpg` (atomic write with temp file)
   - Stores in-memory for fast access
5. **OCR (Optional):** Extracts text using Tesseract

### AI Query Flow
1. **User sends message** via WebSocket
2. **Backend checks** if request is for plotting (keywords: plot, chart, graph)
3. **For plotting:**
   - Sends latest frame + query to Gemini for data extraction
   - Passes extracted JSON to LangChain agent
   - Agent calls plotting tools (bar_chart_tool or pie_chart_tool)
   - Chart saved to `/static/` and path returned
4. **For normal queries:**
   - Sends latest frame + query to Gemini multimodal API
   - Gemini analyzes image + text and returns answer
5. **Response sent** back to frontend via WebSocket
6. **Frontend renders** markdown, displays images inline

### LangChain Tool Calling
The system uses LangChain's function calling with two tools:
- `_bar_chart_tool`: Creates bar charts from JSON data
- `_pie_chart_tool`: Creates pie charts from JSON data

Tools accept:
- `data_json`: Dict with column names as keys, arrays as values
- `category_col` (optional): Column for categories
- `value_col` (optional): Column for values

If columns not specified, the agent infers them automatically.

## Configuration

### Frame Capture Rate
Edit `webrtc_video_server.py`:
```python
min_interval_ms = 500  # 2 fps (increase for lower load)
```

### Chart Output Paths
Edit `llm_agent.py`:
```python
output_path = "./static/barchart.png"  # Relative or absolute path
```

### LLM Model
Edit `llm_client.py` and `llm_agent.py`:
```python
model="gemini-2.5-pro"  # Or gemini-1.5-flash, etc.
```

## Troubleshooting

### WebRTC Connection Fails
- Ensure both servers are running (port 8000 and 8081)
- Check CORS is enabled in `webrtc_video_server.py`
- Use Chrome/Edge (Safari has limited WebRTC support)

### "No module named 'backend'"
- Ensure you're running commands from the project root
- Check virtual environment is activated

### Gemini API Errors
- Verify `GEMINI_API_KEY` is set in `.env`
- Check API quota/limits in Google Cloud Console

### Charts Not Displaying
- Ensure `static/` directory exists and is writable
- Check browser console for image load errors
- Verify paths in `llm_agent.py` match `static/` location

### Distorted/Partial Frames
- Frame throttling prevents this (500ms interval)
- Atomic writes ensure no partial saves
- If still occurring, increase `min_interval_ms`

## Development

### Running Tests
```bash
pytest backend/
```

### Adding New Tools
1. Define tool function in `llm_agent.py`:
```python
@tool
def my_custom_tool(query: str) -> str:
    """Tool description for LLM."""
    # Implementation
    return result
```

2. Add to tools list:
```python
TOOLS = [_bar_chart_tool, _pie_chart_tool, my_custom_tool]
```

### Database Schema
```sql
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    title TEXT,
    created_at REAL
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    role TEXT,
    content TEXT,
    timestamp REAL,
    FOREIGN KEY(session_id) REFERENCES sessions(id)
);
```

## Credits

Built with:
- [FastAPI](https://fastapi.tiangolo.com/)
- [aiortc](https://github.com/aiortc/aiortc)
- [Google Gemini API](https://ai.google.dev/)
- [LangChain](https://www.langchain.com/)
- [Matplotlib](https://matplotlib.org/)

## License

MIT License - See LICENSE file for details
