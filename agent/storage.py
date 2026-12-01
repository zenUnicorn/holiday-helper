"""Saves Holly's budget and gift list to a JSON file, so they survive restarts."""

import json
from pathlib import Path


class GiftStore:
    """Loads and saves the gift list and budget as JSON."""

    def __init__(self, path: Path, default_budget: float = 500.0):
        self.path = Path(path)
        self.default_budget = default_budget

    def load(self) -> dict:
        """Return the saved data, or an empty list if nothing is saved yet."""
        if not self.path.exists():
            return {"budget": self.default_budget, "gifts": []}
        try:
            with self.path.open(encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as error:
            raise ValueError(f"{self.path} is not valid JSON: {error}") from error

    def save(self, data: dict) -> None:
        """Write the data safely: write a temporary file, then swap it in."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.path.with_suffix(".tmp")
        temp_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temp_path.replace(self.path)
