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


if __name__ == "__main__":
    unittest.main()
