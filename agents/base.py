"""
Agent 抽象基类
定义所有 Agent 的通用接口和公共方法
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum
import json
from datetime import datetime


class AgentType(Enum):
    ANALYZER = "analyzer"
    PLANNER = "planner"
    EXECUTOR = "executor"
    REVIEWER = "reviewer"


class AgentStatus(Enum):
    IDLE = "idle"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Message:
    """Agent 间的消息传递单元"""
    sender: AgentType
    receiver: AgentType
    content: Any
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "sender": self.sender.value,
            "receiver": self.receiver.value,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }


@dataclass
class AgentConfig:
    """Agent 配置"""
    name: str
    agent_type: AgentType
    model_name: str = "MiMo-8B"
    max_tokens: int = 1000000
    temperature: float = 0.7
    system_prompt: str = ""
    tools: List[str] = field(default_factory=list)


class BaseAgent(ABC):
    """所有 Agent 的基类"""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.status = AgentStatus.IDLE
        self.message_history: List[Message] = []
        self.context_window: List[Dict] = []  # 用于长链推理的上下文

    @abstractmethod
    async def process(self, input_data: Any) -> Any:
        """处理输入并返回结果"""
        pass

    @abstractmethod
    async def think(self, prompt: str) -> str:
        """Agent 的核心推理逻辑"""
        pass

    def send_message(self, receiver: AgentType, content: Any, metadata: Dict = None) -> Message:
        """发送消息给其他 Agent"""
        msg = Message(
            sender=self.config.agent_type,
            receiver=receiver,
            content=content,
            metadata=metadata or {}
        )
        self.message_history.append(msg)
        return msg

    def receive_message(self, message: Message) -> None:
        """接收来自其他 Agent 的消息"""
        self.message_history.append(message)
        self.context_window.append(message.to_dict())
        if len(self.context_window) > 20:
            self.context_window.pop(0)

    def get_context(self) -> str:
        """获取当前上下文用于推理"""
        return json.dumps(self.context_window[-10:], ensure_ascii=False, indent=2)

    def update_status(self, status: AgentStatus) -> None:
        """更新 Agent 状态"""
        self.status = status

    async def call_llm(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """调用 LLM 的统一接口"""
        full_prompt = (system_prompt or self.config.system_prompt) + "\n\n" + prompt
        return f"[{self.config.name}] 推理结果: {prompt[:50]}..."


class AgentRegistry:
    """Agent 注册表，管理所有 Agent 实例"""

    def __init__(self):
        self.agents: Dict[AgentType, BaseAgent] = {}

    def register(self, agent: BaseAgent) -> None:
        self.agents[agent.config.agent_type] = agent

    def get(self, agent_type: AgentType) -> Optional[BaseAgent]:
        return self.agents.get(agent_type)

    def get_all(self) -> List[BaseAgent]:
        return list(self.agents.values())
