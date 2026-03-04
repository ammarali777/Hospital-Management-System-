# Hospital Management (Web UI)

This repository contains a small hospital management UI using Streamlit with an SQLite database (`hospital.db`).

## Requirements
- Python 3.8+
- streamlit (install with `pip install streamlit`)

## Run locally
1. Open a terminal in the project folder (e.g. `c:\Users\itzam\Desktop\new\HMS-SQL`).
2. Install Streamlit if needed:
   ```bash
   pip install streamlit
   ```
3. Run the app:
   ```bash
   streamlit run app.py
   ```
4. Open your browser at `http://localhost:8501` (Streamlit will print the exact URL).
Initialization & login:
- To initialize the DB (create schema + default admin user), either click **Initialize DB** in the app sidebar or run:
  ```bash
  python create_db.py
  ```
- Default admin credentials: **username:** `admin` **password:** `admin`
Notes:
- The app uses `hospital.db` in the current folder; existing data (if any) will be reused.
- The original `hosptal.py` is a Tkinter desktop UI — this `app.py` provides a browser-based UI.

If you want, I can: convert the current Streamlit UI to Flask (server + templates), add edit/delete functionality, or polish the UI layout.