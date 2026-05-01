# Utilities Agent

A collection of Python examples demonstrating how to build agentic workflows with Claude using the Anthropic API. These examples showcase tool use, structured output validation, and autonomous reasoning loops.

## Overview

This project contains examples for building controlling agents in the context of a German distribution grid operator. The agents can check grid load, query energy prices, and provide recommendations.

### Files

| File | Description |
|------|-------------|
| `controlling_agent.py` | Basic agentic loop with tool use. Claude autonomously decides which tools to call and provides a free-text recommendation. |
| `controlling_agent_json.py` | Advanced agentic loop with **structured JSON output**. Uses Pydantic models to define and validate the response schema, ensuring Claude returns data in a predictable format. |
| `list_models.py` | Simple utility to list all available Anthropic models. |

## Features

- **Tool Use**: Define Python functions as tools that Claude can call autonomously
- **Agentic Loop**: Claude reasons, calls tools, receives results, and continues until the task is complete
- **Structured Output**: Force Claude to return validated JSON using Pydantic schemas (see `controlling_agent_json.py`)
- **Schema Validation**: Responses are validated with Pydantic to ensure type safety

## Prerequisites

- Python 3.9+
- [uv](https://docs.astral.sh/uv/)
- An Anthropic API key

## Setup

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd utilities-agent
   ```

2. Create a `.env` file in the project root with your API key:
   ```
   ANTHROPIC_API_KEY=your-api-key-here
   # Optional; defaults to claude-sonnet-4-20250514
   # ANTHROPIC_MODEL=claude-sonnet-4-20250514
   ```

No `pip install` step is required. `uv` reads `pyproject.toml` and `uv.lock`, creates the local environment, and installs dependencies when you run a command.

## Usage

### Run the basic agent
```bash
uv run controlling-agent
```

### Run the structured output agent
```bash
uv run controlling-agent-json
```

### List available models
```bash
uv run list-models
```

You can still run the files directly through `uv` if you prefer:
```bash
uv run python controlling_agent.py
uv run python controlling_agent_json.py
uv run python list_models.py
```

## Run with uvx

`uvx` runs the package in an isolated tool environment without installing it with `pip`.

From a local checkout:
```bash
uvx --from . controlling-agent
uvx --from . controlling-agent-json
uvx --from . list-models
```

From Git:
```bash
uvx --from git+<repository-url> controlling-agent
```

## How It Works

### Basic Agent (`controlling_agent.py`)

1. Sends a user prompt along with tool definitions to Claude
2. If Claude decides to use a tool, the code executes the corresponding Python function
3. Results are sent back to Claude for further reasoning
4. The loop continues until Claude provides a final text response

### Structured Output Agent (`controlling_agent_json.py`)

1. Defines a Pydantic model (`GridStatusReport`) with the expected response structure
2. Converts the model to a JSON schema and registers it as a "fake" tool
3. When Claude calls `generate_final_report`, the code captures the validated parameters
4. The response is guaranteed to match the Pydantic schema

## Example Output

The structured agent returns a `GridStatusReport` with:
- `alert_level`: CRITICAL, WARNING, or OK
- `dispatch_action`: REDISTRIBUTE, HOLD, or REDUCE
- `estimated_cost_impact_eur`: Cost impact in Euros
- `justification_de`: Technical justification in German

## License

MIT
