"""Tkinter dashboard for the visible, in-application keyboard test lab."""

import tkinter as tk
from tkinter import ttk, messagebox

from database_manager import SQLiteLocalDB
from event_processor import EventProcessor
from keylogger_core import KeyboardInputListener


class LogViewerDashboard:
    def __init__(self, root=None, db_path="keyboard_events.db"):
        self.root = root or tk.Tk()
        self.root.title("Keyboard Event Audit Lab")
        self.root.geometry("1000x620")
        self.root.minsize(800, 450)

        self.db = SQLiteLocalDB(db_path)
        self.processor = EventProcessor()
        self.listener = None
        self.is_logging = False

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.load_all()

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=10)
        outer.pack(fill="both", expand=True)

        ttk.Label(
            outer,
            text="Keyboard Event Audit Lab",
            font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            outer,
            text=(
                "Visible test only: events are observed only while the test field below "
                "has focus. Use dummy text; never enter passwords or private information."
            ),
            wraplength=950,
        ).pack(anchor="w", pady=(4, 10))

        test_frame = ttk.LabelFrame(outer, text="Authorized test input", padding=8)
        test_frame.pack(fill="x", pady=(0, 8))
        self.test_entry = ttk.Entry(test_frame)
        self.test_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.start_button = ttk.Button(test_frame, text="Start logging", command=self.start_logging)
        self.start_button.pack(side="left", padx=3)
        self.stop_button = ttk.Button(
            test_frame, text="Stop logging", command=self.stop_logging, state="disabled"
        )
        self.stop_button.pack(side="left", padx=3)

        self.status_var = tk.StringVar(value="Status: stopped")
        ttk.Label(outer, textvariable=self.status_var).pack(anchor="w", pady=(0, 8))

        tools = ttk.Frame(outer)
        tools.pack(fill="x", pady=(0, 8))
        ttk.Label(tools, text="Search stored events:").pack(side="left")
        self.search_entry = ttk.Entry(tools, width=32)
        self.search_entry.pack(side="left", padx=6)
        ttk.Button(tools, text="Search", command=self.run_query).pack(side="left", padx=3)
        ttk.Button(tools, text="Load latest", command=self.load_all).pack(side="left", padx=3)

        table_frame = ttk.Frame(outer)
        table_frame.pack(fill="both", expand=True)
        columns = ("id", "timestamp", "event_type", "key_name", "key_code", "character", "modifiers", "duration")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")

        headings = {
            "id": "ID",
            "timestamp": "UTC timestamp",
            "event_type": "Event",
            "key_name": "Key",
            "key_code": "Key code",
            "character": "Character",
            "modifiers": "Modifiers",
            "duration": "Duration (s)",
        }
        widths = {
            "id": 55, "timestamp": 205, "event_type": 95, "key_name": 105,
            "key_code": 80, "character": 85, "modifiers": 110, "duration": 95,
        }
        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(column, width=widths[column], minwidth=45, stretch=True)

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        x_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

    def start_logging(self):
        if self.is_logging:
            return
        self.listener = KeyboardInputListener(
            widget=self.test_entry,
            on_event=self.on_raw_event,
            app_context="Keyboard Event Audit Lab",
        )
        self.listener.start()
        self.is_logging = True
        self.status_var.set("Status: logging only while the test field has focus")
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.test_entry.focus_set()

    def stop_logging(self):
        if self.listener is not None:
            self.listener.stop()
        self.processor.reset_pressed_state()
        self.is_logging = False
        self.status_var.set("Status: stopped")
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")

    def on_raw_event(self, raw_event):
        try:
            record = self.processor.normalize_event(raw_event)
            record_id = self.db.insert_event(record)
            self._insert_row(record_id, record)
        except (ValueError, TypeError, RuntimeError) as exc:
            messagebox.showerror("Event processing error", str(exc), parent=self.root)

    def _insert_row(self, record_id, record):
        self.tree.insert(
            "",
            "end",
            values=(
                record_id,
                record["timestamp"],
                record["event_type"],
                record["key_name"],
                record["key_code"],
                repr(record["character"]) if record["character"] else "",
                record["modifiers"],
                f"{record['duration']:.3f}",
            ),
        )
        self.tree.yview_moveto(1.0)

    def _show_records(self, records):
        self.tree.delete(*self.tree.get_children())
        # Display oldest-to-newest within the returned newest-first page.
        for record in reversed(records):
            self._insert_row(record["id"], record)

    def load_all(self):
        self._show_records(self.db.get_all_events(limit=500))

    def run_query(self):
        search_text = self.search_entry.get().strip()
        if not search_text:
            self.load_all()
            return
        self._show_records(self.db.search_events(search_text, limit=500))

    def on_close(self):
        self.stop_logging()
        self.db.close()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
