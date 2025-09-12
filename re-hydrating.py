import tweepy
import pandas as pd

# --- CONFIGURATION ---
# Replace with your own Twitter/X API v2 Bearer Token
BEARER_TOKEN = "YOUR_BEARER_TOKEN"

# Initialize Tweepy client with rate limit handling
client = tweepy.Client(bearer_token=BEARER_TOKEN, wait_on_rate_limit=True)

# Read tweet IDs from file (one ID per line)
with open("IDs.txt", "r") as f:
    tweet_ids = [line.strip() for line in f if line.strip()]

# Helper function: split list of IDs into chunks of 100 (API limit per request)
def chunked(iterable, size):
    for i in range(0, len(iterable), size):
        yield iterable[i:i + size]

# List to store tweet data
tweets_data = []

# Fetch tweets in batches of 100
for chunk in chunked(tweet_ids, 100):
    response = client.get_tweets(
        ids=chunk,
        tweet_fields=["author_id", "created_at", "lang", "public_metrics", "referenced_tweets"],
        expansions=["author_id"],
        user_fields=["name", "username"]
    )

    if not response.data:
        continue

    # Build a mapping from author_id to user info (name, username)
    users = {u.id: u for u in response.includes["users"]}

    for tweet in response.data:
        user = users.get(tweet.author_id)

        # Determine tweet type (original, retweeted, replied_to, quoted)
        tweet_type = "original"
        if tweet.referenced_tweets:
            ref_type = tweet.referenced_tweets[0]["type"]
            if ref_type == "retweeted":
                tweet_type = "retweeted"
            elif ref_type == "replied_to":
                tweet_type = "replied_to"
            elif ref_type == "quoted":
                tweet_type = "quoted"

        tweets_data.append({
            "tweet_ID": tweet.id,
            "author_name": user.name if user else None,
            "author_username": user.username if user else None,
            "created_at": tweet.created_at,
            "tweet_text": tweet.text,
            "number_of_likes": tweet.public_metrics.get("like_count", 0),
            "number_of_retweets": tweet.public_metrics.get("retweet_count", 0),
            "tweet_type": tweet_type
        })

# Convert results into a DataFrame
df = pd.DataFrame(tweets_data)

# Save to CSV
df.to_csv("rehydrated_tweets.csv", index=False, encoding="utf-8")

print(f"Successfully rehydrated {len(df)} tweets. Saved to rehydrated_tweets.csv")
