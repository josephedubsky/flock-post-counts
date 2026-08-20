# Flock Safety and ALPR Discussion on X

This repository contains code used to measure the volume of discussion surrounding automated license plate readers (ALPRs) and Flock Safety on X.

## What the code measures

The script queries X's **Full-Archive Post Counts API**:

`GET /2/tweets/counts/all`

It counts Posts matching two searches:

* `ALPR`
* `"Flock Safety"`

`ALPR` is a keyword search. `"Flock Safety"` is an exact-phrase search. No additional language, repost, reply, or account filters are applied.

The API returns daily Post counts, which the script aggregates by calendar year beginning January 1, 2017. It does **not** download individual Posts or user information.

## Reproducing the results

You will need:

* Python
* An X Developer account with access to full-archive Post Counts
* An X API Bearer Token
* Paid X API credits

Install the required Python packages:

```bash
pip install requests python-dotenv
```

Create a file named `.env` in the same directory as the script and add your Bearer Token:

```text
X_BEARER_TOKEN=YOUR_BEARER_TOKEN_HERE
```

Do not publish or commit this `.env` file. The included `.gitignore` excludes it from Git.

Then run:

```bash
python yearly_counts.py
```

The script handles pagination and X API rate limits automatically and saves the resulting annual counts to `yearly_counts.csv`.

Full-archive Post Counts are a paid X API service, so reproducing the complete historical query will incur a small API charge. Pricing is determined by X and may change over time.

## Timing and reproducibility

The script uses the time at which it is run as the end of the sample. The included `yearly_counts.csv` therefore records the results obtained when the data were collected on **August 20, 2026**.

A later replication will extend the query through a later date and therefore will not necessarily reproduce the included counts exactly. Counts will generally increase as additional Posts are published, but they may also decrease because Posts can be deleted, accounts can become protected or suspended, or X's historical archive can otherwise change.

Accordingly, `yearly_counts.csv` should be treated as the archived output of the original data collection, while `yearly_counts.py` provides the procedure needed to reproduce or update the analysis.

## Interpretation

These figures represent the number of Posts returned by X's Full-Archive Post Counts API that match the specified queries. They should not be interpreted as numbers of unique users, views, impressions, or independent conversations, nor as a representative measure of public opinion.

They are used only as a descriptive measure of the volume and recent growth of discussion surrounding ALPRs and Flock Safety on X.

For details on the underlying endpoint and search behavior, see X's official documentation for **Full-Archive Post Counts**.
