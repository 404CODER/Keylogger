"""Normalize application-scoped Tkinter keyboard events."""

import json
from typing import Dict, Tuple

from timestamp_module import TimestampGenerator


class EventProcessor:
    def __init__(self):
        # Key identity -> monotonic time when its KEY_DOWN event was observed.
        self._pressed_at: Dict[Tuple[int, str], float] = {}

    def normalize_event(self, raw_event: Dict) -> Dict:
        event_type = raw_event.get("event_type")
        if event_type not in {"KEY_DOWN", "KEY_UP"}:
            raise ValueError(f"Unsupported event_type: {event_type!r}")

        key_code = int(raw_event.get("key_code", 0) or 0)
        key_name = str(raw_event.get("key_name", "Unknown"))
        key_id = (key_code, key_name)
        now = TimestampGenerator.get_monotonic()
        duration = 0.0

        if event_type == "KEY_DOWN":
            # Do not reset the original time when the OS sends key-repeat events.
            self._pressed_at.setdefault(key_id, now)
        else:
            started_at = self._pressed_at.pop(key_id, None)
            if started_at is not None:
                duration = max(0.0, now - started_at)

        modifiers = raw_event.get("modifiers", [])
        if not isinstance(modifiers, list):
            modifiers = [str(modifiers)]
        modifiers = [str(item) for item in modifiers]

        character = str(raw_event.get("character", "") or "")
        if len(character) != 1 or not character.isprintable():
            character = ""

        return {
            "timestamp": TimestampGenerator.generate_timestamp(),
            "event_type": event_type,
            "key_code": key_code,
            "key_name": key_name,
            "character": character,
            "modifiers": ",".join(modifiers),
            "modifiers_json": json.dumps(modifiers),
            "app_context": str(raw_event.get("app_context", "")),
            "duration": duration,
        }

    def reset_pressed_state(self) -> None:
        """Clear incomplete key holds when logging is stopped or restarted."""
        self._pressed_at.clear()

    # Keep the old method name as a convenient alias for existing code.
    def process_event(self, raw_event: Dict) -> Dict:
        return self.normalize_event(raw_event)
