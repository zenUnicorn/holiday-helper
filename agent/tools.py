"""The tools Holly can call.

Each tool is a plain Python function. The Ollama library reads its name, type
hints and docstring, and turns them into a tool definition the model can use.
So the docstrings here aren't just comments: the model reads them.

Every tool returns a short string, because that's what goes back to the model.
"""

from datetime import date
from pathlib import Path
from typing import Callable

from agent.storage import GiftStore

NOTE_EXTENSIONS = {".md", ".txt"}
MAX_NOTE_CHARS = 4000
MAX_SEARCH_RESULTS = 20


def _money(amount: float) -> str:
    return f"${amount:,.2f}"


def _find_gifts(gifts: list, recipient: str, gift: str) -> list:
    """Return the positions of gifts that match a recipient and (part of) a gift name."""
    recipient = recipient.strip().lower()
    gift = gift.strip().lower()
    return [
        i
        for i, item in enumerate(gifts)
        if item["recipient"].lower() == recipient and gift in item["gift"].lower()
    ]


def build_tools(
    store: GiftStore,
    notes_dir: Path,
    today: Callable[[], date] = date.today,
) -> list:
    """Create Holly's tools, wired to a gift store and a notes folder."""
    notes_dir = Path(notes_dir)

    def add_gift(recipient: str, gift: str, price: float) -> str:
        """Add a gift idea to the gift list.

        Args:
            recipient: Who the gift is for, for example "Mum"
            gift: What the gift is, for example "wool scarf"
            price: The price in dollars, for example 25
        """
        price = float(price)  # Small models sometimes send numbers as text.
        if price < 0:
            return "Error: price can't be negative."
        data = store.load()
        data["gifts"].append(
            {"recipient": recipient.strip(), "gift": gift.strip(), "price": price, "bought": False}
        )
        store.save(data)
        return f"Added {gift.strip()} for {recipient.strip()} ({_money(price)})."

    def list_gifts() -> str:
        """List every gift on the gift list, with prices and whether each one is bought."""
        gifts = store.load()["gifts"]
        if not gifts:
            return "The gift list is empty."
        lines = [
            f"- {g['recipient']}: {g['gift']} ({_money(g['price'])}) "
            f"[{'bought' if g['bought'] else 'not bought yet'}]"
            for g in gifts
        ]
        return "\n".join(lines)

    def mark_bought(recipient: str, gift: str = "") -> str:
        """Mark a gift as bought.

        Args:
            recipient: Who the gift is for
            gift: The gift name, or part of it. Use an empty string if the person has only one gift.
        """
        data = store.load()
        matches = _find_gifts(data["gifts"], recipient, gift)
        if not matches:
            return f"Error: no gift found for {recipient} matching '{gift}'. Use list_gifts to check."
        if len(matches) > 1:
            names = ", ".join(data["gifts"][i]["gift"] for i in matches)
            return f"Error: {recipient} has several matching gifts ({names}). Say which one."
        item = data["gifts"][matches[0]]
        item["bought"] = True
        store.save(data)
        return f"Marked {item['gift']} for {item['recipient']} as bought."

    def remove_gift(recipient: str, gift: str = "") -> str:
        """Remove a gift from the gift list.

        Args:
            recipient: Who the gift is for
            gift: The gift name, or part of it. Use an empty string if the person has only one gift.
        """
        data = store.load()
        matches = _find_gifts(data["gifts"], recipient, gift)
        if not matches:
            return f"Error: no gift found for {recipient} matching '{gift}'. Use list_gifts to check."
        if len(matches) > 1:
            names = ", ".join(data["gifts"][i]["gift"] for i in matches)
            return f"Error: {recipient} has several matching gifts ({names}). Say which one."
        item = data["gifts"].pop(matches[0])
        store.save(data)
        return f"Removed {item['gift']} for {item['recipient']}."

    def set_budget(amount: float) -> str:
        """Set the total holiday gift budget.

        Args:
            amount: The total budget in dollars, for example 400
        """
        amount = float(amount)
        if amount < 0:
            return "Error: the budget can't be negative."
        data = store.load()
        data["budget"] = amount
        store.save(data)
        return f"Budget set to {_money(amount)}."

    def budget_summary() -> str:
        """Show the budget, how much is planned and spent, and how much is left."""
        data = store.load()
        budget = data["budget"]
        planned = sum(g["price"] for g in data["gifts"])
        spent = sum(g["price"] for g in data["gifts"] if g["bought"])
        left = budget - planned
        status = f"{_money(left)} left" if left >= 0 else f"{_money(-left)} OVER budget"
        return (
            f"Budget: {_money(budget)}. Planned: {_money(planned)}. "
            f"Already spent: {_money(spent)}. {status}."
        )

    def days_until(month: int, day: int) -> str:
        """Count the days from today until a date, for example Christmas is month 12, day 25.

        Args:
            month: The month number, 1 to 12
            day: The day of the month, 1 to 31
        """
        month, day = int(month), int(day)
        now = today()
        try:
            target = date(now.year, month, day)
            if target < now:
                target = date(now.year + 1, month, day)
        except ValueError:
            return f"Error: {month}/{day} isn't a valid date."
        days = (target - now).days
        if days == 0:
            return f"That's today ({target.isoformat()})!"
        return f"{days} days until {target.isoformat()}."

    def _note_files() -> list:
        if not notes_dir.exists():
            return []
        return sorted(p for p in notes_dir.iterdir() if p.is_file() and p.suffix in NOTE_EXTENSIONS)

    def list_notes() -> str:
        """List the note files the user has saved."""
        files = _note_files()
        if not files:
            return "There are no notes yet."
        return "\n".join(f"- {p.name}" for p in files)

    def read_note(filename: str) -> str:
        """Read one of the user's note files.

        Args:
            filename: The note's file name, for example "recipes.md"
        """
        wanted = Path(filename).name  # Strips folders, so the agent can't read outside notes/.
        for path in _note_files():
            if path.name.lower() == wanted.lower():
                text = path.read_text(encoding="utf-8")
                if len(text) > MAX_NOTE_CHARS:
                    text = text[:MAX_NOTE_CHARS] + "\n[...note cut short...]"
                return text
        available = ", ".join(p.name for p in _note_files()) or "none"
        return f"Error: no note called '{filename}'. Available notes: {available}."

    def search_notes(query: str) -> str:
        """Search all of the user's notes for a word or phrase.

        Args:
            query: The word or phrase to look for, for example "ginger"
        """
        query = query.strip().lower()
        if not query:
            return "Error: give a word or phrase to search for."
        results = []
        for path in _note_files():
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                if query in line.lower():
                    results.append(f"{path.name} line {number}: {line.strip()}")
        if not results:
            return f"No notes mention '{query}'."
        return "\n".join(results[:MAX_SEARCH_RESULTS])

    return [
        add_gift,
        list_gifts,
        mark_bought,
        remove_gift,
        set_budget,
        budget_summary,
        days_until,
        list_notes,
        read_note,
        search_notes,
    ]
