#!/usr/bin/env python3
"""
Claude Sessions TUI - View and resume all Claude Code sessions
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import DataTable, Footer, Header, Label, Static


class SessionData:
    """Represents a Claude Code session with all its messages."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.messages: list[dict] = []
        self.project: str = ""
        self.first_timestamp: int = 0
        self.last_timestamp: int = 0

    def add_message(self, entry: dict):
        self.messages.append(entry)
        ts = entry.get("timestamp", 0)
        if self.first_timestamp == 0 or ts < self.first_timestamp:
            self.first_timestamp = ts
        if ts > self.last_timestamp:
            self.last_timestamp = ts
        if entry.get("project") and not self.project:
            self.project = entry["project"]

    @property
    def message_count(self) -> int:
        return len(self.messages)

    @property
    def first_message(self) -> str:
        if self.messages:
            return self.messages[0].get("display", "")[:100]
        return ""

    @property
    def formatted_start_time(self) -> str:
        if self.first_timestamp:
            dt = datetime.fromtimestamp(self.first_timestamp / 1000)
            return dt.strftime("%Y-%m-%d %H:%M")
        return "Unknown"

    @property
    def formatted_last_time(self) -> str:
        if self.last_timestamp:
            dt = datetime.fromtimestamp(self.last_timestamp / 1000)
            return dt.strftime("%Y-%m-%d %H:%M")
        return "Unknown"

    @property
    def duration_str(self) -> str:
        if self.first_timestamp and self.last_timestamp:
            duration_ms = self.last_timestamp - self.first_timestamp
            duration_min = duration_ms / 1000 / 60
            if duration_min < 60:
                return f"{int(duration_min)}m"
            hours = int(duration_min / 60)
            mins = int(duration_min % 60)
            return f"{hours}h {mins}m"
        return "-"


