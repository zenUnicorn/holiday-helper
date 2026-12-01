"""Tests for the agent loop, using a fake model so Ollama doesn't need to run."""

from datetime import date

from ollama import ChatResponse, Message

from agent.agent import FALLBACK_REPLY, Agent
from agent.storage import GiftStore
from agent.tools import build_tools


def reply(text):
    return ChatResponse(model="fake", message=Message(role="assistant", content=text))


def tool_call(name, **arguments):
    call = Message.ToolCall(function=Message.ToolCall.Function(name=name, arguments=arguments))
    return ChatResponse(model="fake", message=Message(role="assistant", content="", tool_calls=[call]))


class FakeClient:
    """Plays back scripted responses and records every request."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def chat(self, **kwargs):
        self.requests.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.responses.pop(0)


def make_agent(tmp_path, responses, **kwargs):
    client = FakeClient(responses)
    tools = build_tools(GiftStore(tmp_path / "gifts.json"), tmp_path / "notes")
    agent = Agent(client, "fake-model", tools, today=lambda: date(2026, 12, 1), **kwargs)
    return agent, client


def test_plain_answer_without_tools(tmp_path):
    agent, client = make_agent(tmp_path, [reply("Hi there!")])
    assert agent.ask("Hello") == "Hi there!"
    assert len(client.requests) == 1


def test_tool_call_then_answer(tmp_path):
    agent, client = make_agent(
        tmp_path,
        [tool_call("add_gift", recipient="Mum", gift="scarf", price=25), reply("Added the scarf!")],
    )
    seen = []
    answer = agent.ask("Add a scarf for Mum, $25", on_tool_call=lambda *call: seen.append(call))

    assert answer == "Added the scarf!"
    assert seen[0][0] == "add_gift"
    # The second request must include the tool result for the model to read.
    tool_message = client.requests[1]["messages"][-1]
    assert tool_message == {"role": "tool", "content": "Added scarf for Mum ($25.00).", "tool_name": "add_gift"}


def test_unknown_tool_is_reported_to_the_model(tmp_path):
    agent, client = make_agent(tmp_path, [tool_call("order_pizza"), reply("Sorry!")])
    agent.ask("Order a pizza")
    assert "no tool called 'order_pizza'" in client.requests[1]["messages"][-1]["content"]


def test_bad_arguments_are_reported_to_the_model(tmp_path):
    agent, client = make_agent(tmp_path, [tool_call("add_gift", recipient="Mum"), reply("Oops")])
    agent.ask("Add something for Mum")
    assert "wrong arguments for add_gift" in client.requests[1]["messages"][-1]["content"]


def test_bad_number_is_reported_to_the_model(tmp_path):
    agent, client = make_agent(
        tmp_path, [tool_call("set_budget", amount="lots"), reply("Oops")]
    )
    agent.ask("Set my budget to lots")
    assert "set_budget failed" in client.requests[1]["messages"][-1]["content"]


def test_step_limit_stops_endless_tool_calls(tmp_path):
    agent, client = make_agent(tmp_path, [tool_call("list_gifts")] * 3, max_steps=3)
    assert agent.ask("Loop forever") == FALLBACK_REPLY
    assert len(client.requests) == 3


def test_think_is_only_sent_when_set(tmp_path):
    agent, client = make_agent(tmp_path, [reply("a")])
    agent.ask("hi")
    assert "think" not in client.requests[0]

    agent, client = make_agent(tmp_path, [reply("b")], think=False)
    agent.ask("hi")
    assert client.requests[0]["think"] is False


def test_reset_keeps_only_the_system_prompt(tmp_path):
    agent, _ = make_agent(tmp_path, [reply("Hi")])
    agent.ask("Hello")
    agent.reset()
    assert len(agent.messages) == 1
    assert "Tuesday, December 01, 2026" in agent.messages[0]["content"]


def test_history_is_trimmed_at_a_user_message(tmp_path):
    responses = []
    for _ in range(10):
        responses += [tool_call("list_gifts"), reply("Done")]
    agent, client = make_agent(tmp_path, responses, max_history=8)
    for i in range(10):
        agent.ask(f"Message {i}")
        # Just before each request, history starts with system then a user message.
        sent = client.requests[-2]["messages"]
        assert sent[0]["role"] == "system"
        assert sent[1]["role"] == "user"
    assert len(client.requests[-2]["messages"]) <= 8
