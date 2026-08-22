import { Router } from 'express';
import {
  postSession,
  getSessionDetail,
  streamSessionEvents,
  postDecision,
} from '../controllers/sessionsController.js';

const router = Router();

router.post('/', postSession);
router.get('/:sessionId', getSessionDetail);
router.get('/:sessionId/events', streamSessionEvents);
router.post('/:sessionId/decisions', postDecision);

export default router;
