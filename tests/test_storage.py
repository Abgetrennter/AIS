import tempfile
import unittest
from pathlib import Path

from inner_council.models import AgentProfile, PrivateNote, PublicTurn
from inner_council.storage import JsonStorage, now_iso


class StorageTest(unittest.TestCase):
    def test_session_and_memory_are_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = JsonStorage(Path(directory))
            agent = AgentProfile(
                id="expectant",
                name="期待者",
                core_drive="期待",
                protected_need="动力",
                fear="熄火",
                speaking_style="明亮",
                responsibility="表达期待",
                boundaries=["不做结论"],
            )
            session = storage.create_session("测试议题", [agent], 1)
            session = storage.append_public_turn(
                session,
                PublicTurn(
                    round_index=1,
                    agent_id=agent.id,
                    agent_name=agent.name,
                    public_speech="公开发言",
                    created_at=now_iso(),
                ),
            )
            storage.append_private_thought(
                agent.id,
                PrivateNote(
                    session_id=session.id,
                    topic=session.topic,
                    round_index=1,
                    private_thought="私有草稿",
                    created_at=now_iso(),
                ),
            )

            session_text = (Path(directory) / "sessions" / f"{session.id}.json").read_text(
                encoding="utf-8"
            )
            memory_text = (Path(directory) / "memory" / "expectant.json").read_text(
                encoding="utf-8"
            )
            self.assertIn("公开发言", session_text)
            self.assertNotIn("私有草稿", session_text)
            self.assertIn("私有草稿", memory_text)


if __name__ == "__main__":
    unittest.main()
