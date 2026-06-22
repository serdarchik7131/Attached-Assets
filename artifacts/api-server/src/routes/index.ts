import { Router, type IRouter } from "express";
import healthRouter from "./health";
import productsRouter from "./products";
import downloadRouter from "./download";

const router: IRouter = Router();

router.use(healthRouter);
router.use(productsRouter);
router.use(downloadRouter);

export default router;
