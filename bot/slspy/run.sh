#!/usr/bin/env bash
# Run the bot on Unix-like systems
if [ ! -f .env ]; then
  echo "Please copy .env.example to .env and fill in BOT_TOKEN and other settings."
  exit 1
fi
python -m pip install -r requirements.txt
python main.py
