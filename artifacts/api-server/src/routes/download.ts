import { Router, type IRouter } from "express";
import path from "path";
import fs from "fs";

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

export default router;
