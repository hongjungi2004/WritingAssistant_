import unittest

from client.core.line_structure import preserve_replacement_structure


class ReplacementStructureTests(unittest.TestCase):
    def test_keeps_existing_line_boundaries_when_counts_match(self):
        original = (
            "1. 기본 문자 서식\n"
            "일반 텍스트, 굵게, 기울임, 밑줄, 파란색 강조, 취소선\n"
            "외부 링크 예시: OpenAI"
        )
        replacement = (
            "1. 기본 문자 서식  \n"
            "일반 텍스트, 굵게, 기울임, 밑줄, 파란색 강조, 취소선  \n"
            "외부 링크 예시: OpenAI"
        )

        restored = preserve_replacement_structure(original, replacement)

        self.assertEqual(restored, original)
        self.assertNotIn("서식 일반\n텍스트", restored)


if __name__ == "__main__":
    unittest.main()
