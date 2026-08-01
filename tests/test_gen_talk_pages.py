import tempfile
import unittest
from pathlib import Path

from tools import gen_talk_pages as gen


class IndexSummaryTest(unittest.TestCase):
    def test_prefers_curated_one_line_summary_over_theme(self):
        body = """# 제목

## 한 줄 요약

제목을 반복하지 않는 실제 논지 요약입니다.

## 핵심 내용

- 근거
"""
        self.assertEqual(
            gen.index_summary({"theme": "제목과 같은 주제"}, body),
            "제목을 반복하지 않는 실제 논지 요약입니다.",
        )

    def test_falls_back_to_theme_for_generated_draft(self):
        self.assertEqual(gen.index_summary({"theme": "평화를 이루는 법"}, "# 제목\n"), "평화를 이루는 법")


class CuratedSourceTest(unittest.TestCase):
    def test_complete_summary_is_protected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.md"
            path.write_text("## 한 줄 요약\n\n요약\n\n## 핵심 내용\n\n- 내용\n", encoding="utf-8")
            self.assertTrue(gen.is_curated_source(path))

    def test_extract_only_page_is_not_protected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.md"
            path.write_text("## 도입부 (전사본 발췌)\n\n도입\n", encoding="utf-8")
            self.assertFalse(gen.is_curated_source(path))

    def test_monthly_program_remains_in_aggregation_but_not_source_generation(self):
        monthly = {"fm": {"category": "StudioMonthlyPrograms"}}
        talk = {"fm": {"category": "StudioTalks"}}
        all_talks = [monthly, talk]
        self.assertEqual(gen.source_generation_talks(all_talks), [talk])
        self.assertEqual(len(all_talks), 2)


if __name__ == "__main__":
    unittest.main()
