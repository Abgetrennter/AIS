import json
import tempfile
import unittest
from pathlib import Path

from inner_council.agents import load_agents
from inner_council.llm_client import LLMClient
from inner_council.models import Message
from inner_council.orchestrator import run_session
from inner_council.prompts import load_prompt_set
from inner_council.storage import JsonStorage


class FakeClient(LLMClient):
    def __init__(self):
        self.calls = 0
        self.private_calls = 0
        self.public_calls = 0

    def complete(self, messages: list[Message]) -> str:
        self.calls += 1
        if "见证者" in messages[0].content:
            return json.dumps(
                {
                    "tensions": ["期待和现实"],
                    "repeated_themes": ["节奏"],
                    "overlooked_voices": ["身体"],
                    "unresolved_questions": ["怎么留余地"],
                    "closing_observation": "讨论呈现了多股力量。",
                },
                ensure_ascii=False,
            )
        contents = "\n".join(message.content for message in messages)
        if '"private_thought"' in contents:
            self.private_calls += 1
            return json.dumps(
                {"private_thought": f"私有草稿 {self.private_calls}"},
                ensure_ascii=False,
            )
        self.public_calls += 1
        return json.dumps(
            {"public_speech": f"公开发言 {self.public_calls}"},
            ensure_ascii=False,
        )


class OrchestratorTest(unittest.TestCase):
    def test_run_session_with_fake_client(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = JsonStorage(Path(directory))
            agents = load_agents(Path("configs/agents.default.json"))[:2]
            prompt_set = load_prompt_set(Path("configs/prompts.default.json"))
            client = FakeClient()

            session = run_session(
                topic="我想开始一个新计划",
                rounds=2,
                agents=agents,
                storage=storage,
                client=client,
                prompt_set=prompt_set,
            )

            self.assertEqual(len(session.transcript), 4)
            self.assertIsNotNone(session.reflection)
            self.assertEqual(client.private_calls, 4)
            self.assertEqual(client.public_calls, 4)
            session_text = (Path(directory) / "sessions" / f"{session.id}.json").read_text(
                encoding="utf-8"
            )
            self.assertIn("公开发言", session_text)
            self.assertNotIn("私有草稿", session_text)

    def test_user_turn_is_added_to_public_transcript(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = JsonStorage(Path(directory))
            agents = load_agents(Path("configs/agents.default.json"))[:1]
            prompt_set = load_prompt_set(Path("configs/prompts.default.json"))

            session = run_session(
                topic="我想开始一个新计划",
                rounds=1,
                agents=agents,
                storage=storage,
                client=FakeClient(),
                prompt_set=prompt_set,
                user_input=lambda _round_index, _session: "我想补充一点自己的感受",
            )

            self.assertEqual(len(session.transcript), 2)
            self.assertEqual(session.transcript[-1].agent_id, "user")
            self.assertEqual(session.transcript[-1].agent_name, "用户")
            self.assertIn("补充", session.transcript[-1].public_speech)
            session_text = (Path(directory) / "sessions" / f"{session.id}.json").read_text(
                encoding="utf-8"
            )
            memory_text = (Path(directory) / "memory" / f"{agents[0].id}.json").read_text(
                encoding="utf-8"
            )
            self.assertIn("我想补充一点自己的感受", session_text)
            self.assertNotIn("我想补充一点自己的感受", memory_text)

    def test_empty_user_turn_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = JsonStorage(Path(directory))
            agents = load_agents(Path("configs/agents.default.json"))[:1]
            prompt_set = load_prompt_set(Path("configs/prompts.default.json"))

            session = run_session(
                topic="我想开始一个新计划",
                rounds=1,
                agents=agents,
                storage=storage,
                client=FakeClient(),
                prompt_set=prompt_set,
                user_input=lambda _round_index, _session: "   ",
            )

            self.assertEqual(len(session.transcript), 1)
            self.assertEqual(session.transcript[0].agent_id, agents[0].id)


if __name__ == "__main__":
    unittest.main()
