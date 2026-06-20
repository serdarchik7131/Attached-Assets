@echo off
REM Run the bot on Windows
if not exist .env (
  echo Please copy .env.example to .env and fill in BOT_TOKEN and other settings.
  pause
  exit /b 1
)
python -m pip install -r requirements.txt
python main.py
