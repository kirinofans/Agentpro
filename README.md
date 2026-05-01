# AutoCodeReview-MultiAgent

基于 KiloCode 与 OpenCode 框架的「自动化代码审查与重构 Agent 系统」

## 核心解决痛点

1. **企业级遗留项目重构成本高** - 传统人工审查效率低，自动化程度不足
2. **跨模块依赖分析易错** - 循环依赖追踪困难，修改风险高
3. **代码审查效率低下** - 重复性检查占用大量人力

## 核心架构

### 多 Agent 协同架构

```
┌─────────────┐
│   Analyzer  │ AST 解析 + 依赖图 + 坏味道检测
└──────┬──────┘
       │ 分析结果
       ▼
┌─────────────┐
│   Planner   │ 长链推理 + 重构路径规划 (MiMo 100万上下文)
└──────┬──────┘
       │ 重构计划
       ▼
┌─────────────┐
│  Executor  │ 代码改写 + Git 操作 + 单测生成
└──────┬──────┘
       │ 执行结果
       ▼
┌─────────────┐
│  Reviewer   │ 质量评估 + 自反馈校验 + 多轮迭代
└─────────────┘
       │
       └──────────────────▶ 反馈循环 (最多20轮)
```

### Agent 职责

| Agent | 核心能力 | 关键输入 |
|-------|---------|---------|
| **Analyzer** | AST 解析、依赖图构建、坏味道检测 (过长函数、嵌套过深、大类、循环依赖) | 源代码文件 |
| **Planner** | 利用 MiMo **100万 Token 长上下文**进行跨文件长链推理，生成最优重构路径 | Analyzer 分析结果 |
| **Executor** | 执行代码改写、Git 提交、自动生成单元测试 | Planner 的重构计划 |
| **Reviewer** | 多维度质量评分、自反馈校验、支持 **20轮迭代修正** | Executor 执行结果 |

## 核心特性

- **长链路推理**: 基于 MiMo 100万 Token 上下文，单次推理可覆盖整个代码库的深度分析
- **多 Agent 协作**: 四类 Agent 各司其职，信息有序流转
- **多轮自反馈**: 支持最多 20 轮迭代修正，自动收敛判断
- **闭环流程**: 「分析→规划→执行→审查→反馈」的完整闭环
- **量化效果**: 明确的评分体系与执行指标

## 技术栈

- **框架**: KiloCode + OpenCode
- **模型**: MiMo (支持 100 万 Token 长上下文)
- **代码分析**: AST 解析、依赖图分析
- **异步**: asyncio
- **测试**: pytest

## 部署规模

- **部署形态**: CLI 工具 + Python 包
- **单项目支持**: 无限制文件数量
- **上下文窗口**: 100 万 Token (MiMo)
- **迭代能力**: 最多 20 轮/项目

## 安装使用

```bash
# 安装依赖
pip install -r requirements.txt

# 分析项目
python main.py path/to/your/project

# 指定重构目标
python main.py path/to/project -g "优化代码结构"
```

## 示例输出

```
[Workflow] 阶段 1/4: Analyzer 分析代码...
[Workflow] 分析完成: 15 个文件, 发现 23 个问题

[Workflow] 阶段 2/4: Planner 生成重构计划...
[Workflow] 规划完成: 12 个重构任务

[Workflow] 阶段 3/4: Executor 执行 + Reviewer 审查...
[Workflow] 迭代轮次 1/20
[Workflow] 审查结果: score=6.5, passed=False
[Workflow] 审查未通过，触发反馈修正...
[Workflow] 迭代轮次 2/20
[Workflow] 审查结果: score=8.2, passed=True
[Workflow] 审查通过，流程收敛

============================================================
执行摘要
============================================================
状态: 成功 ✓
总迭代轮次: 2
反馈轮次: 1
文件处理数: 15
任务完成: 12
任务失败: 0
最终评分: 8.2/10
执行时间: 45.23 秒
------------------------------------------------------------
工作流执行成功：共 2 轮迭代，成功 12 个任务，最终评分 8.2/10
============================================================
```

## 项目结构

```
AutoCodeReview-MultiAgent/
├── agents/                 # Agent 实现
│   ├── __init__.py
│   ├── base.py           # Agent 基类
│   ├── analyzer.py       # Analyzer Agent
│   ├── planner.py        # Planner Agent
│   ├── executor.py       # Executor Agent
│   └── reviewer.py       # Reviewer Agent
├── workflow/              # 工作流编排
│   ├── __init__.py
│   └── multi_agent_workflow.py
├── core/                  # 核心工具
├── utils/                 # 工具函数
├── tests/                 # 测试
├── examples/              # 示例
├── main.py               # 主入口
├── cli.py                # CLI 工具
└── requirements.txt
```

## License

MIT
