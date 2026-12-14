"""Поиск игр и получение отзывов через открытые API Steam."""

import requests


STORE_SEARCH_URL = "https://store.steampowered.com/api/storesearch/"
REVIEWS_URL = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"
MAX_PAGES = 300
REQUEST_TIMEOUT = 30
REVIEW_TYPES = {"all": 0, "positive": 1, "negative": 2}


def search_games(query):
    """Возвращает найденные Steam игры с названием и App ID."""
    response = requests.get(
        STORE_SEARCH_URL,
        params={"term": query, "l": "english", "cc": "us"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError as error:
        raise RuntimeError("Steam вернул некорректный ответ при поиске игры.") from error

    if not isinstance(payload, dict):
        raise RuntimeError("Steam вернул неожиданный ответ при поиске игры.")

    games = payload.get("items", [])
    return [
        {"id": game["id"], "name": game["name"]}
        for game in games
        if isinstance(game.get("id"), int) and game.get("name")
    ]


def fetch_reviews(app_id, language, review_type="all", max_pages=MAX_PAGES):
    """Загружает отзывы страницами, пока Steam возвращает следующий курсор."""
    if review_type not in REVIEW_TYPES:
        raise ValueError(f"Неизвестный тип отзывов: {review_type}")

    reviews = []
    cursor = "*"
    progress_shown = False

    for page in range(max_pages):
        response = requests.get(
            REVIEWS_URL,
            params={
                "appid": app_id,
                "filter": 1,
                "languages[0]": language,
                "review_type": REVIEW_TYPES[review_type],
                "purchase_type": 1,
                "json": 1,
                "num_per_page": 100,
                "cursor": cursor,
            },
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        try:
            root = response.json()
        except ValueError as error:
            raise RuntimeError("Steam вернул некорректный ответ с отзывами.") from error

        if not isinstance(root, dict):
            raise RuntimeError("Steam вернул отзывы в неожиданном формате.")
        payload = root.get("response")
        if not isinstance(payload, dict):
            raise RuntimeError("Steam вернул отзывы в неожиданном формате.")
        data = payload.get("reviews", [])
        if not isinstance(data, list):
            raise RuntimeError("Steam вернул отзывы в неожиданном формате.")
        if not data:
            break

        reviews.extend(_flatten_review(review) for review in data)
        next_cursor = payload.get("cursor")
        if (page + 1) % 10 == 0:
            # Обновляем одну строку статуса, не засоряя окно по ходу загрузки.
            print(
                f"\rЗагружено страниц: {page + 1}; отзывов: {len(reviews)}",
                end="",
                flush=True,
            )
            progress_shown = True
        if not next_cursor or next_cursor == cursor:
            break
        cursor = next_cursor
    else:
        if progress_shown:
            print()
            progress_shown = False
        print(f"Достигнут предел загрузки ({max_pages} страниц).")

    if progress_shown:
        print()
    elif reviews and len(reviews) % 100:
        print(f"Загружено отзывов: {len(reviews)}")
    return reviews


def _flatten_review(review):
    """Переносит сведения об авторе в плоские поля, пригодные для фильтрации."""
    flattened = {key: value for key, value in review.items() if key != "author"}
    author = review.get("author")
    if isinstance(author, dict):
        flattened.update(
            {f"author_{key}": value for key, value in author.items()}
        )
    return flattened
