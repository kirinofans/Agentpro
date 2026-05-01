#!/usr/bin/env python3
"""
AutoCodeReview-MultiAgent
========================
基于 KiloCode 与 OpenCode 框架的自动化代码审查与重构 Agent 系统

使用示例：
    python main.py path/to/your/code.py
    python main.py path/to/project -g "优化代码结构"
    python main.py path/to/project --max-iterations 10
"""
import asyncio
import sys
from pathlib import Path
from workflow import MultiAgentWorkflow, WorkflowConfig


async def main():
    """主入口函数"""
    # 示例：分析当前目录下的 Python 文件
    project_path = Path(__file__).parent

    # 查找 Python 文件（排除自身）
    files = [
        str(f.absolute()) for f in project_path.rglob("*.py")
        if not f.name.startswith("__pycache__")
        and ".venv" not in str(f)
        and "node_modules" not in str(f)
    ]

    if not files:
        print("未找到 Python 文件")
        return

    print(f"准备分析 {len(files)} 个 Python 文件...")

    # 配置工作流
    config = WorkflowConfig(
        max_iterations=20,
        auto_commit=True,
        verbose=True
    )

    # 创建并运行工作流
    workflow = MultiAgentWorkflow(config)
    result = await workflow.run(files, goal="优化代码结构与可维护性")

    # 输出结果
    print("\n" + "=" * 60)
    print("执行结果")
    print("=" * 60)
    print(f"状态: {'成功 ✓' if result.success else '部分成功 ⚠'}")
    print(f"总迭代轮次: {result.total_iterations}")
    print(f"反馈轮次: {result.feedback_rounds}")
    print(f"任务完成: {result.tasks_completed}")
    print(f"任务失败: {result.tasks_failed}")
    print(f"最终评分: {result.review_score:.1f}/10")
    print(f"执行时间: {result.execution_time:.2f} 秒")
    print("=" * 60)
    print(result.summary)


if __name__ == "__main__":
    asyncio.run(main())
