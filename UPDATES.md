# Updates

## Recent Changes

* **2026-05-08: Backend Refactor**: Refactored bot to use JSON configuration for buttons and switched to `ReplyKeyboardMarkup`. Removed SQLite dependency and `db.py`.
* **WebSocket Connection Update**: Updated `background.js` WebSocket connection to connect directly to the server IP (`ws://85.192.38.197:8000/ws`).
* **Deployment Paths Updated**: Updated deployment paths in `README.md` since bot files (`main.py`, `db.py`) were moved from the `backend/` directory to the project root.
* **Button Configuration**: Added instructions in `README.md` for populating `buttons.db` via the `/add_btn` command, as the database is empty by default.
