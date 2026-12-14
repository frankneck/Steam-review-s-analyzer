import unittest
from unittest.mock import Mock, patch

from steam_api import fetch_reviews


class FetchReviewsTests(unittest.TestCase):
    """Проверяет разбор страниц Steam и вложенных данных автора."""

    @patch("steam_api.requests.get")
    def test_fetches_pages_and_flattens_playtime_fields(self, get):
        first_page = {
            "response": {
                "reviews": [
                    {
                        "review": "The game is great",
                        "voted_up": False,
                        "author": {"playtime_at_review": 600},
                    }
                ],
                "cursor": "next-page",
            }
        }
        second_page = {
            "response": {
                "reviews": [
                    {
                        "review": "Another review",
                        "voted_up": False,
                        "author": {"playtime_at_review": 1200},
                    }
                ],
                "cursor": "next-page",
            }
        }
        get.side_effect = [
            _response(first_page),
            _response(second_page),
        ]

        reviews = fetch_reviews(123, "english", "negative", max_pages=5)

        self.assertEqual(len(reviews), 2)
        self.assertEqual(reviews[0]["author_playtime_at_review"], 600)
        self.assertEqual(get.call_args_list[0].kwargs["params"]["review_type"], 2)
        self.assertEqual(get.call_args_list[1].kwargs["params"]["cursor"], "next-page")


def _response(payload):
    response = Mock()
    response.json.return_value = payload
    response.raise_for_status.return_value = None
    return response


if __name__ == "__main__":
    unittest.main()
