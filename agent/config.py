"""Settings for Holly. Change them here, or override them with environment variables."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Which Ollama model to use. It must support tool calling.
MODEL = os.getenv("HOLLY_MODEL", "qwen3:4b")

# Where the Ollama server is running. This is Ollama's default address.
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# Where Holly keeps your gift list and reads your notes from.
DATA_DIR = Path(os.getenv("HOLLY_DATA_DIR", str(PROJECT_ROOT / "data")))
GIFTS_FILE = DATA_DIR / "gifts.json"
NOTES_DIR = DATA_DIR / "notes"

# Starting budget, used until you set your own.
DEFAULT_BUDGET = float(os.getenv("HOLLY_BUDGET", "500"))

# Most model calls Holly may make to answer one message.
MAX_STEPS = int(os.getenv("HOLLY_MAX_STEPS", "6"))

# Most messages kept in the conversation before old ones are dropped.
MAX_HISTORY = int(os.getenv("HOLLY_MAX_HISTORY", "30"))

# Settings passed to the model. A low temperature makes tool use more reliable,
# and a bigger context window leaves room for tool results.
MODEL_OPTIONS = {
    "temperature": float(os.getenv("HOLLY_TEMPERATURE", "0.2")),
    "num_ctx": int(os.getenv("HOLLY_NUM_CTX", "8192")),
}

# Thinking models (like Qwen3) reason before they answer. That's slower, so
# it's off by default. Set HOLLY_THINK=true to turn it on.
THINK = os.getenv("HOLLY_THINK", "false").lower() == "true"

# Print each tool call in the terminal, so you can see what the agent is doing.
SHOW_TOOL_CALLS = os.getenv("HOLLY_SHOW_TOOLS", "true").lower() == "true"
