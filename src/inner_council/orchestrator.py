from __future__ import annotations

from .llm_client import LLMClient
from .models import (
    AgentProfile,
    AgentTurnContext,
    PrivateNote,
    PromptBook,
    PublicTurn,
    SessionRecord,
)
from .parser import (
    ParseError,
    parse_private_thought,
    parse_public_speech,
    parse_reflection,
)
from .prompts import PromptRenderer
from .storage import JsonStorage, now_iso


class OrchestrationError(RuntimeError):
    """议会编排错误。"""


def run_session(
    topic: str,
    rounds: int,
    agents: list[AgentProfile],
    storage: JsonStorage,
    client: LLMClient,
    prompt_set: PromptBook,
    progress: callable | None = None,
    user_input: callable | None = None,
) -> SessionRecord:
    if not topic.strip():
        raise OrchestrationError("议题不能为空")
    if rounds <= 0:
        raise OrchestrationError("轮数必须大于 0")
    if not agents:
        raise OrchestrationError("至少需要一个角色")

    session = storage.create_session(topic=topic.strip(), agents=agents, rounds=rounds)
    prompts = PromptRenderer(prompt_set)

    for round_index in range(1, rounds + 1):
        for agent in agents:
            _notify(progress, f"第 {round_index} 轮：{agent.name} 正在形成内心草稿...")
            memory = storage.load_agent_memory(agent.id)
            context = AgentTurnContext(
                session_id=session.id,
                topic=session.topic,
                round_index=round_index,
                total_rounds=rounds,
                agent=agent,
                own_memory=memory,
                public_transcript=session.transcript,
            )
            raw_private = client.complete(prompts.build_private_thought_messages(context))
            try:
                private_result = parse_private_thought(raw_private)
            except ParseError:
                repaired = client.complete(
                    prompts.build_repair_private_thought_messages(raw_private)
                )
                private_result = parse_private_thought(repaired)

            timestamp = now_iso()
            storage.append_private_thought(
                agent.id,
                PrivateNote(
                    session_id=session.id,
                    topic=session.topic,
                    round_index=round_index,
                    private_thought=private_result.private_thought,
                    created_at=timestamp,
                ),
            )

            _notify(progress, f"第 {round_index} 轮：{agent.name} 正在公开发言...")
            raw_public = client.complete(
                prompts.build_public_speech_messages(
                    context, private_result.private_thought
                )
            )
            try:
                public_result = parse_public_speech(raw_public)
            except ParseError:
                repaired = client.complete(
                    prompts.build_repair_public_speech_messages(raw_public)
                )
                public_result = parse_public_speech(repaired)

            session = storage.append_public_turn(
                session,
                PublicTurn(
                    round_index=round_index,
                    agent_id=agent.id,
                    agent_name=agent.name,
                    public_speech=public_result.public_speech,
                    created_at=timestamp,
                ),
            )

        if user_input is not None:
            user_speech = user_input(round_index, session)
            if user_speech and user_speech.strip():
                session = storage.append_public_turn(
                    session,
                    PublicTurn(
                        round_index=round_index,
                        agent_id="user",
                        agent_name="用户",
                        public_speech=user_speech.strip(),
                        created_at=now_iso(),
                    ),
                )

    _notify(progress, "见证者正在整理过程张力...")
    raw_reflection = client.complete(prompts.build_reflection_messages(session))
    reflection = parse_reflection(raw_reflection)
    return storage.save_reflection(session, reflection)


def _notify(progress: callable | None, message: str) -> None:
    if progress is not None:
        progress(message)
