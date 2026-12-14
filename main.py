from dataclasses import dataclass
import math
import os

import requests

from analysis.text_analysis import (
    count_total_tokens,
    filter_reviews,
    get_ngram_frequencies,
    normalize_frequencies,
)
from steam_api import MAX_PAGES, fetch_reviews, search_games


LANGUAGES = [
    ("arabic", "العربية"),
    ("bulgarian", "Български"),
    ("schinese", "简体中文"),
    ("tchinese", "繁體中文"),
    ("czech", "Čeština"),
    ("danish", "Dansk"),
    ("dutch", "Nederlands"),
    ("english", "English"),
    ("finnish", "Suomi"),
    ("french", "Français"),
    ("german", "Deutsch"),
    ("greek", "Ελληνικά"),
    ("hungarian", "Magyar"),
    ("indonesian", "Bahasa Indonesia"),
    ("italian", "Italiano"),
    ("japanese", "日本語"),
    ("koreana", "한국어"),
    ("norwegian", "Norsk"),
    ("polish", "Polski"),
    ("portuguese", "Português"),
    ("brazilian", "Português (Brasil)"),
    ("romanian", "Română"),
    ("russian", "Русский"),
    ("spanish", "Español"),
    ("swedish", "Svenska"),
    ("thai", "ไทย"),
    ("turkish", "Türkçe"),
    ("ukrainian", "Українська"),
    ("vietnamese", "Tiếng Việt"),
]

CATEGORY_NAMES = {
    "positive": "положительные",
    "negative": "отрицательные",
    "both": "положительные и отрицательные",
}


def clear_console():
    """Очищает экран перед отрисовкой нового меню."""
    # Перерисовываем содержимое на месте, чтобы экран не заполнялся историей команд.
    os.system("cls" if os.name == "nt" else "clear")


def wait_for_menu():
    """Оставляет текущий экран видимым, пока пользователь не готов продолжить."""
    input("\nНажмите Enter, чтобы вернуться в меню...")


@dataclass
class AnalyzerSettings:
    """Параметры, выбранные пользователем в консольном меню."""

    game_id: int | None = None
    game_name: str | None = None
    language: str = "english"
    minimum_hours: float = 0
    category: str = "both"
    max_pages: int = MAX_PAGES


def show_settings(settings):
    """Печатает текущие параметры анализа."""
    print("\nВыбранные параметры:")
    print(f"  Игра: {settings.game_name or 'не выбрана'}")
    print(f"  Язык: {dict(LANGUAGES).get(settings.language, settings.language)}")
    print(f"  Минимум часов: {settings.minimum_hours:g}")
    print(f"  Категория: {CATEGORY_NAMES[settings.category]}")
    print(f"  Страниц Steam для загрузки: {settings.max_pages}")


def choose_game(settings):
    """Ищет игру в Steam; при отсутствии результата предлагает повторить ввод."""
    message = ""
    while True:
        clear_console()
        print("Steam Analyzer — выбор игры")
        if message:
            print(f"\n{message}")
            message = ""

        query = input("\nВведите название игры (0 — назад): ").strip()
        if query == "0":
            return
        if not query:
            message = "Введите название игры."
            continue

        try:
            games = search_games(query)
        except (requests.RequestException, RuntimeError) as error:
            print(f"Не удалось выполнить поиск игры в Steam: {error}")
            return

        if not games:
            message = "Игра не найдена. Попробуйте снова."
            continue

        clear_console()
        print("Steam Analyzer — выбор игры")
        print("\nНайденные игры:")
        for index, game in enumerate(games, start=1):
            print(f"{index} - {game['name']} (App ID: {game['id']})")
        print("0 - Искать другое название")

        answer = input("Выберите игру: ").strip()
        if answer == "0":
            continue
        if not answer.isdigit() or not 1 <= int(answer) <= len(games):
            message = "Некорректный выбор. Попробуйте снова."
            continue

        game = games[int(answer) - 1]
        settings.game_id = game["id"]
        settings.game_name = game["name"]
        print(f"Выбрана игра: {settings.game_name}")
        return


def choose_language(settings):
    """Позволяет выбрать один из языков, поддерживаемых Steam."""
    print("\nДоступные языки отзывов:")
    for index, (code, name) in enumerate(LANGUAGES, start=1):
        default = " (по умолчанию)" if code == "english" else ""
        print(f"{index} - {name}{default}")

    answer = input("Введите номер языка (0 — назад): ").strip()
    if answer == "0":
        return
    if not answer.isdigit() or not 1 <= int(answer) <= len(LANGUAGES):
        print("Некорректный выбор языка.")
        return

    settings.language = LANGUAGES[int(answer) - 1][0]
    print(f"Выбран язык: {dict(LANGUAGES)[settings.language]}")


