import { Router, type IRouter } from "express";
import path from "path";
import fs from "fs";
import http from "http";

const router: IRouter = Router();

router.get("/bot-download", (req, res) => {
  const zipPath = path.resolve(process.cwd(), "../../bot/slspy_bot.zip");
  if (!fs.existsSync(zipPath)) {
    res.status(404).json({ error: "ZIP fayl topilmadi" });
    return;
  }
  res.setHeader("Content-Disposition", "attachment; filename=slspy_bot.zip");
  res.setHeader("Content-Type", "application/zip");
  res.sendFile(zipPath);
});

router.get("/bot-setup", (req, res) => {
  const token = process.env.TELEGRAM_BOT_TOKEN || "TOKEN_TOPILMADI";
  const zipUrl = `${req.protocol}://${req.get("host")}/api/bot-download`;

  const cmd1 = `wget -O ~/slspy_bot.zip "${zipUrl}" && mkdir -p ~/bot && cd ~/bot && python3 -m zipfile -e ~/slspy_bot.zip .`;
  const cmd2 = `pip3 install --user -q aiogram aiohttp flask pandas openpyxl sqlalchemy python-dotenv aiosqlite`;
  const cmd3 = `cd ~/bot/slspy && python3 autoinstall.py ${token}`;

  res.setHeader("Content-Type", "text/html; charset=utf-8");
  res.send(`<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>PythonAnywhere Setup</title>
  <style>
    body { font-family: monospace; max-width: 900px; margin: 40px auto; padding: 20px; background: #1e1e1e; color: #d4d4d4; }
    h2 { color: #4ec9b0; }
    .step { background: #2d2d2d; border-left: 4px solid #4ec9b0; padding: 16px; margin: 16px 0; border-radius: 4px; }
    .step h3 { color: #9cdcfe; margin: 0 0 10px 0; }
    pre { background: #111; padding: 12px; border-radius: 4px; overflow-x: auto; color: #ce9178; white-space: pre-wrap; word-break: break-all; }
    button { background: #4ec9b0; color: #000; border: none; padding: 6px 14px; border-radius: 4px; cursor: pointer; margin-top: 8px; font-size: 13px; }
    button:active { background: #3aa892; }
    .note { color: #608b4e; font-size: 13px; margin-top: 8px; }
  </style>
</head>
<body>
  <h2>🤖 PythonAnywhere — Bot Setup</h2>
  <p>Quyidagi 3 buyruqni PythonAnywhere <strong>Bash Console</strong>ga ketma-ket kiriting:</p>

  <div class="step">
    <h3>1-qadam — ZIP yuklab olish va ochish</h3>
    <pre id="cmd1">${cmd1}</pre>
    <button onclick="copy('cmd1')">📋 Nusxalash</button>
  </div>

  <div class="step">
    <h3>2-qadam — Paketlar o'rnatish</h3>
    <pre id="cmd2">${cmd2}</pre>
    <button onclick="copy('cmd2')">📋 Nusxalash</button>
  </div>

  <div class="step">
    <h3>3-qadam — Avtomatik sozlash (webhook, .env, WSGI)</h3>
    <pre id="cmd3">${cmd3}</pre>
    <button onclick="copy('cmd3')">📋 Nusxalash</button>
  </div>

  <div class="step">
    <h3>4-qadam — Web app (qo'lda, 1 daqiqa)</h3>
    <p class="note">
      Web → Add new web app → Manual configuration → Python 3.10<br>
      WSGI faylini oching, ichini o'chirib quyidagini yozing:<br>
    </p>
    <pre>import sys, os
sys.path.insert(0, '/home/USERNAME/bot/slspy')
os.environ['TELEGRAM_BOT_TOKEN'] = '${token}'
from pythonanywhere_wsgi import application</pre>
    <p class="note">USERNAME o'rniga PythonAnywhere username ingizni yozing, keyin <strong>Reload</strong> bosing.</p>
  </div>

  <script>
    function copy(id) {
      const text = document.getElementById(id).innerText;
      navigator.clipboard.writeText(text).then(() => alert('Nusxalandi!'));
    }
  </script>
</body>
</html>`);
});

// Telegram → API server → Python bot (port 7860) proxy
router.post("/webhook", (req, res) => {
  const body = JSON.stringify(req.body);
  const options: http.RequestOptions = {
    hostname: "localhost",
    port: 7860,
    path: "/webhook",
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Content-Length": Buffer.byteLength(body),
    },
  };
  const proxyReq = http.request(options, (proxyRes) => {
    res.status(proxyRes.statusCode ?? 200).end();
  });
  proxyReq.on("error", () => res.status(200).end());
  proxyReq.write(body);
  proxyReq.end();
});

export default router;
