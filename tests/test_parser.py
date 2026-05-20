import unittest

from inner_council.parser import (
    ParseError,
    parse_private_thought,
    parse_public_speech,
    parse_reflection,
)


class ParserTest(unittest.TestCase):
    def test_parse_private_thought_json(self):
        result = parse_private_thought('{"private_thought": "保护兴奋"}')

        self.assertEqual(result.private_thought, "保护兴奋")

    def test_parse_public_speech_code_fence(self):
        result = parse_public_speech(
            '```json\n{"public_speech": "我担心休息被挤掉。"}\n```'
        )

        self.assertIn("休息", result.public_speech)

    def test_reject_missing_public_field(self):
        with self.assertRaises(ParseError):
            parse_public_speech('{"private_thought": "x"}')

    def test_parse_reflection(self):
        result = parse_reflection(
            """{
              "tensions": ["期待和疲惫"],
              "repeated_themes": ["启动"],
              "overlooked_voices": ["身体"],
              "unresolved_questions": ["节奏是什么"],
              "closing_observation": "讨论还没有收束。"
            }"""
        )

        self.assertEqual(result.tensions, ["期待和疲惫"])


if __name__ == "__main__":
    unittest.main()
