# Claude Session Manager

A TUI (Text User Interface) for viewing and resuming all your Claude Code sessions.

![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Features

- View all Claude Code sessions across your computer
- See project directories (roots) for each session
- Display session start/end times, duration, and message counts
- View message history for any session
- Resume any session directly from the TUI
- Sort sessions by date, project, or message count

## Installation

### From PyPI

```bash
pip install claude-session-manager
```

### From source

```bash
git clone https://github.com/Maxteabag/ClaudeSessionManager.git
cd ClaudeSessionManager
pip install -e .
```

## Usage

Simply run:

```bash
csm
```

Or use the full command:

```bash
claude-session-manager
```

## Key Bindings

| Key | Action |
|-----|--------|
| `Enter` / `d` | View session details |
| `r` | Resume selected session |
| `s` | Sort by date |
| `p` | Sort by project |
| `m` | Sort by message count |
| `?` | Show help |
| `q` / `Esc` | Quit |

## How It Works

Claude Session Manager reads the session history from `~/.claude/history.jsonl` and presents it in an interactive TUI built with [Textual](https://github.com/Textualize/textual).

When you resume a session, it:
1. Changes to the project directory
2. Runs `claude --resume <session-id>`

## Requirements

- Python 3.10+
- Claude Code CLI installed
- Textual library (installed automatically)

## License

MIT License - see [LICENSE](LICENSE) for details.
