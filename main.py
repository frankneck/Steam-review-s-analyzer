import requests
import json 
import pandas as pd

APP_ID = 1716740
MAX_PAGES = 100

url = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"

def get_reviews() :
    reviews = []
    cursor = "*"

    for page in range(MAX_PAGES) :
        params = {
            "appid" : APP_ID,
            "filter" : 1,
            "languages[0]" : "english",
            "review_type" : 0,
            "purchase_type" : 1,
            "num_per_page" : 100,
            "cursor" : cursor,
        }

        response = requests.get(url, params=params)

        print(f"HTTP Status: {response.status_code}")

        response.raise_for_status()

        data = response.json()["response"]

        page_reviews = data.get("reviews", [])

        print(f"Страница {page + 1} : {len(page_reviews)} отзывов")

        if not page_reviews :
            break;

        reviews.extend(page_reviews)
        cursor = data["cursor"]

    return reviews

reviews = get_reviews()

with open ("data/raw/starfield_reviews.json", "w", encoding="utf-8") as file :
    json.dump(reviews, file, ensure_ascii=False, indent=2)

df = pd.DataFrame(reviews)

df = pd.json_normalize(reviews, sep="_")
df = df.drop_duplicates(subset="recommendationid")

df["playtime_hours"] = df["author_playtime_at_review"] / 60
df["created_at"] = pd.to_datetime(df["timestamp_created"], unit="s", utc=True)
df.to_csv("data/processed/starfield_reviews.csv", index=False, encoding="utf-8-sig")

print(f"Всего отзывов: {len(df)}")
print(df.head())