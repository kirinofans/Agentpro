"""
Multi-Agent 工作流编排器
"""
import asyncio
from typing import Any, Dict, List
from dataclasses import dataclass, field
from datetime import datetime
from agents import AnalyzerAgent, PlannerAgent, ExecutorAgent, ReviewerAgent
from agents.base import AgentType


@dataclass
class WorkflowConfig:
    max_iterations: int = 20
    auto_commit: bool = True
    stop_on_failure: bool = True
    verbose: bool = True


@dataclass
class WorkflowResult:
    success: bool
    total_iterations: int
    files_processed: List[str]
    tasks_completed: int
    tasks_failed: int
    review_score: float
    execution_time: float
    feedback_rounds: int
    summary: str
    details: Dict[str, Any] = field(default_factory=dict)


class MultiAgentWorkflow:
    """
    多 Agent 协同工作流
    流程：Analyzer → Planner → Executor → Reviewer → 反馈循环
    """
    def __init__(self, config: WorkflowConfig = None):
        self.config = config or WorkflowConfig()
        self.analyzer = AnalyzerAgent()
        self.planner = PlannerAgent()
        self.executor = ExecutorAgent()
        self.reviewer = ReviewerAgent()
        self.is_running = False
        self.current_iteration = 0
        self.execution_log: List[Dict] = []

    async def run(self, file_paths: List[str], goal: str = None) -> WorkflowResult:
        self.is_running = True
        start_time = datetime.now()
        iteration = 0
        try:
            # 阶段 1: 分析
            if self.config.verbose:
                print(f"[Workflow] 阶段 1/4: Analyzer 分析代码...")
            analysis_result = await self.analyzer.analyze_project(file_paths)
            if self.config.verbose:
                print(f"[Workflow] 分析完成: {analysis_result.get('files_analyzed', 0)} 个文件, 发现 {analysis_result.get('total_smells', 0)} 个问题")

            # 阶段 2: 规划
            if self.config.verbose:
                print(f"[Workflow] 阶段 2/4: Planner 生成重构计划...")
            plan = await self.planner.process(analysis_result)
            if self.config.verbose:
                print(f"[Workflow] 规划完成: {len(plan.tasks)} 个重构任务")

            # 阶段 3: 执行 + 审查
            if self.config.verbose:
                print(f"[Workflow] 阶段 3/4: Executor 执行 + Reviewer 审查...")
            execution_results = []
            review_passed = False
            feedback_rounds = 0
            while iteration < self.config.max_iterations and not review_passed:
                iteration += 1
                self.current_iteration = iteration
                if self.config.verbose:
                    print(f"[Workflow] 迭代轮次 {iteration}/{self.config.max_iterations}")
                exec_result = await self.executor.execute_plan(self._plan_to_dict(plan))
                execution_results.append(exec_result)
                review_result = await self.reviewer.process(exec_result.get("results", [{}])[0] if exec_result.get("results") else {})
                if self.config.verbose:
                    print(f"[Workflow] 审查结果: score={review_result.score}, passed={review_result.passed}")
                if review_result.passed:
                    review_passed = True
                    if self.config.verbose:
                        print(f"[Workflow] 审查通过，流程收敛")
                    break
                feedback_rounds += 1
                if self.config.verbose:
                    print(f"[Workflow] 审查未通过，触发反馈修正...")
                if iteration >= self.config.max_iterations:
                    if self.config.verbose:
                        print(f"[Workflow] 达到最大迭代次数 {self.config.max_iterations}")
                    break

            # 阶段 4: 汇总
            success_count = sum(1 for r in execution_results for result in (r.get("results") or []) if result.get("success", False))
            failed_count = sum(1 for r in execution_results for result in (r.get("results") or []) if not result.get("success", True))
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            final_review = self.reviewer.get_review_history()
            avg_score = sum(r.score for r in final_review) / len(final_review) if final_review else 0

            return WorkflowResult(
                success=review_passed,
                total_iterations=iteration,
                files_processed=file_paths,
                tasks_completed=success_count,
                tasks_failed=failed_count,
                review_score=avg_score,
                execution_time=execution_time,
                feedback_rounds=feedback_rounds,
                summary=self._generate_summary(iteration, success_count, failed_count, avg_score),
                details={"analysis": analysis_result, "plan": self._plan_to_dict(plan)}
            )
        except Exception as e:
            return WorkflowResult(False, self.current_iteration, file_paths, 0, 0, 0, 0, 0, f"工作流执行失败: {str(e)}")

    def _plan_to_dict(self, plan) -> Dict:
        return {
            "plan_id": plan.plan_id,
            "overall_goal": plan.overall_goal,
            "tasks": [{"task_id": t.task_id, "target_file": t.target_file, "target_symbol": t.target_symbol, "smell_type": t.smell_type, "priority": t.priority, "steps": t.steps} for t in plan.tasks],
            "execution_order": plan.execution_order,
            "risk_assessment": plan.risk_assessment
        }

    def _generate_summary(self, iterations: int, success: int, failed: int, score: float) -> str:
        status = "成功" if failed == 0 else "部分成功"
        return f"工作流执行{status}：共 {iterations} 轮迭代，成功 {success} 个任务" + (f"，失败 {failed} 个" if failed > 0 else "") + f"，最终评分 {score:.1f}/10"

    def get_execution_log(self) -> List[Dict]:
        return self.execution_log

    def get_agents(self) -> Dict:
        return {"analyzer": self.analyzer, "planner": self.planner, "executor": self.executor, "reviewer": self.reviewer}
