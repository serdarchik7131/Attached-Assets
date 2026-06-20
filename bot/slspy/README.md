# slspy — Bot runner

Quick steps to prepare and run the bot locally:

1. Create a virtual environment and activate it.

   - Windows (PowerShell):
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```

   - Linux / macOS:
     ```bash
     python -m venv .venv
     source .venv/bin/activate
     ```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and set `BOT_TOKEN` (and `DB_URL`, `ADMIN_IDS`, `MIN_ORDER_TOTAL`).

4. Run the bot:

- Windows: run `run.bat`
- Linux/macOS: run `./run.sh`

Notes:
- This project imports a package named `erp_bot` which must be available on `PYTHONPATH` or installed as a dependency. If you have a local copy, place it alongside this project or install it into your environment.
- If your database uses PostgreSQL, install `asyncpg` and adjust `DB_URL` accordingly.
