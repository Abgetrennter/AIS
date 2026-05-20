import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from inner_council.config import ConfigError, load_config, resolve_api_key


class ConfigTest(unittest.TestCase):
    def test_load_env_file_config(self):
        with tempfile.TemporaryDirectory() as directory:
            env_path = Path(directory) / ".env"
            env_path.write_text(
                "\n".join(
                    [
                        "INNER_COUNCIL_API_KEY=test-key",
                        "INNER_COUNCIL_API_KEY_ENV=INNER_COUNCIL_API_KEY",
                        "INNER_COUNCIL_MODEL=test-model",
                        "INNER_COUNCIL_BASE_URL=https://example.test/v1",
                        "INNER_COUNCIL_DEFAULT_ROUNDS=3",
                    ]
                ),
                encoding="utf-8",
            )

            with patch.dict(os.environ, {}, clear=True):
                config = load_config(env_path=env_path)

                self.assertEqual(config.model, "test-model")
                self.assertEqual(config.base_url, "https://example.test/v1")
                self.assertEqual(config.default_rounds, 3)
                self.assertEqual(resolve_api_key(config), "test-key")

    def test_invalid_env_integer_reports_variable(self):
        with tempfile.TemporaryDirectory() as directory:
            env_path = Path(directory) / ".env"
            env_path.write_text(
                "INNER_COUNCIL_DEFAULT_ROUNDS=bad",
                encoding="utf-8",
            )

            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaisesRegex(ConfigError, "INNER_COUNCIL_DEFAULT_ROUNDS"):
                    load_config(env_path=env_path)


if __name__ == "__main__":
    unittest.main()
