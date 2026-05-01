from enum import Enum
from pydantic import BaseModel, Field
import json
import anthropic
import os
from pathlib import Path

# Load env variables
from dotenv import load_dotenv

DEFAULT_MODEL = "claude-sonnet-4-20250514"

# ==========================================
# 0. DEFINE YOUR ACTUAL SCHEMA
# ==========================================
# 0.1. Define strict options using Enum
class AlertLevel(str, Enum):
    CRITICAL = "CRITICAL"
    WARNING = "WARNING"
    OK = "OK"

class DispatchAction(str, Enum):
    REDISTRIBUTE = "REDISTRIBUTE"
    HOLD = "HOLD"
    REDUCE = "REDUCE"

# 0.2. Define the expected response model
class GridStatusReport(BaseModel):
    alert_level: AlertLevel = Field(
        description="The severity level based on the substation load."
    )
    dispatch_action: DispatchAction = Field(
        description="The recommended operational action in the electricity market."
    )
    estimated_cost_impact_eur: float = Field(
        description="Estimated cost impact in Euros (EUR)."
    )
    justification_de: str = Field(
        description="Strict technical justification of the decision, written in corporate German (C1)."
    )

# 0.3. Generate the JSON Schema that Anthropic understands (Pydantic v2)
# This is what we'll pass to the Claude API
report_schema = GridStatusReport.model_json_schema()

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
    },
    {
        "name": "generate_final_report",
        "description": "Generate the final structured report. You MUST use this tool to deliver your final response.",
        "input_schema": report_schema  # Here we inject the Pydantic schema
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

    # When calling the API, you can force the use of the tool if you already have the data
    # (Note: In a complete ReAct loop, the agent decides when to use it, but you can
    # guide it strongly in the System Prompt).

    system_prompt = """
    You are a controlling agent at a distribution grid operator in Germany.
    Your workflow is strict:
    1. Check the station load.
    2. If necessary, check the energy prices.
    3. WHEN you have all the information, you MUST use the 'generate_final_report' tool to structure your output.
    Do not respond with free text at the end, always use the report tool.
    """
    
    # The initial prompt
    messages = [{
        "role": "user", 
        "content": system_prompt + "\n\nCheck the load of station DE-AL-01. If it's over 85%, check the energy price in Bavaria and give me a brief recommendation."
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

        print("\n Raw response from Claude:")
        print(response.content)  # This will show you what tool Claude wants to use and with what parameters
        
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
                elif tool_name == "generate_final_report":
                    # Here we don't execute a function, we just return the input for Claude to use as its final response
                    result = tool_inputs
                    # HERE'S THE MAGIC!
                    # Claude thinks it's going to call a report tool,
                    # but we simply steal the parameters (tool_inputs)
                    # that are already validated by Pydantic in JSON format, and we're done.
                    
                    print("\n--- FINAL JSON OBTAINED ---")
                    print(json.dumps(tool_inputs, indent=2))
                    
                    # We validate with Pydantic to be 100% sure
                    validated_report = GridStatusReport(**tool_inputs)
                    
                    # BREAK THE LOOP. The agent has finished its work.
                    return validated_report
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

def main():
    run_controlling_agent()

if __name__ == "__main__":
    main()
