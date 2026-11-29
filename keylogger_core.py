"""Visible, application-scoped keyboard event listener.

This listener observes events only while the designated Tkinter test Entry
has focus. It does not install Windows-wide hooks or monitor other apps.
"""

from typing import Callable, Dict, List, Optional


_MODIFIER_KEYS = {
    "Shift_L": "Shift",
    "Shift_R": "Shift",
    "Control_L": "Ctrl",
    "Control_R": "Ctrl",
    "Alt_L": "Alt",
    "Alt_R": "Alt",
    "Meta_L": "Win",
    "Meta_R": "Win",
}


class KeyboardInputListener:
    def __init__(self, widget, on_event: Callable[[Dict], None], app_context: str):
        self.widget = widget
        self.on_event = on_event
        self.app_context = app_context
        self.running = False
        self._bindings: List[tuple] = []
        self._held_modifiers = set()

    def start(self) -> None:
        """Begin observing key events in the supplied widget only."""
        if self.running:
            return

        press_id = self.widget.bind("<KeyPress>", self._on_key_down, add="+")
        release_id = self.widget.bind("<KeyRelease>", self._on_key_up, add="+")
        self._bindings = [("<KeyPress>", press_id), ("<KeyRelease>", release_id)]
        self._held_modifiers.clear()
        self.running = True

    def stop(self) -> None:
        """Stop observing the supplied widget."""
        if not self.running:
            return

        for sequence, func_id in self._bindings:
            if func_id:
                self.widget.unbind(sequence, func_id)

        self._bindings.clear()
        self._held_modifiers.clear()
        self.running = False

    def _on_key_down(self, event) -> None:
        self._emit(event, "KEY_DOWN")

    def _on_key_up(self, event) -> None:
        self._emit(event, "KEY_UP")

    def _emit(self, event, event_type: str) -> None:
        key_name = str(getattr(event, "keysym", "Unknown") or "Unknown")
        modifier_name: Optional[str] = _MODIFIER_KEYS.get(key_name)

        if event_type == "KEY_DOWN" and modifier_name:
            self._held_modifiers.add(modifier_name)

        modifiers = sorted(self._held_modifiers)

        # Only printable characters typed in this visible test field are kept.
        character = ""
        raw_character = getattr(event, "char", "") or ""
        if event_type == "KEY_DOWN" and len(raw_character) == 1 and raw_character.isprintable():
            character = raw_character

        raw_event = {
            "event_type": event_type,
            "key_code": int(getattr(event, "keycode", 0) or 0),
            "key_name": key_name,
            "character": character,
            "modifiers": modifiers,
            "app_context": self.app_context,
        }
        self.on_event(raw_event)

        if event_type == "KEY_UP" and modifier_name:
            self._held_modifiers.discard(modifier_name)