def load_sessions(history_path: Path) -> dict[str, SessionData]:
    """Load all sessions from history.jsonl."""
    sessions: dict[str, SessionData] = {}

    if not history_path.exists():
        return sessions

    with open(history_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                session_id = entry.get("sessionId", "unknown")
                if session_id not in sessions:
                    sessions[session_id] = SessionData(session_id)
                sessions[session_id].add_message(entry)
            except json.JSONDecodeError:
                continue

    return sessions


class SessionDetailScreen(ModalScreen):
    """Modal screen showing session details."""

    BINDINGS = [
        Binding("escape", "dismiss", "Close"),
        Binding("r", "resume", "Resume Session"),
        Binding("q", "dismiss", "Close"),
    ]

    CSS = """
    SessionDetailScreen {
        align: center middle;
    }

    #detail-container {
        width: 90%;
        height: 85%;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }

    #detail-header {
        height: 3;
        background: $accent;
        padding: 0 1;
        margin-bottom: 1;
    }

    #detail-info {
        height: 5;
        margin-bottom: 1;
    }

    #messages-container {
        height: 1fr;
        border: solid $primary;
        padding: 1;
    }

    .info-label {
        color: $text-muted;
    }

    .info-value {
        color: $text;
    }

    .message-item {
        margin-bottom: 1;
        padding: 1;
        background: $surface-lighten-1;
    }

    .message-time {
        color: $text-muted;
        text-style: italic;
    }

    .message-text {
        color: $text;
    }
    """

    def __init__(self, session: SessionData):
        super().__init__()
        self.session = session

    def compose(self) -> ComposeResult:
        with Container(id="detail-container"):
            yield Static(
                f"Session: {self.session.session_id[:16]}...", id="detail-header"
            )

            with Horizontal(id="detail-info"):
                yield Static(
                    f"[bold]Project:[/bold] {self.session.project or 'Unknown'}\n"
                    f"[bold]Started:[/bold] {self.session.formatted_start_time}  "
                    f"[bold]Last:[/bold] {self.session.formatted_last_time}  "
                    f"[bold]Duration:[/bold] {self.session.duration_str}  "
                    f"[bold]Messages:[/bold] {self.session.message_count}"
                )

            yield Label("Messages (most recent first):", classes="info-label")

            with VerticalScroll(id="messages-container"):
                # Show messages in reverse chronological order
                for msg in reversed(self.session.messages[-50:]):  # Last 50 messages
                    ts = msg.get("timestamp", 0)
                    if ts:
                        dt = datetime.fromtimestamp(ts / 1000)
                        time_str = dt.strftime("%H:%M:%S")
                    else:
                        time_str = "??:??:??"

                    display = msg.get("display", "")
                    if len(display) > 200:
                        display = display[:200] + "..."

                    yield Static(
                        f"[dim]{time_str}[/dim] {display}", classes="message-item"
                    )

    def action_resume(self):
        """Resume this session."""
        self.dismiss(("resume", self.session))

    def action_dismiss(self):
        """Close the detail screen."""
        self.dismiss(None)


class ClaudeSessionsTUI(App):
    """Main TUI application for viewing Claude sessions."""

    TITLE = "Claude Session Manager"

    CSS = """
    Screen {
        background: $surface;
    }

    #main-container {
        width: 100%;
        height: 100%;
    }

    #stats-bar {
        height: 3;
        background: $primary;
        padding: 0 2;
        content-align: center middle;
    }

    #table-container {
        height: 1fr;
        padding: 1;
    }

    DataTable {
        height: 100%;
    }

    DataTable > .datatable--header {
        background: $accent;
        color: $text;
        text-style: bold;
    }

    DataTable > .datatable--cursor {
        background: $secondary;
        color: $text;
    }

    #help-bar {
        height: 1;
        background: $surface-darken-1;
        padding: 0 1;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("r", "resume_selected", "Resume"),
        Binding("enter", "view_details", "View Details"),
        Binding("d", "view_details", "Details"),
        Binding("s", "sort_date", "Sort by Date"),
        Binding("p", "sort_project", "Sort by Project"),
        Binding("m", "sort_messages", "Sort by Messages"),
        Binding("escape", "quit", "Quit"),
        Binding("?", "show_help", "Help"),
    ]

    def __init__(self):
        super().__init__()
        self.history_path = Path.home() / ".claude" / "history.jsonl"
        self.sessions: dict[str, SessionData] = {}
        self.session_list: list[SessionData] = []
        self.sort_key = "date"
        self.sort_reverse = True

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)

        with Vertical(id="main-container"):
            yield Static("Loading sessions...", id="stats-bar")

            with Container(id="table-container"):
                table = DataTable(id="sessions-table", cursor_type="row")
                table.add_columns(
                    "Session ID",
                    "Project",
                    "Started",
                    "Last Active",
                    "Duration",
                    "Msgs",
                )
                yield table

        yield Footer()

    def on_mount(self) -> None:
        """Load sessions when app starts."""
        self.load_and_display_sessions()

    def load_and_display_sessions(self) -> None:
        """Load sessions from file and display in table."""
        self.sessions = load_sessions(self.history_path)
        self.session_list = list(self.sessions.values())
        self.sort_sessions()
        self.refresh_table()
        self.update_stats()

    def sort_sessions(self) -> None:
        """Sort sessions based on current sort key."""
        if self.sort_key == "date":
            self.session_list.sort(
                key=lambda s: s.last_timestamp, reverse=self.sort_reverse
            )
        elif self.sort_key == "project":
            self.session_list.sort(
                key=lambda s: s.project.lower(), reverse=self.sort_reverse
            )
        elif self.sort_key == "messages":
            self.session_list.sort(
                key=lambda s: s.message_count, reverse=self.sort_reverse
            )

    def refresh_table(self) -> None:
        """Refresh the table with current session data."""
        table = self.query_one("#sessions-table", DataTable)
        table.clear()

        for session in self.session_list:
            # Truncate project path for display
            project = session.project
            if len(project) > 40:
                project = "..." + project[-37:]

            table.add_row(
                session.session_id[:12] + "...",
                project or "Unknown",
                session.formatted_start_time,
                session.formatted_last_time,
                session.duration_str,
                str(session.message_count),
                key=session.session_id,
            )

    def update_stats(self) -> None:
        """Update the stats bar."""
        total_sessions = len(self.sessions)
        total_messages = sum(s.message_count for s in self.sessions.values())
        unique_projects = len(
            set(s.project for s in self.sessions.values() if s.project)
        )

        stats_bar = self.query_one("#stats-bar", Static)
        stats_bar.update(
            f"[bold]Total Sessions:[/bold] {total_sessions}  |  "
            f"[bold]Total Messages:[/bold] {total_messages}  |  "
            f"[bold]Unique Projects:[/bold] {unique_projects}  |  "
            f"[bold]Sort:[/bold] {self.sort_key} {'(desc)' if self.sort_reverse else '(asc)'}"
        )

    def get_selected_session(self) -> SessionData | None:
        """Get the currently selected session."""
        table = self.query_one("#sessions-table", DataTable)
        if table.cursor_row is not None and table.cursor_row < len(self.session_list):
            row_key = table.get_row_at(table.cursor_row)
            if row_key:
                # Find session by matching the truncated ID
                for session in self.session_list:
                    if session.session_id[:12] + "..." == row_key[0]:
                        return session
        return None

    def action_view_details(self) -> None:
        """View details for selected session."""
        session = self.get_selected_session()
        if session:
            self.push_screen(SessionDetailScreen(session), self.handle_detail_result)

    def handle_detail_result(self, result) -> None:
        """Handle result from detail screen."""
        if result and result[0] == "resume":
            self.resume_session(result[1])

    def action_resume_selected(self) -> None:
        """Resume the selected session."""
        session = self.get_selected_session()
        if session:
            self.resume_session(session)

    def resume_session(self, session: SessionData) -> None:
        """Resume a Claude session."""
        self.exit(result=("resume", session))

    def action_sort_date(self) -> None:
        """Sort by date."""
        if self.sort_key == "date":
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_key = "date"
            self.sort_reverse = True
        self.sort_sessions()
        self.refresh_table()
        self.update_stats()

    def action_sort_project(self) -> None:
        """Sort by project."""
        if self.sort_key == "project":
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_key = "project"
            self.sort_reverse = False
        self.sort_sessions()
        self.refresh_table()
        self.update_stats()

    def action_sort_messages(self) -> None:
        """Sort by message count."""
        if self.sort_key == "messages":
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_key = "messages"
            self.sort_reverse = True
        self.sort_sessions()
        self.refresh_table()
        self.update_stats()

    def action_show_help(self) -> None:
        """Show help."""
        self.notify(
            "Keys: Enter/d=Details, r=Resume, s/p/m=Sort, q=Quit",
            title="Help",
            timeout=5,
        )

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Handle row double-click."""
        self.action_view_details()


def main():
    """Entry point for the CLI."""
    app = ClaudeSessionsTUI()
    result = app.run()

    if result and result[0] == "resume":
        session = result[1]
        print(f"\nResuming session: {session.session_id}")
        print(f"Project: {session.project}")
        print(f"Started: {session.formatted_start_time}")
        print()

        # Change to project directory and run claude --resume
        project_dir = session.project or os.getcwd()
        session_id = session.session_id

        # Execute claude with resume flag
        os.chdir(project_dir)
        os.execvp("claude", ["claude", "--resume", session_id])


if __name__ == "__main__":
    main()
