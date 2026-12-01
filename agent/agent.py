"""The agent loop: talk to the model, run the tools it asks for, repeat."""

from datetime import date
from typing import Callable, Optional

SYSTEM_PROMPT = """You are Holly, a cheerful holiday helper running on the user's own computer.
You help with their gift list, their holiday budget, countdowns to dates, and their notes.

Rules:
- Use a tool whenever the answer depends on the gift list, the budget, a date or the notes. Never guess these.
- When the user mentions a gift idea with a price, add it with add_gift.
- Use the names exactly as the user writes them.
- After using tools, answer in one to three short, friendly sentences.
- If a tool returns an error, fix the request and try again, or ask the user.

Today's date is {today}."""

FALLBACK_REPLY = "Sorry, I got stuck on that one. Could you ask it a simpler way?"

# Called after each tool runs: (tool name, arguments, result).
ToolCallback = Callable[[str, dict, str], None]


class Agent:
    """A small tool-calling agent built on the Ollama chat API."""

    def __init__(
        self,
        client,
        model: str,
        tools: list,
        max_steps: int = 6,
        max_history: int = 30,
        options: Optional[dict] = None,
        think: Optional[bool] = None,
        today: Callable[[], date] = date.today,
    ):
        self.client = client
        self.model = model
        self.tools = {tool.__name__: tool for tool in tools}
        self.max_steps = max_steps
        self.max_history = max_history
        self.options = options or {}
        self.think = think
        self.today = today
        self.reset()

    def reset(self) -> None:
        """Forget the conversation and start fresh (saved data is kept)."""
        prompt = SYSTEM_PROMPT.format(today=self.today().strftime("%A, %B %d, %Y"))
        self.messages = [{"role": "system", "content": prompt}]

    def ask(self, user_text: str, on_tool_call: Optional[ToolCallback] = None) -> str:
        """Send one user message and return Holly's final reply."""
        self.messages.append({"role": "user", "content": user_text})
        self._trim_history()

        for _ in range(self.max_steps):
            response = self.client.chat(**self._chat_args())
            message = response.message
            self.messages.append(message)

            # No tool calls means the model has written its final answer.
            if not message.tool_calls:
                return (message.content or "").strip() or FALLBACK_REPLY

            # Run every tool the model asked for and hand back the results.
            for call in message.tool_calls:
                name = call.function.name
                args = dict(call.function.arguments or {})
                result = self._run_tool(name, args)
                if on_tool_call:
                    on_tool_call(name, args, result)
                self.messages.append({"role": "tool", "content": result, "tool_name": name})

        return FALLBACK_REPLY

    def _chat_args(self) -> dict:
        args = {
            "model": self.model,
            "messages": self.messages,
            "tools": list(self.tools.values()),
            "options": self.options,
        }
        if self.think is not None:
            args["think"] = self.think
        return args

    def _run_tool(self, name: str, args: dict) -> str:
        """Run one tool, turning every kind of failure into a message the model can read."""
        tool = self.tools.get(name)
        if tool is None:
            available = ", ".join(self.tools)
            return f"Error: there is no tool called '{name}'. Available tools: {available}."
        try:
            return str(tool(**args))
        except TypeError as error:
            return f"Error: wrong arguments for {name}: {error}"
        except (ValueError, KeyError) as error:
            return f"Error: {name} failed: {error}"

    def _trim_history(self) -> None:
        """Drop the oldest messages once the conversation gets long.

        The system prompt always stays, and the kept history always starts at a
        user message, so a tool result is never separated from its tool call.
        """
        if len(self.messages) <= self.max_history:
            return
        history = self.messages[1:]
        cut = len(history) - (self.max_history - 1)
        while cut < len(history) and _role(history[cut]) != "user":
            cut += 1
        self.messages = [self.messages[0]] + history[cut:]


def _role(message) -> str:
    """Messages can be plain dicts (ours) or Message objects (from Ollama)."""
    return message["role"] if isinstance(message, dict) else message.role
