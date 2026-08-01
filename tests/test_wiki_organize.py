import unittest

from tools import wiki_organize as organize


class TopicClassificationTest(unittest.TestCase):
    def test_classifies_a_multi_topic_talk(self):
        topics = organize.classify_topics(
            "겸손하게 평화를 이루는 사람이 되십시오",
            "교만을 버리고 다른 사람과 갈등을 해결하는 방법을 설명한다.",
        )
        self.assertIn("겸손과 교만", topics)
        self.assertIn("평화", topics)

    def test_does_not_use_weak_generic_words_as_topics(self):
        topics = organize.classify_topics("주요 장면", "새 발표와 보고를 소개한다.")
        self.assertEqual(topics, [])


class RelatedPagesTest(unittest.TestCase):
    def test_preserves_curated_annotations_when_topic_already_present(self):
        text = """## 관련 페이지

- [[concepts/평화]] — 능동적 평화의 측면
- [[entities/예수 그리스도]]

## 출처
"""
        self.assertEqual(organize.sync_related_pages(text, ["평화"]), text)

    def test_appends_new_topic_without_removing_existing_links(self):
        text = """## 관련 페이지

[[entities/예수 그리스도]] · [[overview]]

## 출처
"""
        updated = organize.sync_related_pages(text, ["평화"])
        self.assertIn("[[entities/예수 그리스도]]", updated)
        self.assertIn("[[concepts/평화]]", updated)

    def test_auto_reclassification_replaces_stale_topic_only(self):
        text = """## 관련 페이지

[[entities/예수 그리스도]] · [[overview]] · [[concepts/평화]]

## 출처
"""
        updated = organize.sync_related_pages(text, ["사랑"], replace_topics=True)
        self.assertIn("[[entities/예수 그리스도]]", updated)
        self.assertNotIn("[[concepts/평화]]", updated)
        self.assertIn("[[concepts/사랑]]", updated)


if __name__ == "__main__":
    unittest.main()
