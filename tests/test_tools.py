"""Tests for Holly's tools. No model needed: we call the functions directly."""

from datetime import date

import pytest
from ollama._utils import convert_function_to_tool

from agent.storage import GiftStore
from agent.tools import build_tools


@pytest.fixture
def tools(tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "recipes.md").write_text("Gingerbread\n- 1 tbsp ground ginger\n", encoding="utf-8")
    (notes / "todo.md").write_text("- Order the turkey\n", encoding="utf-8")
    store = GiftStore(tmp_path / "gifts.json", default_budget=200)
    found = build_tools(store, notes, today=lambda: date(2026, 12, 1))
    return {tool.__name__: tool for tool in found}


def test_every_tool_converts_to_an_ollama_tool(tools):
    for tool in tools.values():
        definition = convert_function_to_tool(tool)
        assert definition.function.name == tool.__name__
        assert definition.function.description


def test_add_and_list_gifts(tools):
    assert tools["list_gifts"]() == "The gift list is empty."
    assert tools["add_gift"]("Mum", "wool scarf", 25) == "Added wool scarf for Mum ($25.00)."
    assert "Mum: wool scarf ($25.00) [not bought yet]" in tools["list_gifts"]()


def test_price_sent_as_text_still_works(tools):
    assert "($12.50)" in tools["add_gift"]("Sam", "socks", "12.5")


def test_negative_price_is_rejected(tools):
    assert tools["add_gift"]("Sam", "socks", -5).startswith("Error")


def test_gifts_survive_a_restart(tmp_path, tools):
    tools["add_gift"]("Dad", "book", 18)
    fresh = build_tools(GiftStore(tmp_path / "gifts.json"), tmp_path / "notes")
    assert "Dad: book" in {t.__name__: t for t in fresh}["list_gifts"]()


def test_mark_bought_with_partial_name(tools):
    tools["add_gift"]("Mum", "wool scarf", 25)
    assert tools["mark_bought"]("mum", "scarf") == "Marked wool scarf for Mum as bought."
    assert "[bought]" in tools["list_gifts"]()


def test_mark_bought_needs_a_clear_match(tools):
    tools["add_gift"]("Mum", "scarf", 25)
    tools["add_gift"]("Mum", "gloves", 15)
    assert "several matching gifts" in tools["mark_bought"]("Mum")
    assert tools["mark_bought"]("Grandpa", "pipe").startswith("Error")


def test_remove_gift(tools):
    tools["add_gift"]("Mum", "scarf", 25)
    assert tools["remove_gift"]("Mum") == "Removed scarf for Mum."
    assert tools["list_gifts"]() == "The gift list is empty."


def test_budget_summary(tools):
    tools["set_budget"](100)
    tools["add_gift"]("Mum", "scarf", 25)
    tools["add_gift"]("Dad", "book", 18)
    tools["mark_bought"]("Dad")
    assert tools["budget_summary"]() == (
        "Budget: $100.00. Planned: $43.00. Already spent: $18.00. $57.00 left."
    )


def test_budget_summary_when_over_budget(tools):
    tools["set_budget"](20)
    tools["add_gift"]("Mum", "scarf", 25)
    assert "$5.00 OVER budget" in tools["budget_summary"]()


def test_days_until(tools):
    assert tools["days_until"](12, 25) == "24 days until 2026-12-25."
    assert tools["days_until"](1, 1) == "31 days until 2027-01-01."
    assert tools["days_until"](12, 1) == "That's today (2026-12-01)!"
    assert tools["days_until"](2, 30).startswith("Error")


def test_notes(tools):
    assert tools["list_notes"]() == "- recipes.md\n- todo.md"
    assert "ground ginger" in tools["read_note"]("RECIPES.md")
    assert tools["search_notes"]("turkey") == "todo.md line 1: - Order the turkey"
    assert tools["search_notes"]("reindeer") == "No notes mention 'reindeer'."


def test_read_note_cannot_escape_the_notes_folder(tmp_path, tools):
    (tmp_path / "secret.md").write_text("top secret", encoding="utf-8")
    assert tools["read_note"]("../secret.md").startswith("Error")
