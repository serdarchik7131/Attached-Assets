---
title: Osiyo Supermarket Bot
emoji: 🛍️
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---

# OSIYO SUPERMARKET GO — Telegram Bot

Telegram bot for product management and ordering.

## Environment Variables

Set these in the Space's Settings → Variables and secrets:

| Variable | Description |
|----------|-------------|
| `TELEGRAM_BOT_TOKEN` | Your bot token from @BotFather |
| `ADMIN_IDS` | Comma-separated admin Telegram IDs |
| `WEBHOOK_URL` | Your Space URL, e.g. `https://username-osiyo-supermarket-bot.hf.space` |
| `MIN_ORDER_TOTAL` | Minimum order total (0 = no minimum) |
