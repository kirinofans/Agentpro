"""
AutoCodeReview-MultiAgent
========================
基于 KiloCode 与 OpenCode 框架的自动化代码审查与重构 Agent 系统

核心功能：
- Analyzer Agent: AST 解析与依赖图坏味道检测
- Planner Agent: 跨文件长链推理与重构路径规划
- Executor Agent: 代码改写与 Git 操作执行
- Reviewer Agent: 自反馈校验与迭代修正

架构：多 Agent 协同 + 长上下文推理 + 多轮自反馈闭环
"""

__version__ = "1.0.0"
