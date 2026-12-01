"""Chat with Holly in your terminal. Run: python main.py"""

import sys

import ollama

from agent import config
from agent.agent import Agent
from agent.storage import GiftStore
from agent.tools import build_tools

HELP_TEXT = """Commands:
  /help   show this help
  /reset  start a new conversation (your gift list is kept)
  /quit   exit Holly

Try asking:
  Add a wool scarf for Mum, it's $25
  How much of my budget is left?
  How many days until Christmas?
  What do I need for the gingerbread cookies?"""


def check_model(client: ollama.Client, model: str) -> list:
    """Make sure Ollama is running and the model is ready. Return its capabilities."""
    try:
        info = client.show(model)
    except ConnectionError:
        sys.exit("Can't reach Ollama. Start the Ollama app (or run `ollama serve`) and try again.")
    except ollama.ResponseError:
        sys.exit(f"The model '{model}' isn't downloaded yet. Run: ollama pull {model}")

    capabilities = info.capabilities or []
    if capabilities and "tools" not in capabilities:
        sys.exit(f"'{model}' doesn't support tool calling. Try qwen3:4b or llama3.2:3b.")
    return capabilities


def print_tool_call(name: str, args: dict, result: str) -> None:
    arg_text = ", ".join(f"{key}={value!r}" for key, value in args.items())
    first_line = result.splitlines()[0] if result else ""
    print(f"  [tool] {name}({arg_text}) -> {first_line}")


def main() -> None:
    client = ollama.Client(host=config.OLLAMA_HOST)
    capabilities = check_model(client, config.MODEL)

    # Only send the "think" setting to models that understand it.
    think = config.THINK if "thinking" in capabilities else None

    store = GiftStore(config.GIFTS_FILE, default_budget=config.DEFAULT_BUDGET)
    agent = Agent(
        client=client,
        model=config.MODEL,
        tools=build_tools(store, config.NOTES_DIR),
        max_steps=config.MAX_STEPS,
        max_history=config.MAX_HISTORY,
        options=config.MODEL_OPTIONS,
        think=think,
    )
    on_tool_call = print_tool_call if config.SHOW_TOOL_CALLS else None

    print(f"Holly is ready (model: {config.MODEL}). Type /help for ideas, /quit to leave.\n")

    while True:
        try:
            user_text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nHappy holidays!")
            break

        if not user_text:
            continue
        if user_text == "/quit":
            print("Happy holidays!")
            break
        if user_text == "/help":
            print(HELP_TEXT + "\n")
            continue
        if user_text == "/reset":
            agent.reset()
            print("Started a new conversation.\n")
            continue

        try:
            reply = agent.ask(user_text, on_tool_call=on_tool_call)
        except ollama.ResponseError as error:
            reply = f"Ollama returned an error: {error.error}"
        except ConnectionError:
            reply = "Lost the connection to Ollama. Is it still running?"
        print(f"Holly: {reply}\n")


if __name__ == "__main__":
    main()
