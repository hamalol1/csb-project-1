## Installation and Running (Windows, Linux, macOS)

This project uses [uv](https://docs.astral.sh/uv/) for Python and dependency management.

### 1. Install `uv`

**Windows (PowerShell):**
```powershell
powershell -ExecutionPolicy ByPass -c "irm [https://astral.sh/uv/install.ps1](https://astral.sh/uv/install.ps1) | iex"
```

**Linux / macOS:**
```bash
curl -LsSf [https://astral.sh/uv/install.sh](https://astral.sh/uv/install.sh) | sh
```

*(Restart your terminal after installing `uv` if the command is not recognized immediately.)*

### 2. Clone the repository and install dependencies
```bash
git clone [https://github.com/hamalol1/csb-project-1.git](https://github.com/hamalol1/csb-project-1.git)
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

Open `http://127.0.0.1:5000` in your browser.

---

## Using the Application

### Creating an Account and Logging In
1. Opening `http://127.0.0.1:5000` redirects unauthenticated visitors to the `/login` page.
2. Go to `/register` (via the registration link) to create a new account:
   * **Username:** 1–16 characters, no spaces.
   * **Password:** 4–20 characters, no spaces (enter twice to confirm).
3. Log in at `/login` with your new credentials. *(If you ran `seed.py`, you can also log in with `user_1` through `user_1000` using the password `testi123`.)*

### What You Can Do
* **Browse tennis sessions:** View all open tennis session postings on the front page (`/`).
* **Create, edit, and delete sessions:** Post a new session (`/new_thread`) specifying the court location (*Kimpinen outdoor tennis courts* or *Huhtiniemi indoor tennis hall*), skill level (*Beginner*, *Intermediate*, or *Advanced*), future date and time on the hour, duration (1–10 hours), number of players needed (1–4), and additional details. You can edit or delete your own postings later.
* **Join, leave, and comment:** Open any session to sign up for a spot, cancel your sign-up, or post and edit messages in the thread.
* **Search sessions:** Filter postings on `/search` by time, location, and required player count.
* **Manage your profile:** View your post count and own session postings on `/user/<id>`, and upload a `.jpg` profile picture (max 100 KB) via `/add_image`.
