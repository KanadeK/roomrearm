"""Built-in room contract used by the 60-second demo."""

from __future__ import annotations

DEMO_DOCUMENT: dict[str, object] = {
    "schema_version": 1,
    "room": "Clockwork Study",
    "resetters": 2,
    "resources": ["master-key", "zone-study", "zone-library"],
    "initial_state": {
        "desk_safe": "open",
        "library_book": "removed",
        "brass_key": "with players",
    },
    "ready_state": {
        "desk_safe": "locked",
        "library_book": "shelved",
        "brass_key": "hidden",
    },
    "tasks": [
        {
            "id": "lock-desk-safe",
            "title": "Reset and lock the desk safe",
            "location": "Study desk",
            "duration_minutes": 2,
            "after": [],
            "resources": ["master-key", "zone-study"],
            "sets": {"desk_safe": "locked"},
        },
        {
            "id": "shelve-library-book",
            "title": "Return the cipher book to shelf seven",
            "location": "Library",
            "duration_minutes": 3,
            "after": [],
            "resources": ["zone-library"],
            "sets": {"library_book": "shelved"},
        },
        {
            "id": "hide-brass-key",
            "title": "Hide the brass key inside the desk safe",
            "location": "Study desk",
            "duration_minutes": 1,
            "after": ["lock-desk-safe"],
            "resources": ["zone-study"],
            "sets": {"brass_key": "hidden"},
        },
    ],
}
