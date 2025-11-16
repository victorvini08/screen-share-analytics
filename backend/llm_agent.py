import os
import json
from typing import Optional
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_agent
from langchain.tools import tool
import pandas as pd
from backend.llm_utils import plot_bar_chart, plot_pie_chart

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

llm = ChatGoogleGenerativeAI(model="gemini-2.5-pro", google_api_key=API_KEY, temperature=0)


def _infer_columns(df: pd.DataFrame, category_col: Optional[str], value_col: Optional[str]):
    """Infer sensible category/value columns if any are missing.
    Preference order:
      - If exactly 2 columns: first as category, second as value
      - Else: first non-numeric (category), first numeric (value)
      - Fallback: first two columns in order
    """
    cols = list(df.columns)
    if len(cols) == 0:
        raise ValueError("No columns in data_json")
    if category_col and value_col:
        return category_col, value_col
    if len(cols) == 2:
        return category_col or cols[0], value_col or cols[1]
    non_numeric = None
    numeric = None
    for c in cols:
        if pd.api.types.is_numeric_dtype(df[c]):
            if numeric is None:
                numeric = c
        else:
            if non_numeric is None:
                non_numeric = c
    # Fill missing from detected
    cat = category_col or (non_numeric or (cols[0] if cols else None))
    val = value_col or (numeric or (cols[1] if len(cols) > 1 else cols[0]))
    return cat, val


@tool
def _bar_chart_tool(query: str) -> str:
    """Tool to create a bar chart.
    Input MUST be a JSON string with keys: data_json (object/dict of columns). Optional keys: category_col (string), value_col (string). 
    If category/value are omitted, the tool will infer sensible columns. Return ONLY the image path of the created chart (e.g., /static/piechart.png).
    """
    try:
        args = json.loads(query)
        data_json = args.get("data_json")
        category_col = args.get("category_col")
        value_col = args.get("value_col")
        if not isinstance(data_json, dict):
            return "Error: Provide JSON with key data_json (object/dict of columns)."
        df = pd.DataFrame(data_json)
        category_col, value_col = _infer_columns(df, category_col, value_col)
        output_path = "./static/barchart.png"
        plot_bar_chart(df, category_col, value_col, output_path)
        return output_path
    except Exception as e:
        return f"Error creating bar chart: {str(e)}"


@tool
def _pie_chart_tool(query: str) -> str:
    """Tool to create a pie chart.
    Input MUST be a JSON string with keys: data_json (object/dict of columns). Optional keys: category_col (string), value_col (string). 
    If category/value are omitted, the tool will infer sensible columns. Return ONLY the image path of the created chart (e.g., /static/piechart.png).
    """
    try:
        args = json.loads(query)
        data_json = args.get("data_json")
        category_col = args.get("category_col")
        value_col = args.get("value_col")
        if not isinstance(data_json, dict):
            return "Error: Provide JSON with key data_json (object/dict of columns)."
        df = pd.DataFrame(data_json)
        category_col, value_col = _infer_columns(df, category_col, value_col)
        output_path = "./static/piechart.png"
        plot_pie_chart(df, category_col, value_col, output_path)
        return output_path
    except Exception as e:
        return f"Error creating pie chart: {str(e)}"


TOOLS = [_bar_chart_tool, _pie_chart_tool]

# Create agent using LangChain v1.0 API
agent = create_agent(
    llm,
    tools=TOOLS,
    system_prompt="You are a helpful assistant that creates charts. When the user asks for a chart, "
                  "use the provided tools to generate it. Call the tool with the data in proper JSON format. "
                  "After the tool returns the image path, respond with a brief message including the path."
)

def run_agent_with_plotting(user_query: str, context: Optional[str] = None) -> str:
    """Run the plotting agent. Context should contain the extracted data JSON from the image."""
    messages = []
    if context:
        messages.append({"role": "user", "content": f"Data from image:\n{context}\n\nUser request: {user_query}"})
    else:
        messages.append({"role": "user", "content": user_query})
    
    try:
        # Invoke agent with messages (LangChain v1.0 API)
        result = agent.invoke({"messages": messages})
        
        # Extract the last message content
        if "messages" in result and result["messages"]:
            last_message = result["messages"][-1]
            output = last_message.get("content", "") if isinstance(last_message, dict) else str(last_message.content)
        else:
            output = str(result)
        
        # Extract image path from output
        import re
        paths = re.findall(r"(/static/[A-Za-z0-9_\-]+\.(?:png|jpg|jpeg|gif))", output)
        if paths:
            # Return clean message with image path
            return f"I've created your chart! {paths[0]}"
        return output
    except Exception as e:
        return f"Error creating chart: {str(e)}"

