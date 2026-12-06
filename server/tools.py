"""The tools this server exposes.

Kept deliberately small and dependency-free: a calculator, a word counter,
and a notes store (create + search) backed by a JSON file. Real servers
swap these bodies for database queries and API calls; the protocol layer
does not change.
"""
from __future__ import annotations

import json
import os
import re

NOTES_FILE = os.environ.get("NOTES_FILE", "notes.json")

_ALLOWED_CHARS = set("0123456789+-*/(). %")


def calculator(expression: str) -> str:
    if not set(expression) <= _ALLOWED_CHARS:
        raise ValueError("expression contains characters that are not arithmetic")
    return str(eval(expression, {"__builtins__": {}}, {}))


def word_count(text: str) -> str:
    words = re.findall(r"\S+", text)
    return json.dumps({"words": len(words), "characters": len(text)})


def _load_notes() -> list[dict]:
    if os.path.exists(NOTES_FILE):
        return json.loads(open(NOTES_FILE).read())
    return []


def note_add(title: str, body: str) -> str:
    notes = _load_notes()
    notes.append({"title": title, "body": body})
    with open(NOTES_FILE, "w") as fh:
        json.dump(notes, fh)
    return f"saved note '{title}' ({len(notes)} notes total)"


def note_search(query: str) -> str:
    hits = [n for n in _load_notes()
            if query.lower() in n["title"].lower() or query.lower() in n["body"].lower()]
    if not hits:
        return "no matching notes"
    return "\n".join(f"- {n['title']}: {n['body']}" for n in hits)


TOOLS = {
    "calculator": {
        "description": "Evaluate a basic arithmetic expression, e.g. '12 * (3 + 4)'.",
        "schema": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]},
        "fn": lambda a: calculator(a["expression"]),
    },
    "word_count": {
        "description": "Count words and characters in a text.",
        "schema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
        "fn": lambda a: word_count(a["text"]),
    },
    "note_add": {
        "description": "Save a short note with a title and body.",
        "schema": {"type": "object", "properties": {"title": {"type": "string"}, "body": {"type": "string"}}, "required": ["title", "body"]},
        "fn": lambda a: note_add(a["title"], a["body"]),
    },
    "note_search": {
        "description": "Search saved notes by keyword.",
        "schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        "fn": lambda a: note_search(a["query"]),
    },
}
