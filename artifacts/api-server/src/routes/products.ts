import { Router } from "express";
import multer from "multer";
import ExcelJS from "exceljs";
import { db, productsTable } from "@workspace/db";
import { eq, ilike, or, sql } from "drizzle-orm";
import {
  ListProductsQueryParams,
  CreateProductBody,
  UpdateProductBody,
  UpdateProductParams,
  DeleteProductParams,
  GetProductParams,
  ConfirmImportBody,
} from "@workspace/api-zod";

const router = Router();
const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: 50 * 1024 * 1024 } });

// GET /api/products/stats
router.get("/products/stats", async (req, res) => {
  try {
    const [countRow] = await db
      .select({ count: sql<number>`count(*)::int`, totalValue: sql<number>`sum(price::numeric)` })
      .from(productsTable);

    const categories = await db
      .select({ name: productsTable.category, count: sql<number>`count(*)::int` })
      .from(productsTable)
      .groupBy(productsTable.category);

    const recentImports = await db
      .select({ count: sql<number>`count(*)::int` })
      .from(productsTable)
      .where(sql`created_at >= now() - interval '7 days'`);

    res.json({
      totalProducts: countRow?.count ?? 0,
      totalValue: Number(countRow?.totalValue ?? 0),
      categories: categories.map((c) => ({ name: c.name ?? "Boshqa", count: c.count })),
      recentImports: recentImports[0]?.count ?? 0,
    });
  } catch (err) {
    req.log.error({ err }, "Error getting product stats");
    res.status(500).json({ error: "Internal server error" });
  }
});

// POST /api/products/import
router.post("/products/import", upload.single("file"), async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ error: "No file uploaded" });
    }

    const workbook = new ExcelJS.Workbook();
    await workbook.xlsx.load(req.file.buffer);

    const worksheet = workbook.worksheets[0];
    if (!worksheet) {
      return res.status(400).json({ error: "Excel fayli bo'sh" });
    }

    // Build a map of row -> images (by finding embedded images)
    const rowImageMap = new Map<number, string>();

    // exceljs stores images in worksheet.getImages()
    const images = worksheet.getImages();
    for (const img of images) {
      const imageData = workbook.getImage(img.imageId);
      if (imageData?.buffer) {
        const ext = imageData.extension || "png";
        const mimeMap: Record<string, string> = {
          png: "image/png",
          jpg: "image/jpeg",
          jpeg: "image/jpeg",
          gif: "image/gif",
          bmp: "image/bmp",
          webp: "image/webp",
          svg: "image/svg+xml",
          tiff: "image/tiff",
          emf: "image/emf",
          wmf: "image/wmf",
        };
        const mime = mimeMap[ext.toLowerCase()] ?? `image/${ext.toLowerCase()}`;
        const base64 = Buffer.from(imageData.buffer as ArrayBuffer).toString("base64");
        const dataUrl = `data:${mime};base64,${base64}`;

        // Map to the row the image is anchored to
        const topRow = img.range?.tl?.row ?? img.range?.tl?.nativeRow;
        if (topRow !== undefined) {
          // exceljs rows are 0-indexed in image range, but worksheet rows are 1-indexed
          const rowNum = topRow + 1;
          rowImageMap.set(rowNum, dataUrl);
        }
      }
    }

    // Read header row (row 1) to detect column positions
    const headerRow = worksheet.getRow(1);
    const headers: Record<string, number> = {};
    headerRow.eachCell((cell, colNumber) => {
      const val = String(cell.value ?? "").toLowerCase().trim();
      headers[val] = colNumber;
    });

    // Detect column indices (flexible naming)
    const col = {
      name: headers["name"] ?? headers["nomi"] ?? headers["mahsulot"] ?? headers["tovar"] ?? 2,
      sku: headers["sku"] ?? headers["kod"] ?? headers["article"] ?? headers["artikul"] ?? 3,
      description: headers["description"] ?? headers["tavsif"] ?? headers["izoh"] ?? 4,
      price: headers["price"] ?? headers["narx"] ?? headers["cena"] ?? headers["qiymat"] ?? 5,
      quantity: headers["quantity"] ?? headers["qty"] ?? headers["miqdor"] ?? headers["soni"] ?? 6,
      category: headers["category"] ?? headers["kategoriya"] ?? headers["tur"] ?? 7,
    };

    const hasHeader = Object.keys(headers).length > 0;
    const startRow = hasHeader ? 2 : 1;

    const rows: {
      rowIndex: number;
      name: string;
      sku: string | null;
      description: string | null;
      price: number;
      quantity: number | null;
      category: string | null;
      imageDataUrl: string | null;
      imageFormat: string | null;
    }[] = [];
    const errors: string[] = [];

    worksheet.eachRow((row, rowNumber) => {
      if (rowNumber < startRow) return;

      const getCellText = (colIdx: number): string => {
        const cell = row.getCell(colIdx);
        const v = cell.value;
        if (v === null || v === undefined) return "";
        if (typeof v === "object" && "richText" in v) {
          return v.richText.map((rt: { text: string }) => rt.text).join("");
        }
        if (typeof v === "object" && "result" in v) {
          return String((v as { result: unknown }).result ?? "");
        }
        return String(v);
      };

      const name = getCellText(col.name).trim();
      if (!name) return;

      const priceStr = getCellText(col.price).replace(/[^\d.,]/g, "").replace(",", ".");
      const price = parseFloat(priceStr) || 0;

      if (price < 0) {
        errors.push(`Qator ${rowNumber}: Narx manfiy bo'lishi mumkin emas`);
        return;
      }

      const imageDataUrl = rowImageMap.get(rowNumber) ?? null;
      let imageFormat: string | null = null;
      if (imageDataUrl) {
        const match = imageDataUrl.match(/^data:image\/([^;]+);/);
        imageFormat = match ? match[1] : null;
      }

      rows.push({
        rowIndex: rowNumber,
        name,
        sku: getCellText(col.sku).trim() || null,
        description: getCellText(col.description).trim() || null,
        price,
        quantity: parseInt(getCellText(col.quantity)) || null,
        category: getCellText(col.category).trim() || null,
        imageDataUrl,
        imageFormat,
      });
    });

    res.json({
      rows,
      totalRows: rows.length,
      withImages: rows.filter((r) => r.imageDataUrl !== null).length,
      errors,
    });
  } catch (err) {
    req.log.error({ err }, "Error importing products from Excel");
    res.status(500).json({ error: "Excel faylni o'qishda xato yuz berdi" });
  }
});

