#!/bin/bash
# PythonAnywhere Bash konsolida ishga tushiring:
#   bash pa_setup.sh
# Bu skript hamma narsani avtomatik sozlaydi.

set -e

USERNAME=$(python3 -c "import json,urllib.request; r=urllib.request.Request('https://www.pythonanywhere.com/api/v0/user/$(whoami)/',headers={'Authorization':'Token $PA_TOKEN'}); print(json.loads(urllib.request.urlopen(r).read())['username'])" 2>/dev/null || echo "$(whoami)")
BOT_TOKEN="${TELEGRAM_BOT_TOKEN:-}"
ADMIN_IDS="${ADMIN_IDS:-8314487258}"
PA_DOMAIN="${USERNAME}.pythonanywhere.com"

echo "=== PythonAnywhere Bot Setup ==="
echo "Username: $USERNAME"
echo "Domain: https://$PA_DOMAIN"
echo ""

# 1. Paketlarni o'rnatish
echo "[1/4] Paketlar o'rnatilmoqda..."
pip3 install --user --quiet aiogram aiohttp flask pandas openpyxl sqlalchemy python-dotenv aiosqlite
echo "✅ Paketlar tayyor"

# 2. .env fayl yaratish
echo "[2/4] .env fayl yaratilmoqda..."
cat > ~/bot/slspy/.env << EOF
TELEGRAM_BOT_TOKEN=${BOT_TOKEN}
ADMIN_IDS=${ADMIN_IDS}
MIN_ORDER_TOTAL=0
WEBHOOK_URL=https://${PA_DOMAIN}
EOF
echo "✅ .env tayyor"

# 3. Webhook o'rnatish
echo "[3/4] Webhook o'rnatilmoqda..."
cd ~/bot/slspy
TELEGRAM_BOT_TOKEN="${BOT_TOKEN}" WEBHOOK_URL="https://${PA_DOMAIN}" python3 set_webhook.py
echo "✅ Webhook tayyor"

# 4. Web app WSGI yo'lini ko'rsatish
echo "[4/4] Qo'lda bajariladigan qadam:"
echo ""
echo "  Web dasturini sozlash:"
echo "  1. pythonanywhere.com → Web → Add new web app"
echo "  2. Manual configuration → Python 3.10"
echo "  3. WSGI fayl: /home/${USERNAME}/bot/slspy/pythonanywhere_wsgi.py"
echo "  4. Web → Reload tugmasini bosing"
echo ""
echo "=== SETUP TUGADI ==="
echo "Bot manzili: https://${PA_DOMAIN}"
