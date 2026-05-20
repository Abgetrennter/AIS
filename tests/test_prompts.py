import tempfile
import unittest
from pathlib import Path

from inner_council.agents import load_agents
from inner_council.models import AgentMemory, AgentTurnContext, PrivateNote, PublicTurn
from inner_council.prompts import (
    PromptConfigError,
    PromptRenderer,
    format_context_stream,
    load_prompt_set,
)


class PromptsTest(unittest.TestCase):
    def test_load_default_prompt_set_and_render_json_example(self):
        prompt_set = load_prompt_set(Path("configs/prompts.default.json"))
        agent = load_agents(Path("configs/agents.default.json"))[0]
        renderer = PromptRenderer(prompt_set)
        context = AgentTurnContext(
            session_id="session-1",
            topic="测试议题",
            round_index=1,
            total_rounds=2,
            agent=agent,
            own_memory=AgentMemory(agent_id=agent.id),
            public_transcript=[],
        )

        messages = renderer.build_private_thought_messages(context)

        self.assertIn("期待者", messages[1].content)
        self.assertEqual([message.role for message in messages[:2]], ["system", "system"])
        self.assertIn("会议上下文流", messages[3].content)
        self.assertIn('"private_thought"', messages[-1].content)
        self.assertIn("{", messages[-1].content)

    def test_missing_prompt_key_reports_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prompts.json"
            path.write_text("{}", encoding="utf-8")

            with self.assertRaisesRegex(PromptConfigError, "缺少字段"):
                load_prompt_set(path)

    def test_old_pair_format_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prompts.json"
            path.write_text(
                """{
                  "private_thought": {"system": "x", "user": "x"},
                  "public_speech": {"messages": [{"role": "user", "content": "x"}]},
                  "reflection": {"messages": [{"role": "user", "content": "x"}]},
                  "repair_private_thought": {"messages": [{"role": "user", "content": "x"}]},
                  "repair_public_speech": {"messages": [{"role": "user", "content": "x"}]}
                }""",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(PromptConfigError, "messages"):
                load_prompt_set(path)

    def test_invalid_role_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prompts.json"
            section = '{"messages": [{"role": "bad", "content": "x"}]}'
            path.write_text(
                "{"
                f'"private_thought": {section},'
                f'"public_speech": {section},'
                f'"reflection": {section},'
                f'"repair_private_thought": {section},'
                f'"repair_public_speech": {section}'
                "}",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(PromptConfigError, "role"):
                load_prompt_set(path)

    def test_empty_content_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prompts.json"
            section = '{"messages": [{"role": "user", "content": ""}]}'
            path.write_text(
                "{"
                f'"private_thought": {section},'
                f'"public_speech": {section},'
                f'"reflection": {section},'
                f'"repair_private_thought": {section},'
                f'"repair_public_speech": {section}'
                "}",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(PromptConfigError, "content"):
                load_prompt_set(path)

    def test_context_stream_only_includes_own_private_thoughts(self):
        own_memory = AgentMemory(
            agent_id="expectant",
            notes=[
                PrivateNote(
                    session_id="s1",
                    topic="测试议题",
                    round_index=1,
                    private_thought="自己的私有思考",
                    created_at="2026-05-20T00:00:00+08:00",
                )
            ],
        )
        public_transcript = [
            PublicTurn(
                round_index=1,
                agent_id="other",
                agent_name="其他角色",
                public_speech="其他角色公开发言",
                created_at="2026-05-20T00:00:00+08:00",
            )
        ]

        stream = format_context_stream(public_transcript, own_memory)

        self.assertIn("其他角色公开发言", stream)
        self.assertIn("自己的私有思考", stream)
        self.assertNotIn("其他角色的私有思考", stream)


if __name__ == "__main__":
    unittest.main()
