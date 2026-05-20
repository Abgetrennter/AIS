import json
import tempfile
import unittest
from pathlib import Path

from inner_council.agents import AgentConfigError, load_agents


class AgentsTest(unittest.TestCase):
    def test_load_default_agents(self):
        agents = load_agents(Path("configs/agents.default.json"))

        self.assertEqual(len(agents), 6)
        self.assertEqual(agents[0].name, "期待者")

    def test_invalid_agent_reports_field(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "agents.json"
            path.write_text(json.dumps([{"id": "bad"}]), encoding="utf-8")

            with self.assertRaisesRegex(AgentConfigError, "缺少字段"):
                load_agents(path)


if __name__ == "__main__":
    unittest.main()
