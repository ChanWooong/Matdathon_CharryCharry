import { Router } from 'express';
import healthRoutes from './healthRoutes.js';
import sessionRoutes from './sessionRoutes.js';

const router = Router();

router.use('/health', healthRoutes);
router.use('/sessions', sessionRoutes);

export default router;
