import contextlib
import io
import unittest
from unittest.mock import patch

from main import AnalyzerSettings, analyze, choose_page_count
from steam_api import MAX_PAGES


class PageCountTests(unittest.TestCase):
    """Проверяет настройку лимита страниц в консольном меню."""

    def test_default_page_count_uses_existing_steam_limit(self):
        self.assertEqual(AnalyzerSettings().max_pages, MAX_PAGES)

    @patch("builtins.input", return_value="12")
    def test_accepts_positive_page_count(self, _input):
        settings = AnalyzerSettings()

        choose_page_count(settings)

        self.assertEqual(settings.max_pages, 12)

    @patch("builtins.input", return_value="0")
    def test_zero_returns_without_changing_page_count(self, _input):
        settings = AnalyzerSettings(max_pages=15)

        choose_page_count(settings)

        self.assertEqual(settings.max_pages, 15)

    @patch("main.fetch_reviews", return_value=[])
    def test_analyze_uses_selected_page_count(self, fetch_reviews):
        settings = AnalyzerSettings(game_id=123, game_name="Example", max_pages=7)

        with contextlib.redirect_stdout(io.StringIO()):
            analyze(settings)

        fetch_reviews.assert_called_once_with(
            app_id=123,
            language="english",
            review_type="all",
            max_pages=7,
        )


if __name__ == "__main__":
    unittest.main()
