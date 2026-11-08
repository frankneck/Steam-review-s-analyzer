import pandas as pd
import re
import nltk

from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer 
from nltk.util import ngrams
from nltk.corpus import wordnet
from collections import Counter

nltk.download("punkt_tab")
nltk.download("stopwords")
nltk.download("wordnet")
nltk.download("averaged_perceptron_tagger_eng")

lemmatizer = WordNetLemmatizer()

stop_words = set(stopwords.words("english"))
stop_words.difference_update({"not", "no", "nor"})

all_tokens = []

def clean_text(text) :
    text = text.lower()
    text = re.sub(r"[^a-z\s]", "", text)

    return text


def remove_stopwords(tokens) :
    return [ word for word in tokens if word not in stop_words ]


def lemmatize_tokens(tokens) :
    tagged_tokens = nltk.pos_tag(tokens)

    return [ lemmatizer.lemmatize(word, get_wordnet_pos(tag)) for word, tag in tagged_tokens ]


def preprocess_text(text) : 
    text = clean_text(text)
    tokens = word_tokenize(text)
    # tokens = remove_stopwords(tokens=tokens)
    tokens = lemmatize_tokens(tokens=tokens)

    return tokens


def count_total_tokens(reviews):
    total = 0

    for review in reviews:
        tokens = preprocess_text(review)
        total += len(tokens)

    return total


def normalize_frequencies(counts, total_tokens):
    return { ngram: frequency / total_tokens * 1000
        for ngram, frequency in counts.items()
    }


def get_ngram_frequencies(reviews, n=3) :
    all_ngrams = []

    for review in reviews :
        tokens = preprocess_text(review)

        review_ngrams = ngrams(tokens, n)

        for gram in review_ngrams:
            if all(word in stop_words for word in gram) :
                continue

            all_ngrams.append(gram)
    
    return Counter(all_ngrams) 

def get_wordnet_pos(tag):
    if tag.startswith("J"):
        return wordnet.ADJ
    elif tag.startswith("V"):
        return wordnet.VERB
    elif tag.startswith("N"):
        return wordnet.NOUN
    elif tag.startswith("R"):
        return wordnet.ADV

    return wordnet.NOUN

def compare_frequencies(positive, negative):
    all_ngrams = set(positive) | set(negative)

    comparison = []

    for ngram in all_ngrams:
        pos_freq = positive.get(ngram, 0)
        neg_freq = negative.get(ngram, 0)

        comparison.append({
            "ngram": " ".join(ngram),
            "positive": pos_freq,
            "negative": neg_freq,
            "difference": pos_freq - neg_freq
        })

    return pd.DataFrame(comparison)


def analyze_review(reviews) :
    all_tokens = []

    for review in reviews :
        all_tokens.extend(preprocess_text(review))

    return Counter(all_tokens)


def find_reviews(reviews, phrase):
    mask = reviews["review"].str.contains(
        rf"\b{re.escape(phrase)}\b",
        case=False,
        na=False
    )

    return reviews.loc[mask, "review"]

def get_after_but(reviews):
    results = []

    for review in reviews.dropna():
        match = re.search(
            r"\bbut\b(.{0,200})",
            review,
            flags=re.IGNORECASE | re.DOTALL
        )

        if match:
            results.append(match.group(1).strip())

    return results


df = pd.read_csv("data/processed/starfield_reviews.csv")

positive_reviews = df[df["voted_up"] == True]
negative_reviews = df[df["voted_up"] == False]

# Биграммы
positive_bigram_counts = get_ngram_frequencies(
    positive_reviews["review"].dropna(), n=2
)
negative_bigram_counts = get_ngram_frequencies(
    negative_reviews["review"].dropna(), n=2
)

# Триграммы
positive_trigram_counts = get_ngram_frequencies(
    positive_reviews["review"].dropna(), n=3
)
negative_trigram_counts = get_ngram_frequencies(
    negative_reviews["review"].dropna(), n=3
)

# Общее количество токенов
positive_total = count_total_tokens(positive_reviews["review"].dropna())
negative_total = count_total_tokens(negative_reviews["review"].dropna())

# Нормализация биграмм
positive_bigram_normalized = normalize_frequencies(
    positive_bigram_counts, positive_total
)
negative_bigram_normalized = normalize_frequencies(
    negative_bigram_counts, negative_total
)

# Нормализация триграмм
positive_trigram_normalized = normalize_frequencies(
    positive_trigram_counts, positive_total
)
negative_trigram_normalized = normalize_frequencies(
    negative_trigram_counts, negative_total
)

# Сравнение
bigram_comparison = compare_frequencies(
    positive_bigram_normalized,
    negative_bigram_normalized
)

trigram_comparison = compare_frequencies(
    positive_trigram_normalized,
    negative_trigram_normalized
)

print("BIGRAMS - POSITIVE")
print(bigram_comparison.sort_values(
    "difference", ascending=False
).head(30))

print("BIGRAMS - NEGATIVE")
print(bigram_comparison.sort_values(
    "difference"
).head(30))

print("TRIGRAMS - POSITIVE")
print(trigram_comparison.sort_values(
    "difference", ascending=False
).head(30))

print("TRIGRAMS - NEGATIVE")
print(trigram_comparison.sort_values(
    "difference"
).head(30))

mask = negative_reviews["review"].str.contains(
    r"\bwant to like\b",
    case=False,
    na=False
)

print(find_reviews(negative_reviews, "want to like"))
print(find_reviews(negative_reviews, "love this game"))
print()

negative_contexts = get_after_but(
    negative_reviews["review"]
)

for context in negative_contexts[:20]:
    print(context)

with pd.ExcelWriter(
    "data/processed/starfield_analysis.xlsx",
    engine="openpyxl"
) as writer:

    # Все отзывы
    df.to_excel(
        writer,
        sheet_name="All Reviews",
        index=False
    )

    # Положительные отзывы
    positive_reviews.to_excel(
        writer,
        sheet_name="Positive Reviews",
        index=False
    )

    # Отрицательные отзывы
    negative_reviews.to_excel(
        writer,
        sheet_name="Negative Reviews",
        index=False
    )

    # Результаты анализа биграмм
    bigram_comparison.to_excel(
        writer,
        sheet_name="Bigrams",
        index=False
    )

    # Результаты анализа триграмм
    trigram_comparison.to_excel(
        writer,
        sheet_name="Trigrams",
        index=False
    )

print("Экспорт завершён!")