import os
import json
import csv
import time
import requests

from datetime import datetime, timezone, timedelta
from collections import defaultdict
from dotenv import load_dotenv


# ============================================================
# SETTINGS
# ============================================================

load_dotenv()

BEARER_TOKEN = os.getenv("X_BEARER_TOKEN")

if not BEARER_TOKEN:
    raise ValueError(
        "Bearer token not found. Make sure your .env file contains "
        "X_BEARER_TOKEN=YOUR_TOKEN"
    )

URL = "https://api.x.com/2/tweets/counts/all"

HEADERS = {
    "Authorization": f"Bearer {BEARER_TOKEN}"
}

START_TIME = "2017-01-01T00:00:00Z"

END_TIME = (
    datetime.now(timezone.utc) - timedelta(minutes=1)
).strftime("%Y-%m-%dT%H:%M:%SZ")

CHECKPOINT_FILE = "yearly_counts_checkpoint.json"
OUTPUT_FILE = "yearly_counts.csv"


# ============================================================
# CHECKPOINT FUNCTIONS
# ============================================================

def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    return {}


def save_checkpoint(checkpoint):
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f, indent=4)


# ============================================================
# RATE LIMIT HANDLING
# ============================================================

def wait_for_rate_limit(response, page, query):

    reset_time = response.headers.get("x-rate-limit-reset")

    if reset_time:
        wait_seconds = max(
            int(reset_time) - int(time.time()) + 5,
            5
        )
    else:
        # Fallback if X does not tell us exactly when the limit resets
        wait_seconds = 15 * 60

    print("\n" + "=" * 60)
    print("RATE LIMIT REACHED")
    print("=" * 60)
    print(f"Query: {query}")
    print(f"Page: {page}")
    print(f"Waiting approximately {wait_seconds // 60} minutes...")
    print("DO NOT close the terminal.")
    print("=" * 60 + "\n")

    time.sleep(wait_seconds)

    print("Rate-limit wait finished. Trying again...\n")


# ============================================================
# GET YEARLY COUNTS
# ============================================================

def get_yearly_counts(query, checkpoint_key):

    checkpoint = load_checkpoint()

    # --------------------------------------------------------
    # Resume from an existing checkpoint if one exists
    # --------------------------------------------------------

    if checkpoint_key in checkpoint:

        saved = checkpoint[checkpoint_key]

        yearly_counts = defaultdict(
            int,
            {
                int(year): count
                for year, count in saved.get(
                    "yearly_counts", {}
                ).items()
            }
        )

        next_token = saved.get("next_token")
        page = saved.get("page", 1)
        complete = saved.get("complete", False)

        if complete:
            print(
                f'\n"{query}" was already completed. '
                f"Using saved results."
            )
            return dict(yearly_counts)

        print(
            f'\nResuming "{query}" from saved checkpoint '
            f"at page {page}..."
        )

    else:

        yearly_counts = defaultdict(int)
        next_token = None
        page = 1

        print(f'\nStarting "{query}" from the beginning...')

    # --------------------------------------------------------
    # Request pages from X
    # --------------------------------------------------------

    while True:

        params = {
            "query": query,
            "start_time": START_TIME,
            "end_time": END_TIME,
            "granularity": "day"
        }

        if next_token:
            params["next_token"] = next_token

        # Keep retrying the SAME page if we hit a rate limit
        while True:

            try:
                response = requests.get(
                    URL,
                    headers=HEADERS,
                    params=params,
                    timeout=60
                )

            except requests.RequestException as error:
                print("\nNetwork error:")
                print(error)
                print("\nWaiting 30 seconds and trying again...")
                time.sleep(30)
                continue

            # Success
            if response.status_code == 200:
                break

            # Rate limit
            if response.status_code == 429:
                wait_for_rate_limit(
                    response=response,
                    page=page,
                    query=query
                )
                continue

            # Other API error
            print("\n" + "=" * 60)
            print(f"ERROR ON PAGE {page}")
            print("=" * 60)
            print("Status code:", response.status_code)
            print(response.text)
            print("=" * 60)

            raise SystemExit

        # ----------------------------------------------------
        # Process successful response
        # ----------------------------------------------------

        result = response.json()

        for period in result.get("data", []):
            year = int(period["start"][:4])
            yearly_counts[year] += period["tweet_count"]

        new_next_token = result.get(
            "meta", {}
        ).get("next_token")

        running_total = sum(yearly_counts.values())

        print(
            f"Page {page} complete | "
            f"Query: {query} | "
            f"Running total: {running_total:,}"
        )

        # ----------------------------------------------------
        # Save progress after EVERY successful page
        # ----------------------------------------------------

        checkpoint = load_checkpoint()

        checkpoint[checkpoint_key] = {
            "query": query,
            "yearly_counts": dict(yearly_counts),
            "next_token": new_next_token,
            "page": page + 1,
            "complete": new_next_token is None,
            "start_time": START_TIME,
            "end_time": END_TIME
        }

        save_checkpoint(checkpoint)

        # ----------------------------------------------------
        # Finished?
        # ----------------------------------------------------

        if not new_next_token:
            print(f'\nFinished query: "{query}"')
            break

        next_token = new_next_token
        page += 1

    return dict(yearly_counts)


# ============================================================
# RUN THE TWO SEARCHES
# ============================================================

print("\n" + "=" * 60)
print("X FULL-ARCHIVE YEARLY COUNTS")
print("=" * 60)

print(f"Start: {START_TIME}")
print(f"End:   {END_TIME}")

alpr_counts = get_yearly_counts(
    query="ALPR",
    checkpoint_key="ALPR"
)

flock_counts = get_yearly_counts(
    query='"Flock Safety"',
    checkpoint_key="FLOCK_SAFETY"
)


# ============================================================
# PRINT RESULTS
# ============================================================

current_year = datetime.now().year

print("\n\n")
print("=" * 60)
print("YEARLY X POST COUNTS")
print("=" * 60)

print(
    f"{'Year':<8}"
    f"{'ALPR':>18}"
    f"{'Flock Safety':>22}"
)

print("-" * 60)

for year in range(2017, current_year + 1):

    alpr = alpr_counts.get(year, 0)
    flock = flock_counts.get(year, 0)

    print(
        f"{year:<8}"
        f"{alpr:>18,}"
        f"{flock:>22,}"
    )

print("-" * 60)

alpr_total = sum(alpr_counts.values())
flock_total = sum(flock_counts.values())

print(
    f"{'TOTAL':<8}"
    f"{alpr_total:>18,}"
    f"{flock_total:>22,}"
)

print("=" * 60)


# ============================================================
# SAVE RESULTS TO CSV
# ============================================================

with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as f:

    writer = csv.writer(f)

    writer.writerow([
        "year",
        "alpr_posts",
        "flock_safety_posts"
    ])

    for year in range(2017, current_year + 1):

        writer.writerow([
            year,
            alpr_counts.get(year, 0),
            flock_counts.get(year, 0)
        ])

print(f"\nResults saved to: {OUTPUT_FILE}")
print(f"Checkpoint saved to: {CHECKPOINT_FILE}")
print("\nDone.")