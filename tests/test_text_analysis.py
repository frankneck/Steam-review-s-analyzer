import unittest

from analysis.text_analysis import filter_reviews, get_ngram_frequencies


class FilterReviewsTests(unittest.TestCase):
    """Проверки фильтрации по оценке и времени игры."""

    def setUp(self):
        self.reviews = [
            {"voted_up": True, "author_playtime_at_review": 600, "review": "Great game"},
            {"voted_up": True, "author_playtime_at_review": 599, "review": "Good game"},
            {"voted_up": False, "author_playtime_at_review": 1200, "review": "Bad game"},
        ]

    def test_filters_by_category_and_minimum_hours(self):
        result = filter_reviews(self.reviews, category="positive", minimum_hours=10)

        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0]["review"], "Great game")

    def test_both_categories_include_reviews_without_a_minimum(self):
        result = filter_reviews(self.reviews, category="both", minimum_hours=0)

        self.assertEqual(len(result), 3)


class TrigramTests(unittest.TestCase):
    """Проверки извлечения английских и русских триграмм."""

    def test_counts_content_trigrams_and_skips_generic_phrases(self):
        counts = get_ngram_frequencies(
            ["the game is great, the game is great, the and if"],
            language="english",
        )

        self.assertNotIn(("the", "game", "is"), counts)
        self.assertEqual(counts[("game", "is", "great")], 2)
        self.assertNotIn(("the", "and", "if"), counts)

    def test_tokenizes_cyrillic_reviews(self):
        counts = get_ngram_frequencies(
            ["игра очень хорошая"],
            language="russian",
        )

        self.assertEqual(counts[("игра", "очень", "хорошая")], 1)


if __name__ == "__main__":
    unittest.main()
