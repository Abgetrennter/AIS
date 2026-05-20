from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal


MessageRole = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class Message:
    role: MessageRole
    content: str

    def to_dict(self) -> dict[str, str]:
        return {"role": self.role, "content": self.content}


@dataclass(frozen=True)
class AppConfig:
    provider: str = "openai-compatible"
    model: str = "gpt-4.1-mini"
    base_url: str = "https://api.openai.com/v1"
    api_key_env: str = "OPENAI_API_KEY"
    timeout_seconds: int = 60
    retry_count: int = 1
    default_rounds: int = 2
    agents_path: Path | None = None
    prompts_path: Path | None = None
    data_dir: Path = Path("data")


@dataclass(frozen=True)
class AgentProfile:
    id: str
    name: str
    core_drive: str
    protected_need: str
    fear: str
    speaking_style: str
    responsibility: str
    boundaries: list[str]


@dataclass(frozen=True)
class PublicTurn:
    round_index: int
    agent_id: str
    agent_name: str
    public_speech: str
    created_at: str


@dataclass(frozen=True)
class PrivateNote:
    session_id: str
    topic: str
    round_index: int
    private_thought: str
    created_at: str


@dataclass(frozen=True)
class AgentMemory:
    agent_id: str
    notes: list[PrivateNote] = field(default_factory=list)


@dataclass(frozen=True)
class AgentTurnContext:
    session_id: str
    topic: str
    round_index: int
    total_rounds: int
    agent: AgentProfile
    own_memory: AgentMemory
    public_transcript: list[PublicTurn]


@dataclass(frozen=True)
class PrivateThoughtResult:
    private_thought: str


@dataclass(frozen=True)
class PublicSpeechResult:
    public_speech: str


@dataclass(frozen=True)
class ProcessReflection:
    tensions: list[str]
    repeated_themes: list[str]
    overlooked_voices: list[str]
    unresolved_questions: list[str]
    closing_observation: str


@dataclass(frozen=True)
class SessionAgent:
    id: str
    name: str


@dataclass(frozen=True)
class SessionRecord:
    id: str
    topic: str
    created_at: str
    rounds: int
    agents: list[SessionAgent]
    transcript: list[PublicTurn] = field(default_factory=list)
    reflection: ProcessReflection | None = None


@dataclass(frozen=True)
class PromptMessageTemplate:
    role: MessageRole
    content: str


@dataclass(frozen=True)
class PromptSection:
    messages: list[PromptMessageTemplate]


@dataclass(frozen=True)
class PromptBook:
    private_thought: PromptSection
    public_speech: PromptSection
    reflection: PromptSection
    repair_private_thought: PromptSection
    repair_public_speech: PromptSection
