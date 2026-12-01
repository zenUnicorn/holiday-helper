"""Quick check that Ollama is running and your model answers. Run: python check_setup.py"""

import ollama

from agent import config

response = ollama.Client(host=config.OLLAMA_HOST).chat(
    model=config.MODEL,
    messages=[{"role": "user", "content": "Say hello in five words or fewer."}],
)
print(f"{config.MODEL} says: {response.message.content.strip()}")
