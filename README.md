# To-Do API

A small but complete to-do application: a **REST API** built with **FastAPI**, data stored in **SQLite** using hand-written SQL, and a lightweight **web interface** written in plain HTML, CSS and JavaScript.

This is a learning project. It was built step by step, with tests written before the code (test-driven development), to understand how REST APIs, HTTP methods, input validation and database connections work from the ground up. No ORM and no frontend framework are used, so every layer stays visible.

## Features

- **Full CRUD** over HTTP: create, list, read, update (`PUT` and `PATCH`) and delete tasks
- **Persistent storage** in a single SQLite file, with raw SQL and parameterized queries
- **Input validation** with Pydantic: titles are trimmed, must be 1–200 characters, and unknown fields are rejected
- **Meaningful status codes**: `201 Created`, `204 No Content`, `404 Not Found`, `422 Unprocessable Content`
- **Web interface** served by the same app: add, complete and delete tasks, with friendly error messages and a dark theme
- **Interactive API docs** generated automatically at `/docs`
- **Automated tests** with pytest, covering every line and branch of the application code

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python 3.13 |
| Web framework | FastAPI 0.165 |
| Server | Uvicorn 0.55 |
| Validation | Pydantic (bundled with FastAPI) |
| Database | SQLite via Python's built-in `sqlite3` module |
| Frontend | HTML, CSS, vanilla JavaScript (`fetch`) |
| Testing | pytest 9.2, pytest-cov 7.1, FastAPI `TestClient` (httpx2) |

## Project structure

```
To-Do-API/
├── main.py           # FastAPI app: routes, status codes, serving the interface
├── database.py       # SQLite connection, table creation, per-request connection dependency
├── models.py         # Pydantic models: the shape and rules of accepted request bodies
├── tests/
│   ├── conftest.py         # shared fixtures: temporary database, test client
│   ├── test_crud.py        # create, read, update (PUT/PATCH), delete
│   ├── test_veritabani.py  # persistence, startup, ID reuse
│   ├── test_dogrulama.py   # validation rules (422)
│   └── test_arayuz.py      # serving the web interface
├── static/
│   ├── index.html    # page structure
│   ├── style.css     # styling (light and dark theme)
│   └── app.js        # behavior: talks to the API with fetch
├── docs/             # personal learning notes (Turkish)
├── pytest.ini        # test discovery settings
└── requirements.txt  # pinned dependencies
```

Test file names are in Turkish: *veritabanı* = database, *doğrulama* = validation, *arayüz* = interface.

## Getting started

**Requirements:** Python 3.13 (the version the project was developed and tested with).

```bash
git clone https://github.com/tolgadydev/To-Do-API.git
cd To-Do-API

# Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows (PowerShell)
# source .venv/bin/activate         # macOS / Linux

# Install dependencies
pip install -r requirements.txt

# Start the development server
uvicorn main:app --reload
```

Then open:

- **http://127.0.0.1:8000/** for the web interface
- **http://127.0.0.1:8000/docs** for the interactive API documentation

The database file `todos.db` is created automatically next to `main.py` on first start.

## Running the tests

```bash
python -m pytest -q
```

Each test runs against its own temporary database, so your real `todos.db` is never touched.

To see which lines the tests exercise:

```bash
python -m pytest -q --cov=main --cov=database --cov=models --cov-branch --cov-report=term-missing
```

## API reference

| Method | Path | Body | Success | Errors |
|---|---|---|---|---|
| `GET` | `/todos` | | `200` list of tasks | |
| `POST` | `/todos` | `{"title": "Buy milk"}` | `201` created task | `422` |
| `GET` | `/todos/{id}` | | `200` task | `404`, `422` |
| `PUT` | `/todos/{id}` | `{"title": "Buy milk", "completed": true}` | `200` updated task | `404`, `422` |
| `PATCH` | `/todos/{id}` | `{"completed": true}` | `200` updated task | `404`, `422` |
| `DELETE` | `/todos/{id}` | | `204` no body | `404`, `422` |

A task looks like this:

```json
{"id": 1, "title": "Buy milk", "completed": false}
```

### Validation rules

| Rule | Example of rejected input |
|---|---|
| Title is trimmed, then must not be empty | `""`, `"   "` |
| Title is at most 200 characters | `"a" * 201` |
| Unknown fields are not allowed | `{"title": "x", "priority": 1}` |
| `id` must be between 1 and 2⁶³−1 (SQLite's integer range) | `/todos/0`, `/todos/-5` |

An `id` in that range that doesn't exist returns `404`. An `id` outside it returns `422`, because it can never exist.

### Error format

Validation errors use FastAPI's standard format. `loc` says where the problem is and `type` is a stable code that clients can rely on:

```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": ["body", "title"],
      "msg": "String should have at least 1 character",
      "input": "   ",
      "ctx": {"min_length": 1}
    }
  ]
}
```

## Design decisions

- **Raw SQL instead of an ORM.** Every query is written by hand with `?` placeholders, which makes the SQL visible and prevents SQL injection.
- **IDs are never reused.** The table uses `INTEGER PRIMARY KEY AUTOINCREMENT`. Without it, SQLite would hand out the ID of a just-deleted last row again, and an old link could point to a different task.
- **One statement per change.** `PUT`, `PATCH` and `DELETE` run a single SQL statement and check `rowcount` (or `RETURNING`) to decide between success and `404`, instead of "find, then modify" in two steps.
- **`PATCH` for toggling.** The interface marks tasks as done with `PATCH`, sending only `completed`. With `PUT` it would also resend the title it had on screen, and silently overwrite a title changed elsewhere in the meantime (a *lost update*).
- **Validation lives on the server only.** The interface does not duplicate the rules. It sends the input, and turns the `422` response's `type` into a readable message.
- **The server is the source of truth.** After every change, the interface reloads the list from the API. If a request fails, the screen is rolled back (for example, a checkbox is unchecked again).
- **No XSS.** User text is always inserted with `textContent`, never `innerHTML`.
- **Absolute paths.** The database and static folder are located relative to the source files, so the app works no matter which directory it is started from.

## Known limitations

These are known and intentionally left out of scope:

- **No authentication.** Anyone who can reach the server can read and change every task.
- **No schema migrations.** If the table definition changes, the development `todos.db` has to be deleted.
- **Last write wins on titles.** Two clients editing the same title with `PUT` at the same time will overwrite each other (no versioning or ETags).
- **Lenient boolean parsing.** `completed` also accepts values like `"true"` or `1` (Pydantic's default lax mode).
- **Invisible characters.** Titles made only of zero-width characters are accepted, since only whitespace is trimmed.
- **The interface has no automated tests.** It is verified manually in the browser.

## How it was built

The project was developed in stages, each one test-driven (red → green → refactor) and closed with a code review:

1. Setup: virtual environment and a minimal FastAPI app
2. REST basics: CRUD over an in-memory list
3. Persistence: moving storage to SQLite
4. Validation and error handling
5. Testing: tests were written test-first throughout. This stage measured coverage, closed the last gap (the startup hook), and split the suite into topic files with shared fixtures
6. Web interface with HTML and `fetch`, plus the `PATCH` endpoint
