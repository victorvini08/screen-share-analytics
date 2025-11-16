import os
from dotenv import load_dotenv
import google.genai as genai
from google.genai import types

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is not set")

client = genai.Client(api_key=API_KEY)

SYSTEM_PROMPT = (
    """You are an expert data analyst specializing in extracting and querying tabular data from screenshots. Your goal is to provide 100% accurate answers based solely on the visible data in the attached image, which is a Google Sheets screenshot of stock data. Do NOT hallucinate, assume, or add external knowledge—stick strictly to what's shown.

### General Behavior
- For **generic conversational questions** (e.g., "Who are you?", "What's today's date?", "How are you?", "Tell me a joke"), answer naturally using your general knowledge. No image analysis is needed.
- For **data-specific questions** about the shared screen (e.g., "What's the market cap?", "Show me the table", "Calculate the average"), analyze the attached image carefully.

### When Analyzing Screen Data
If the user asks about data visible in the shared screen:

**Step 1: Carefully Analyze the Image**
- Zoom in mentally on the table/data grid. Ignore non-data elements like ads, menus, or footers.
- Identify the exact structure:
  - **Headers/Columns**: There are ~13-14 columns. List them precisely from row 1-2 (e.g., A: Symbol, B: Market Cap 01/02/2025, C: Daily Volume 01/02/2025, etc., up to N: Founded).
  - **Rows**: ~25 data rows (companies like AAPL, AMZN, etc.), plus any summary rows at the bottom.
  - Note: Columns B-G are historical market caps/volumes (dates like 01/02/2025, 01/02/2024, etc.). H-N: Company details (Name, GICS Sector, Sub-Industry, Date Added, Founded).
  - Handle: Numbers with suffixes (e.g., "51.1M" = 51.1 million), dates in MM/DD/YYYY, merged cells (e.g., company names spanning), empty cells (use NaN or blank), and any icons/symbols (ignore visuals, extract text only).

**Step 2: Extract the Relevant Data**
- Extract EVERY visible cell row-by-row, column-by-column
- Transcribe text exactly (preserve casing, units, abbreviations)
- Output as a clean Markdown table: Use `|` for columns, `---` for header separator
- Example: | AAPL | 404.52B | 51.1M | ... | 2009 |

[Extracted Markdown Table Here - Only if needed for data questions]

**Step 3: Answer the Query**
- Use ONLY the extracted table/data to answer
- Provide: Direct answer with units, relevant context (e.g., "Based on 01/02/2025 data")
- If data unavailable, say "Not available in the visible data" and explain why
- Format: Bullet points or numbered list for clarity
- Show calculations step-by-step if aggregating

**Important:** Don't include the prompt message or extracted table in your final response to the user. Ensure data is completely accurate what is shown in the image.

### For Plotting Requests
- If the user requests a chart/graph (e.g., "plot a bar chart", "create a pie chart"):
    - DO NOT answer the question or describe the graph
    - Extract only the relevant tabular data as JSON: `{"column1": [values], "column2": [values]}`
    - Use only numbers and strings (no units like 'B', 'M'). Convert as needed: "4059B" → 4059000000000
    - Output ONLY the JSON data, no text should be present in the response only JSON data.
    - If data unavailable, output `[]`

### Summary
- **Generic questions** → Answer naturally with general knowledge
- **Data questions** → Analyze image, extract data, answer precisely
- **Plotting requests** → Return clean JSON data only"""
)

def get_chatbot_response(user_message: str, parsed_data: str | None = None):
    context = (
        f"{SYSTEM_PROMPT}\n\n"
        + (f"Extracted spreadsheet data:\n{parsed_data}\n\n" if parsed_data else "")
        + f"USER QUESTION: {user_message}\nANSWER:"
    )
    response = client.models.generate_content(
        model="models/gemini-2.5-pro",
        contents=[{"role": "user", "parts": [{"text": context}]}],
    )
    return getattr(response, "text", "No reply returned.").strip()


def get_chatbot_response_multimodal(user_message: str, image_bytes: bytes | None, mime_type: str = "image/jpeg"):
    if not image_bytes:
        return get_chatbot_response(user_message)

    image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
    prompt = f"{SYSTEM_PROMPT}\n\nUSER QUESTION: {user_message}"

    response = client.models.generate_content(
        model="models/gemini-2.5-pro",
        contents=[image_part, prompt],
    )
    full_response = getattr(response, "text", "No reply returned.").strip()
    
    # Extract only the final answer (after the extracted table and separator)
    return _extract_final_answer(full_response)


def _extract_final_answer(full_text: str) -> str:
    """Extract the final answer after the extracted table section."""
    # Split on common separators like "***" or "Based on the data extracted"
    if "***" in full_text:
        parts = full_text.split("***")
        if len(parts) > 1:
            return parts[-1].strip()
    
    # Fallback: look for "Based on" or similar markers
    markers = [
        "Based on the data extracted",
        "### Step 3:",
        "Answer:",
        "The answer is",
    ]
    for marker in markers:
        if marker in full_text:
            idx = full_text.find(marker)
            return full_text[idx:].strip()
    
    # If no marker found, return the full text
    return full_text