"""Agent Framework fan-out/fan-in으로 행동 추정과 계약 검증을 수행한다."""

from typing import Any, Never

from agent_framework import Executor, WorkflowBuilder, WorkflowContext, handler

from .critic_agent import run_critic
from .estimator_agent import run_estimator


class ActionSource(Executor):
    @handler
    async def distribute(
        self, actions: list[dict[str, Any]], ctx: WorkflowContext[list[dict[str, Any]]]
    ) -> None:
        await ctx.send_message(actions)


class EstimateExecutor(Executor):
    @handler
    async def estimate(
        self, actions: list[dict[str, Any]], ctx: WorkflowContext[dict[str, Any]]
    ) -> None:
        await ctx.send_message({'kind': 'estimate', 'result': run_estimator(actions)})


class ContractExecutor(Executor):
    @handler
    async def validate(
        self, actions: list[dict[str, Any]], ctx: WorkflowContext[dict[str, Any]]
    ) -> None:
        violations = [
            action['id']
            for action in actions
            if not action.get('title') or len(action['title']) > 40
        ]
        await ctx.send_message(
            {'kind': 'contract', 'actions': actions, 'violations': violations}
        )


class ValidationFanIn(Executor):
    @handler
    async def aggregate(
        self, results: list[dict[str, Any]], ctx: WorkflowContext[Never, dict[str, Any]]
    ) -> None:
        estimate = next(item['result'] for item in results if item['kind'] == 'estimate')
        contract = next(item for item in results if item['kind'] == 'contract')
        critic = run_critic(contract['actions'], estimate['estimates'])

        if contract['violations']:
            invalid_ids = set(contract['violations'])
            invalid_actions = [
                action for action in contract['actions'] if action['id'] in invalid_ids
            ]
            critic['approved'] = False
            critic['rejections'].extend(
                {
                    'actionId': action['id'],
                    'taskId': action['taskId'],
                    'title': action.get('title') or '(빈 제목)',
                    'reason': '행동 제목 출력 계약을 지키지 않았습니다',
                }
                for action in invalid_actions
            )
            critic['rejectedTaskIds'] = list(
                dict.fromkeys(item['taskId'] for item in critic['rejections'])
            )
            critic['summary'] = f"{len(critic['rejections'])}개 행동 반려 → 재분해 요청"

        await ctx.yield_output({'estimate': estimate, 'critic': critic})


async def run_validation_workflow(actions: list[dict[str, Any]]) -> dict[str, Any]:
    source = ActionSource(id='action-source')
    estimator = EstimateExecutor(id='estimator')
    contract = ContractExecutor(id='contract-validator')
    fan_in = ValidationFanIn(id='validation-fan-in')

    workflow = (
        WorkflowBuilder(start_executor=source, name='action-validation')
        .add_fan_out_edges(source, [estimator, contract])
        .add_fan_in_edges([estimator, contract], fan_in)
        .build()
    )
    result = await workflow.run(actions)
    outputs = result.get_outputs()
    if len(outputs) != 1:
        raise RuntimeError('행동 검증 워크플로 출력 계약을 지키지 않았습니다.')
    return outputs[0]
