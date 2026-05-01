"""
Planner Agent
负责跨文件长链推理与重构路径规划
"""
import json
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from agents.base import BaseAgent, AgentConfig, AgentType, AgentStatus


@dataclass
class RefactorTask:
    task_id: str
    target_file: str
    target_symbol: str
    smell_type: str
    priority: int
    estimated_impact: str
    steps: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)


@dataclass
class RefactorPlan:
    plan_id: str
    overall_goal: str
    tasks: List[RefactorTask]
    execution_order: List[str]
    risk_assessment: str
    expected_benefits: List[str]
    rollback_plan: str


class PlannerAgent(BaseAgent):
    def __init__(self, config: AgentConfig = None):
        if config is None:
            config = AgentConfig(
                name="Planner",
                agent_type=AgentType.PLANNER,
                max_tokens=1000000,
                system_prompt="你是一个资深的重构规划专家，擅长分析代码依赖关系并制定安全高效的重构路径。"
            )
        super().__init__(config)
        self.refactor_tasks: List[RefactorTask] = []
        self.current_plan: Optional[RefactorPlan] = None

    async def process(self, input_data: Any) -> RefactorPlan:
        self.update_status(AgentStatus.RUNNING)
        analysis_result = input_data if isinstance(input_data, dict) else {"data": str(input_data)}
        smells = analysis_result.get("file_results", [])
        cross_deps = analysis_result.get("cross_file_dependencies", [])
        tasks = self._generate_refactor_tasks(smells, cross_deps)
        execution_order = self._topological_sort(tasks)
        plan = RefactorPlan(
            plan_id=f"plan_{hash(str(analysis_result)) % 100000}",
            overall_goal=self._generate_goal_statement(smells),
            tasks=tasks,
            execution_order=execution_order,
            risk_assessment=self._assess_risk(tasks),
            expected_benefits=self._generate_benefits(tasks),
            rollback_plan="每个重构任务执行前自动提交 Git 快照，如遇问题可通过 git revert 回滚。"
        )
        self.current_plan = plan
        self.update_status(AgentStatus.COMPLETED)
        return plan

    async def think(self, prompt: str) -> str:
        context = self.get_context()
        full_prompt = f"{context}\n\n【当前推理任务】\n{prompt}\n\n【长链推理指导】1.理解全局视图 2.识别关键依赖 3.评估可行性 4.制定回滚方案"
        return await self.call_llm(full_prompt)

    def _generate_refactor_tasks(self, smells: List[Dict], cross_deps: List[Dict]) -> List[RefactorTask]:
        tasks = []
        task_id = 1
        for file_result in smells:
            if "smells" in file_result:
                for smell in file_result["smells"]:
                    priority = {"high": 1, "medium": 3, "low": 5}.get(smell.get("severity", "medium"), 3)
                    tasks.append(RefactorTask(
                        task_id=f"task_{task_id:04d}",
                        target_file=file_result.get("file_path", "unknown"),
                        target_symbol=smell.get("description", "")[:50],
                        smell_type=smell.get("type", ""),
                        priority=priority,
                        estimated_impact=f"修复 {smell.get('type')} 问题",
                        steps=["分析问题", "制定修复方案", "执行修改", "验证结果"]
                    ))
                    task_id += 1
        return tasks

    def _topological_sort(self, tasks: List[RefactorTask]) -> List[str]:
        return [t.task_id for t in tasks]

    def _generate_goal_statement(self, smells: List[Dict]) -> str:
        return f"修复 {len(smells)} 个文件中的代码问题，提升代码可维护性"

    def _assess_risk(self, tasks: List[RefactorTask]) -> str:
        high_priority = sum(1 for t in tasks if t.priority <= 2)
        return "低风险" if high_priority <= len(tasks) * 0.3 else "中等风险，建议分批执行"

    def _generate_benefits(self, tasks: List[RefactorTask]) -> List[str]:
        return ["消除代码坏味道", "优化依赖关系", "提高代码可测试性", f"涉及 {len(tasks)} 个重构任务"]

    def get_current_plan(self) -> Optional[RefactorPlan]:
        return self.current_plan
