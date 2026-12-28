# Netflix data cleaning

Week 1 of a data analytics project: find a public dataset and make it ready for analysis.

The data is [Netflix Movies and TV Shows](https://www.kaggle.com/datasets/shivamb/netflix-shows) by Shivam Bansal on Kaggle (CC0, public domain). It lists the titles on Netflix as of September 2021, one per row.

| | Raw | Clean |
|---|---|---|
| Rows | 8,807 | 8,798 |
| Columns | 12 | 13 |
| Blank cells in director, cast, country and rating | 4,294 | 0 |
| Blank dates | 10 | 10 |

## What was changed

| Code | Column | Change | Edits |
|---|---|---|---|
| C01 | all | Removed titles that were listed twice | 9 |
| C02 | title | Restored a title that had become a date ("Oct-01" is "October 1") | 1 |
| C03 | rating, duration | Moved 3 running times from rating to duration | 6 |
| C04 | date_added | Removed a space in front of the date | 87 |
| C05 | title, cast, description | Removed double spaces, line breaks and invisible characters | 37 |
| C06 | country | Removed stray commas | 7 |
| C07 | cast | Rejoined "Jr." to the actor's name | 2 |
| C08 | director, cast | Gave each person one spelling | 131 |
| C09 | rating | Merged UR (unrated) into NR (not rated) | 3 |
| C10 | director, cast, country, rating | Filled blanks with "Unknown" | 4,294 |
| C11 | date_added | Converted text dates to yyyy-mm-dd | 8,788 |
| C12 | duration | Split into a number and a unit | 8,798 |

`data/cell_log.csv` lists every edit from C01 to C10 with its old and new value. C11 and C12 change the format of a whole column, so they are not listed cell by cell.

Before:

![Raw rows with titles turned into dates and duplicate rows](images/before-titles-as-dates.png)

After:

![The same rows after cleaning](images/after-titles-as-dates.png)

## Known limits

- Ten TV shows have no date added in the source. They stay blank, because any date would be a guess.
- About 30% of titles have "Unknown" as director, so findings about directors cover only part of the data.
- Fourteen titles show a date added earlier than their release year. They were left as they are.
- Name spellings were chosen from the file itself and not checked against outside sources.

## Questions for the next stage

1. Has Netflix shifted from movies toward TV shows in what it adds each year?
2. Which countries appear on the most titles, and how does India's mix of movies and TV shows compare with that of the United States?
3. How old are titles when they reach Netflix, and has that gap narrowed over time?
4. Which months see the most new titles, and is the pattern the same for movies and TV shows?
5. Do movie running times differ by genre and by maturity rating?

## Run it

Needs Python 3.9 or later.

```
pip install -r requirements.txt
python clean_netflix.py
```

The script reads `data/netflix_titles_raw.csv` and rewrites the two other files in `data/`. The full report is in `report/`.
