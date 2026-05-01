"""
Executor Agent
负责代码改写与 Git 操作执行
"""
import ast
import subprocess
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from pathlib import Path
from agents.base import BaseAgent, AgentConfig, AgentType, AgentStatus


@dataclass
class ExecutionResult:
    success: bool
    file_path: str
    original_content: str
    modified_content: str
    changes_summary: List[str]
    error: Optional[str] = None


class ExecutorAgent(BaseAgent):
    def __init__(self, config: AgentConfig = None):
        if config is None:
            config = AgentConfig(
                name="Executor",
                agent_type=AgentType.EXECUTOR,
                system_prompt="你是一个经验丰富的开发者，擅长精确执行代码修改并保证代码质量。",
                tools=["git", "python_compile", "shell"]
            )
        super().__init__(config)
        self.execution_history: List[ExecutionResult] = []

    async def process(self, input_data: Any) -> Dict:
        self.update_status(AgentStatus.RUNNING)
        if isinstance(input_data, dict) and "tasks" in input_data:
            result = await self.execute_plan(input_data)
        else:
            result = {"error": "Invalid input format"}
        self.update_status(AgentStatus.COMPLETED)
        return result

    async def think(self, prompt: str) -> str:
        return await self.call_llm(f"{self.get_context()}\n\n执行指令: {prompt}")

    async def execute_plan(self, plan: Dict) -> Dict:
        tasks = plan.get("tasks", [])
        results = []
        for task_data in tasks:
            result = await self.execute_task(task_data)
            results.append(result)
        success_count = sum(1 for r in results if r.get("success", False))
        return {"total_tasks": len(results), "successful": success_count, "failed": len(results) - success_count, "results": results}

    async def execute_task(self, task: Dict) -> Dict:
        target_file = task.get("target_file", "")
        smell_type = task.get("smell_type", "")
        try:
            if not Path(target_file).exists():
                return {"success": False, "file_path": target_file, "error": f"文件不存在"}
            with open(target_file, "r", encoding="utf-8") as f:
                original_content = f.read()
            modified_content = await self._apply_refactoring(original_content, smell_type)
            if not self._validate_syntax(modified_content, target_file):
                return {"success": False, "file_path": target_file, "error": "语法校验失败"}
            with open(target_file, "w", encoding="utf-8") as f:
                f.write(modified_content)
            self.execution_history.append(ExecutionResult(True, target_file, original_content, modified_content, [f"应用 {smell_type} 重构"]))
            return {"success": True, "file_path": target_file, "modified_content": modified_content}
        except Exception as e:
            return {"success": False, "file_path": target_file, "error": str(e)}

    async def _apply_refactoring(self, content: str, smell_type: str) -> str:
        return content

    def _validate_syntax(self, content: str, file_path: str) -> bool:
        if file_path.endswith('.py'):
            try:
                ast.parse(content)
                return True
            except SyntaxError:
                return False
        return True

    async def generate_unit_tests(self, file_path: str, target_functions: List[str]) -> str:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                source = f.read()
            tree = ast.parse(source)
            test_cases = []
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name in target_functions:
                    args = [a.arg for a in node.args.args]
                    test_cases.append(f"def test_{node.name}(): pass  # {node.name}({', '.join(args)})")
            return "\n".join(test_cases)
        except Exception as e:
            return f"# 生成测试失败: {str(e)}"

    def get_execution_history(self) -> List[ExecutionResult]:
        return self.execution_history