// POST /api/products/import/confirm
router.post("/products/import/confirm", async (req, res) => {
  try {
    const parsed = ConfirmImportBody.safeParse(req.body);
    if (!parsed.success) {
      return res.status(400).json({ error: "Invalid data" });
    }
    const { rows } = parsed.data;
    let saved = 0;

    for (const row of rows) {
      if (!row.name) continue;
      await db.insert(productsTable).values({
        name: row.name,
        sku: row.sku ?? null,
        description: row.description ?? null,
        price: String(row.price),
        quantity: row.quantity ?? 0,
        category: row.category ?? null,
        imageDataUrl: row.imageDataUrl ?? null,
      });
      saved++;
    }

    res.json({ saved, total: rows.length });
  } catch (err) {
    req.log.error({ err }, "Error confirming import");
    res.status(500).json({ error: "Saqlashda xato yuz berdi" });
  }
});

// GET /api/products
router.get("/products", async (req, res) => {
  try {
    const parsed = ListProductsQueryParams.safeParse(req.query);
    const { category, search } = parsed.success ? parsed.data : { category: undefined, search: undefined };

    let query = db.select().from(productsTable);

    const conditions = [];
    if (category) conditions.push(eq(productsTable.category, category));
    if (search) {
      conditions.push(
        or(
          ilike(productsTable.name, `%${search}%`),
          ilike(productsTable.sku, `%${search}%`),
          ilike(productsTable.description, `%${search}%`)
        )!
      );
    }

    const rows = conditions.length
      ? await db.select().from(productsTable).where(conditions.length === 1 ? conditions[0] : sql`${conditions[0]} AND ${conditions[1]}`)
      : await query;

    res.json(
      rows.map((p) => ({
        ...p,
        price: Number(p.price),
        createdAt: p.createdAt.toISOString(),
      }))
    );
  } catch (err) {
    req.log.error({ err }, "Error listing products");
    res.status(500).json({ error: "Internal server error" });
  }
});

// GET /api/products/:id
router.get("/products/:id", async (req, res) => {
  try {
    const parsed = GetProductParams.safeParse({ id: Number(req.params.id) });
    if (!parsed.success) return res.status(400).json({ error: "Invalid id" });

    const [product] = await db.select().from(productsTable).where(eq(productsTable.id, parsed.data.id));
    if (!product) return res.status(404).json({ error: "Not found" });

    res.json({ ...product, price: Number(product.price), createdAt: product.createdAt.toISOString() });
  } catch (err) {
    req.log.error({ err }, "Error getting product");
    res.status(500).json({ error: "Internal server error" });
  }
});

// POST /api/products
router.post("/products", async (req, res) => {
  try {
    const parsed = CreateProductBody.safeParse(req.body);
    if (!parsed.success) return res.status(400).json({ error: "Invalid data" });

    const [product] = await db
      .insert(productsTable)
      .values({
        ...parsed.data,
        price: String(parsed.data.price ?? 0),
      })
      .returning();

    res.status(201).json({ ...product, price: Number(product!.price), createdAt: product!.createdAt.toISOString() });
  } catch (err) {
    req.log.error({ err }, "Error creating product");
    res.status(500).json({ error: "Internal server error" });
  }
});

// PATCH /api/products/:id
router.patch("/products/:id", async (req, res) => {
  try {
    const paramsP = UpdateProductParams.safeParse({ id: Number(req.params.id) });
    const bodyP = UpdateProductBody.safeParse(req.body);
    if (!paramsP.success || !bodyP.success) return res.status(400).json({ error: "Invalid data" });

    const updates: Record<string, unknown> = { ...bodyP.data };
    if (updates.price !== undefined) updates.price = String(updates.price);

    const [product] = await db
      .update(productsTable)
      .set(updates)
      .where(eq(productsTable.id, paramsP.data.id))
      .returning();

    if (!product) return res.status(404).json({ error: "Not found" });
    res.json({ ...product, price: Number(product.price), createdAt: product.createdAt.toISOString() });
  } catch (err) {
    req.log.error({ err }, "Error updating product");
    res.status(500).json({ error: "Internal server error" });
  }
});

// DELETE /api/products/:id
router.delete("/products/:id", async (req, res) => {
  try {
    const parsed = DeleteProductParams.safeParse({ id: Number(req.params.id) });
    if (!parsed.success) return res.status(400).json({ error: "Invalid id" });

    await db.delete(productsTable).where(eq(productsTable.id, parsed.data.id));
    res.status(204).send();
  } catch (err) {
    req.log.error({ err }, "Error deleting product");
    res.status(500).json({ error: "Internal server error" });
  }
});

export default router;
