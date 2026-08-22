import asyncio
import os
import unittest
from unittest.mock import patch

os.environ['AGENT_MODE'] = 'rules'

from app.agents.orchestrator import apply_decision, run_pipeline, to_card
from app.agents.planner_agent import run_planner
from app.agents.validation_workflow import run_validation_workflow
from app.routers.sessions import _ensure_pipeline, _pipeline_tasks
from app.services import carryover_store, session_store


class PipelineTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        session_store._sessions.clear()
        carryover_store.clear()

    async def test_pipeline_generates_verified_rule_fallback_card(self):
        session = session_store.create_session('보고서 쓰기\n메일 답장', 'sprint')
        emitted = []

        await run_pipeline(session, emitted.append)

        card = to_card(session)
        self.assertEqual(session['status'], 'ready')
        self.assertEqual(session['generationSource'], 'rules')
        self.assertIsNotNone(card)
        self.assertEqual(card['source'], 'rules')
        self.assertTrue(any(event['type'] == 'card' for event in emitted))
        self.assertTrue(all(action['minutes'] <= 15 for action in session['actions']))

    async def test_done_later_and_skip_decisions_update_session(self):
        session = session_store.create_session('보고서 쓰기\n메일 답장', 'sprint')
        await run_pipeline(session, lambda _event: None)

        first_action_id = session['currentActionId']
        await apply_decision(session, 'done')
        first_action = next(action for action in session['actions'] if action['id'] == first_action_id)
        self.assertEqual(first_action['status'], 'done')

        deferred_title = to_card(session)['taskTitle']
        await apply_decision(session, 'later')
        self.assertIn(deferred_title, [item['title'] for item in carryover_store.list_carryover()])

        if session['currentActionId'] is not None:
            result = await apply_decision(session, 'skip')
            self.assertTrue(result['giveUp'] or result['card']['demotedFrom'])

    async def test_three_consecutive_skips_offer_to_stop(self):
        session = session_store.create_session('운동', 'sprint')
        await run_pipeline(session, lambda _event: None)

        result = None
        for _ in range(3):
            result = await apply_decision(session, 'skip')

        self.assertIsNotNone(result)
        self.assertTrue(result['giveUp'])
        self.assertTrue(session['giveUpSuggested'])

    async def test_pipeline_finishes_without_an_sse_consumer(self):
        session = session_store.create_session('방 청소', 'minimal')

        _ensure_pipeline(session)
        task = _pipeline_tasks[session['id']]
        await task

        self.assertEqual(session['status'], 'ready')
        self.assertIsNotNone(to_card(session))

    async def test_planner_agents_fan_out_and_fan_in_in_task_order(self):
        tasks = [
            {'id': f'task_{index}', 'title': title}
            for index, title in enumerate(['보고서 쓰기', '메일 답장', '장보기'])
        ]
        active = 0
        max_active = 0

        async def fake_copilot(**kwargs):
            nonlocal active, max_active
            active += 1
            max_active = max(max_active, active)
            await asyncio.sleep(0.02)
            title = next(task['title'] for task in tasks if task['title'] in kwargs['prompt'])
            active -= 1
            return [{'task': title, 'actions': [{'title': f'{title} 첫 행동', 'reason': '지금 시작'}]}]

        with patch('app.agents.planner_agent.ask_copilot_json', side_effect=fake_copilot):
            result = await run_planner(tasks)

        self.assertEqual(max_active, 3)
        self.assertEqual(result['source'], 'Copilot')
        self.assertEqual([action['taskId'] for action in result['actions']], [task['id'] for task in tasks])

    async def test_agent_framework_validation_workflow_enforces_contract(self):
        actions = [
            {
                'id': 'action_1',
                'taskId': 'task_1',
                'taskTitle': '보고서',
                'title': '제목과 개요 3줄 적기',
                'order': 0,
                'status': 'pending',
            }
        ]

        result = await run_validation_workflow(actions)

        self.assertTrue(result['critic']['approved'])
        self.assertLessEqual(result['estimate']['estimates'][0]['minutes'], 15)


if __name__ == '__main__':
    unittest.main()
