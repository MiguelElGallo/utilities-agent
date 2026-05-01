import anthropic
import json
import os
from pathlib import Path

# Load env variables
from dotenv import load_dotenv

DEFAULT_MODEL = "claude-sonnet-4-20250514"

# ==========================================
# 1. DEFINE YOUR ACTUAL PYTHON FUNCTIONS
# ==========================================
def get_grid_load(station_id):
    """Simulates querying a utility database for grid load."""
    print(f"\n[SYSTEM] Executing get_grid_load for {station_id}...")
    # In reality, this would be a SQL query or API call to your DWH
    return {"station_id": station_id, "load_percentage": 88.5, "status": "critical"}

def get_current_energy_price(region):
    """Simulates checking the European energy exchange."""
    print(f"\n[SYSTEM] Executing get_current_energy_price for {region}...")
    return {"region": region, "price_per_mwh_eur": 145.20}

# ==========================================
# 2. DEFINE THE TOOLS FOR THE LLM (JSON SCHEMA)
# ==========================================
tools = [
    {
        "name": "get_grid_load",
        "description": "Get the current electrical load percentage of a specific substation.",
        "input_schema": {
            "type": "object",
            "properties": {
                "station_id": {
                    "type": "string",
                    "description": "The ID of the station, e.g., DE-AL-01"
                }
            },
            "required": ["station_id"]
        }
    },
    {
        "name": "get_current_energy_price",
        "description": "Get the current wholesale energy price for a specific European region.",
        "input_schema": {
            "type": "object",
            "properties": {
                "region": {
                    "type": "string",
                    "description": "The region name, e.g., Bavaria, Andalusia"
                }
            },
            "required": ["region"]
        }
    }
]

# ==========================================
# 3. THE AGENTIC LOOP
# ==========================================
def run_controlling_agent():
    load_dotenv(dotenv_path=Path.cwd() / ".env")
    load_dotenv()

    # Initialize the client (Make sure your ANTHROPIC_API_KEY is in your environment variables)
    client = anthropic.Anthropic()
    model = os.getenv("ANTHROPIC_MODEL", DEFAULT_MODEL)
    
    # The initial prompt
    messages = [{
        "role": "user", 
        "content": "Check the load of station DE-AL-01. If it's over 85%, check the energy price in Bavaria and give me a brief recommendation."
    }]

    print("Sending request to Claude...")
    
    # Step 1: Send the prompt and the tools to Claude
    response = client.messages.create(
        model=model,
        max_tokens=500,
        tools=tools,
        messages=messages
    )

    # Step 2: Check if Claude decided to use a tool
    while response.stop_reason == "tool_use":
        # Add Claude's request to the conversation history
        messages.append({"role": "assistant", "content": response.content})
        
        # Look for the tool use blocks in the response
        for block in response.content:
            if block.type == "tool_use":
                tool_name = block.name
                tool_inputs = block.input
                tool_use_id = block.id
                
                # Step 3: Execute the actual Python function
                if tool_name == "get_grid_load":
                    result = get_grid_load(tool_inputs["station_id"])
                elif tool_name == "get_current_energy_price":
                    result = get_current_energy_price(tool_inputs["region"])
                else:
                    result = {"error": "Tool not found"}

                # Step 4: Append the result back to the messages
                messages.append({
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": tool_use_id,
                            "content": json.dumps(result)
                        }
                    ]
                })
        
        # Step 5: Send the tool results back to Claude so it can continue reasoning
        print("\nSending tool results back to Claude...")
        response = client.messages.create(
            model=model,
            max_tokens=1000,
            tools=tools,
            messages=messages
        )

    # Step 6: Print the final answer
    print("\n--- Final Recommendation ---")
    print(response.content[0].text)

if __name__ == "__main__":
    run_controlling_agent()
