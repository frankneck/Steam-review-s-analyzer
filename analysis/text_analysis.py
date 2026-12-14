"""Подготовка отзывов и подсчёт n-грамм для выбранного языка."""

import math
import re
from collections import Counter

import pandas as pd


STOP_WORDS = {
    "english": frozenset(
        "a an the and or but if then than so because as at by for from in into "
        "of on onto to with about above after again against all am any are aren't "
        "as be been before being below between both can cannot could couldn't did "
        "didn't do does doesn't doing don't down during each few further had hadn't "
        "has hasn't have haven't having he her here hers herself him himself his "
        "how i i'm i've i'll i'd if is isn't it its itself just me more most mustn't "
        "my myself no nor not now of off once only other ought our ours ourselves "
        "out over own same she shouldn't should so some such than that that's their "
        "theirs them themselves then there these they this those through too under "
        "until up very was wasn't we were weren't what when where which while who "
        "whom why will with won't would wouldn't you your yours yourself yourselves"
        .split()
    ),
    "russian": frozenset(
        "а без более бы был была были было быть в вам вас весь во вот все всего "
        "всех вы где да даже для до его ее если есть ещё же за здесь и из или им "
        "их к как ко когда кто ли либо мне может мы на над надо наш не него нее "
        "нет ни них но о об один она они оно от по под при с сам со так такой "
        "там те тем то того тоже той только том ты у уже чем что чтобы эта эти это "
        "я"
        .split()
    ),
}

TOKEN_PATTERN = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", flags=re.UNICODE)


def tokenize(text):
    """Разбивает текст на слова, сохраняя буквы любых Unicode-языков."""
    if not isinstance(text, str):
        return []
    return TOKEN_PATTERN.findall(text.casefold())


def filter_reviews(reviews, category="both", minimum_hours=0):
    """Фильтрует Steam отзывы по рекомендации и времени игры на момент отзыва."""
    if category not in {"positive", "negative", "both"}:
        raise ValueError(f"Неизвестная категория отзывов: {category}")
    if not math.isfinite(minimum_hours) or minimum_hours < 0:
        raise ValueError("Минимум часов должен быть конечным числом не меньше нуля.")

    frame = reviews.copy() if isinstance(reviews, pd.DataFrame) else pd.DataFrame(reviews)
    if frame.empty:
        return frame
    if "voted_up" not in frame or "author_playtime_at_review" not in frame:
        raise ValueError("В отзывах Steam отсутствуют поля оценки или времени игры.")

    if category != "both":
        wanted_vote = category == "positive"
        frame = frame[frame["voted_up"].map(_as_boolean) == wanted_vote]

    playtime_minutes = pd.to_numeric(
        frame["author_playtime_at_review"],
        errors="coerce",
    ).fillna(0)
    return frame[playtime_minutes >= minimum_hours * 60].copy()


def get_ngram_frequencies(reviews, n=3, language="english"):
    """Считает n-граммы, отбрасывая фразы, состоящие почти целиком из стоп-слов."""
    if n < 1:
        raise ValueError("Размер n-граммы должен быть больше нуля.")

    stop_words = STOP_WORDS.get(language, frozenset())
    counts = Counter()
    for review in reviews:
        words = tokenize(review)
        for start in range(len(words) - n + 1):
            gram = tuple(words[start : start + n])
            if sum(word not in stop_words for word in gram) >= (n + 1) // 2:
                counts[gram] += 1
    return counts


def normalize_frequencies(counts, total_tokens):
    """Возвращает частоту n-грамм на тысячу токенов."""
    if total_tokens <= 0:
        return {}
    return {
        gram: frequency / total_tokens * 1000
        for gram, frequency in counts.items()
    }


def count_total_tokens(reviews):
    """Считает число слов в наборе отзывов."""
    return sum(len(tokenize(review)) for review in reviews)


def _as_boolean(value):
    """Нормализует логическое поле, в том числе если оно пришло строкой."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.casefold() == "true"
    return bool(value)