def choose_category(settings):
    """Выбирает позитивные, негативные или обе категории отзывов."""
    categories = [
        ("positive", "Положительные"),
        ("negative", "Отрицательные"),
        ("both", "Обе категории"),
    ]
    print("\nКатегории отзывов:")
    for index, (_, label) in enumerate(categories, start=1):
        print(f"{index} - {label}")

    answer = input("Выберите категорию (0 — назад): ").strip()
    if answer == "0":
        return
    if not answer.isdigit() or not 1 <= int(answer) <= len(categories):
        print("Некорректный выбор категории.")
        return

    settings.category = categories[int(answer) - 1][0]
    print(f"Выбрана категория: {CATEGORY_NAMES[settings.category]}")


def choose_minimum_hours(settings):
    """Проверяет и сохраняет минимальное время игры в часах."""
    answer = input("Введите минимум часов в игре (число >= 0; «назад» — возврат): ").strip()
    if answer.casefold() in {"back", "назад"}:
        return
    try:
        hours = float(answer)
    except ValueError:
        print("Введите число, например 10 или 2.5.")
        return
    if not math.isfinite(hours) or hours < 0:
        print("Введите конечное число часов, равное нулю или больше.")
        return

    settings.minimum_hours = hours
    print(f"Минимум установлен: {hours:g} ч.")


def choose_page_count(settings):
    """Запрашивает положительное число страниц отзывов для загрузки."""
    answer = input(
        "Сколько страниц Steam загрузить? (целое число >= 1; "
        "0 или «назад» — возврат): "
    ).strip()
    if answer == "0" or answer.casefold() in {"back", "назад"}:
        return
    try:
        page_count = int(answer)
    except ValueError:
        print("Введите целое число страниц.")
        return
    if page_count < 1:
        print("Количество страниц должно быть не меньше 1.")
        return

    settings.max_pages = page_count
    print(f"Будет загружено не более {page_count} страниц.")


def analyze(settings):
    """Загружает отзывы и выводит самые частые триграммы выбранных категорий."""
    if settings.game_id is None:
        print("Ошибка: сначала выберите игру с помощью команды 1.")
        return

    review_type = {
        "positive": "positive",
        "negative": "negative",
        "both": "all",
    }[settings.category]
    print(f"\nЗагружаю отзывы для {settings.game_name}...")
    try:
        reviews = fetch_reviews(
            app_id=settings.game_id,
            language=settings.language,
            review_type=review_type,
            max_pages=settings.max_pages,
        )
    except (requests.RequestException, RuntimeError) as error:
        print(f"Не удалось загрузить отзывы из Steam: {error}")
        return

    if not reviews:
        print("Steam не вернул отзывы для выбранных параметров.")
        return

    filtered = filter_reviews(
        reviews,
        category=settings.category,
        minimum_hours=settings.minimum_hours,
    )
    if filtered.empty:
        print("После применения фильтров отзывов не осталось.")
        return

    if settings.category == "both":
        selected_categories = (
            ("positive", "Положительные"),
            ("negative", "Отрицательные"),
        )
    else:
        selected_categories = (
            (settings.category, CATEGORY_NAMES[settings.category].capitalize()),
        )

    print(
        f"\nИгра: {settings.game_name} | "
        f"Язык: {dict(LANGUAGES).get(settings.language, settings.language)} | "
        f"Минимум часов: {settings.minimum_hours:g} | "
        f"Отзывов после фильтрации: {len(filtered)}"
    )
    for category, label in selected_categories:
        group = filter_reviews(
            filtered,
            category=category,
            minimum_hours=settings.minimum_hours,
        )
        print(f"\nТРИГРАММЫ — {label.upper()} ({len(group)} отзывов)")
        if group.empty:
            print("Для этой категории нет отзывов.")
            continue

        counts = get_ngram_frequencies(
            group["review"].dropna(),
            n=3,
            language=settings.language,
        )
        if not counts:
            print("Не удалось выделить триграммы.")
            continue

        total_tokens = count_total_tokens(group["review"].dropna())
        rates = normalize_frequencies(counts, total_tokens)
        for trigram, count in counts.most_common(20):
            print(
                f"  {' '.join(trigram)} — {count} раз; "
                f"{rates[trigram]:.3f} на 1000 слов"
            )


def main():
    """Запускает интерактивное консольное меню."""
    settings = AnalyzerSettings()

    while True:
        clear_console()
        print("Welcome to Steam Analyzer. What do you want analyze now")
        print(
            "\n0 - Check chosen parameters\n"
            "1 - Choose game\n"
            "2 - Choose language\n"
            "3 - Choose categories\n"
            "4 - Exit\n"
            "5 - Choose minimum playtime\n"
            "6 - Choose Steam pages to download\n"
            "10 - Analyze"
        )
        command = input("Введите команду: ").strip()
        clear_console()
        if command == "0":
            show_settings(settings)
        elif command == "1":
            choose_game(settings)
        elif command == "2":
            choose_language(settings)
        elif command == "3":
            choose_category(settings)
        elif command == "4":
            print("До свидания!")
            return
        elif command == "5":
            choose_minimum_hours(settings)
        elif command == "6":
            choose_page_count(settings)
        elif command == "10":
            analyze(settings)
        else:
            print("Неизвестная команда. Выберите команду из списка.")

        # Не стираем результат, пока пользователь его не просмотрел.
        wait_for_menu()


if __name__ == "__main__":
    main()
