import { Router } from 'express';
import healthRoutes from './healthRoutes.js';

const router = Router();

router.use('/health', healthRoutes);

// TODO: 기능별 라우터를 여기에 추가합니다.
// 예) router.use('/restaurants', restaurantRoutes);

export default router;
