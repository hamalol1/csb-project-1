## Installation and Running (Windows, Linux, macOS)

This project uses [uv](https://docs.astral.sh/uv/) for Python and dependency management.

### 1. Install `uv`

**Windows (PowerShell):**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Linux / macOS:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

*(Restart your terminal after installing `uv` if the command is not recognized immediately.)*

### 2. Clone the repository and install dependencies
```bash
git clone https://github.com/hamalol1/csb-project-1.git
cd csb-project-1
uv sync
```

### 3. Initialize the SQLite database
```bash
uv run python -c "import sqlite3; con = sqlite3.connect('database.db'); con.executescript(open('schema.sql', encoding='utf-8').read()); con.close()"
```

*(Optional: to populate the database with sample users and threads, run `uv run python seed.py`. Otherwise, register new users directly through the web UI.)*

### 4. Run the application
```bash
uv run flask run
```

Open `[http://127.0.0.1:5000](http://127.0.0.1:5000)` in your browser.
