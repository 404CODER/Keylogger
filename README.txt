KEYBOARD EVENT AUDIT LAB
========================

This is a visible, application-scoped keyboard event test application.
It records input only while the designated test Entry widget has focus.
It does not install global Windows hooks or monitor other applications.

Requirements:
- Windows 10/11
- Python 3.9 or newer
- Tkinter (normally included with the official python.org Windows installer)

Run:
1. Open Command Prompt in this folder.
2. Run: python main.py
3. Click "Start logging".
4. Type dummy test text only in the "Authorized test input" field.
5. Click "Stop logging" to stop event recording.
6. Use Search or Load latest to inspect saved records.

The SQLite database is created as keyboard_events.db in the current folder.
Do not enter passwords or private information into the test field.

No third-party Python packages are required.
