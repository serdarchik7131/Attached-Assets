"""
PythonAnywhere Bash konsolida ishga tushiring:
  python3 autoinstall.py YOUR_BOT_TOKEN

Masalan:
  python3 autoinstall.py 7985764993:AAGijrF3pMHXlLrPAR6wJNiHDWkx0QqC30I
"""

import sys
import os
import subprocess
import urllib.request
import zipfile
import socket

def run(cmd, check=True):
    print(f"  $ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout.strip():
        print("   ", r.stdout.strip())
    if r.returncode != 0 and check:
        print("  ⚠️", r.stderr.strip())
    return r

def main():
    if len(sys.argv) < 2:
        print("Ishlatish: python3 autoinstall.py BOT_TOKEN")
        sys.exit(1)

    bot_token = sys.argv[1]
    username = os.environ.get("USER", socket.gethostname().split(".")[0])
    webhook_url = f"https://{username}.pythonanywhere.com"
    home = os.path.expanduser("~")
    bot_dir = os.path.join(home, "bot", "slspy")

    print(f"\n{'='*50}")
    print(f"  OSIYO SUPERMARKET BOT — Auto Setup")
    print(f"  Username : {username}")
    print(f"  Webhook  : {webhook_url}")
    print(f"{'='*50}\n")

    # 1. Paketlar
    print("[1/5] Paketlar o'rnatilmoqda...")
    run("pip3 install --user -q aiogram aiohttp flask pandas openpyxl sqlalchemy python-dotenv aiosqlite")
    print("✅ Paketlar tayyor\n")

    # 2. Bot papkasi
    print("[2/5] Bot fayllari tekshirilmoqda...")
    if not os.path.isdir(bot_dir):
        print(f"  ⚠️  {bot_dir} papkasi topilmadi!")
        print("  Avval ZIP faylni yuklab, ochib qo'ying:")
        print(f"    mkdir -p {bot_dir}")
        print(f"    cd ~/bot && python3 -m zipfile -e ~/slspy_bot.zip .")
        sys.exit(1)
    print(f"✅ Bot papkasi mavjud: {bot_dir}\n")

    # 3. .env fayl
    print("[3/5] .env fayl yaratilmoqda...")
    env_path = os.path.join(bot_dir, ".env")
    with open(env_path, "w") as f:
        f.write(f"TELEGRAM_BOT_TOKEN={bot_token}\n")
        f.write(f"ADMIN_IDS=8314487258\n")
        f.write(f"MIN_ORDER_TOTAL=0\n")
        f.write(f"WEBHOOK_URL={webhook_url}\n")
    print(f"✅ .env fayl yaratildi\n")

    # 4. Webhook o'rnatish
    print("[4/5] Webhook o'rnatilmoqda...")
    env = os.environ.copy()
    env["TELEGRAM_BOT_TOKEN"] = bot_token
    env["WEBHOOK_URL"] = webhook_url
    r = subprocess.run(
        [sys.executable, "set_webhook.py"],
        cwd=bot_dir, env=env, capture_output=True, text=True
    )
    if r.returncode == 0:
        print("✅", r.stdout.strip(), "\n")
    else:
        print("⚠️ Webhook xatosi:", r.stderr.strip(), "\n")

    # 5. WSGI fayl
    print("[5/5] Web app WSGI fayli tayyorlanmoqda...")
    wsgi_content = f"""import sys, os
sys.path.insert(0, '{bot_dir}')
os.environ['TELEGRAM_BOT_TOKEN'] = '{bot_token}'
os.environ['ADMIN_IDS'] = '8314487258'
os.environ['MIN_ORDER_TOTAL'] = '0'
from pythonanywhere_wsgi import application
"""
    wsgi_path = os.path.join(home, "mysite_wsgi.py")
    with open(wsgi_path, "w") as f:
        f.write(wsgi_content)
    print(f"✅ WSGI fayl yaratildi: {wsgi_path}\n")

    print("="*50)
    print("✅ SETUP TUGADI!")
    print()
    print("Oxirgi qadam (qo'lda):")
    print("  1. pythonanywhere.com → Web → Add new web app")
    print("     → Manual configuration → Python 3.10")
    print(f"  2. WSGI fayl yo'li: {wsgi_path}")
    print("  3. 'Reload' tugmasini bosing")
    print()
    print(f"  Bot manzili: {webhook_url}")
    print("="*50)

if __name__ == "__main__":
    main()
