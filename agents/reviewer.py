"""
Reviewer Agent
负责质量评估与自反馈校验
"""
import ast
from typing import Any, Dict, List
from dataclasses import dataclass
from agents.base import BaseAgent, AgentConfig, AgentType, AgentStatus


@dataclass
class ReviewResult:
    passed: bool
    score: float
    issues: List[str]
    suggestions: List[str]
    iteration: int


class ReviewerAgent(BaseAgent):
    def __init__(self, config: AgentConfig = None):
        if config is None:
            config = AgentConfig(
                name="Reviewer",
                agent_type=AgentType.REVIEWER,
                system_prompt="你是一个严格的代码质量评审专家，专注于发现问题和推动持续改进。",
                tools=["static_analyzer", "test_runner"]
            )
        super().__init__(config)
        self.review_history: List[ReviewResult] = []
        self.max_iterations = 20

    async def process(self, input_data: Any) -> ReviewResult:
        self.update_status(AgentStatus.RUNNING)
        execution_result = input_data if isinstance(input_data, dict) else {"content": str(input_data)}
        result = await self._review_execution(execution_result)
        self.review_history.append(result)
        self.update_status(AgentStatus.COMPLETED)
        return result

    async def think(self, prompt: str) -> str:
        return await self.call_llm(f"{self.get_context()}\n\n审查指令: {prompt}")

    async def _review_execution(self, execution_result: Dict) -> ReviewResult:
        issues = []
        score = 10.0
        if not execution_result.get("success", False):
            issues.append("执行失败")
            score -= 5
        if "modified_content" in execution_result:
            if not self._check_syntax(execution_result["modified_content"]):
                issues.append("语法错误")
                score -= 3
        passed = score >= 7.0 and len([i for i in issues if "失败" in i]) == 0
        return ReviewResult(passed, max(0, score), issues, [f"建议修正: {i}" for i in issues] if issues else ["审查通过"], len(self.review_history) + 1)

    def _check_syntax(self, content: str) -> bool:
        try:
            ast.parse(content)
            return True
        except SyntaxError:
            return False

    async def run_feedback_loop(self, execution_results: List[Dict], max_rounds: int = 20) -> List[ReviewResult]:
        feedback_results = []
        for iteration in range(max_rounds):
            review = await self._review_batch(execution_results)
            feedback_results.append(review)
            if review.passed:
                break
        return feedback_results

    async def _review_batch(self, results: List[Dict]) -> ReviewResult:
        all_issues = []
        scores = []
        for result in results:
            review = await self._review_execution(result)
            all_issues.extend(review.issues)
            scores.append(review.score)
        avg_score = sum(scores) / len(scores) if scores else 0
        return ReviewResult(avg_score >= 7.0, avg_score, all_issues, ["批量审查完成"] if all_issues else ["通过"], len(self.review_history))

    def get_review_history(self) -> List[ReviewResult]:
        return self.review_history
