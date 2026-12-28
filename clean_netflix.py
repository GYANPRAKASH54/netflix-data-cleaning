"""Clean the Kaggle file "Netflix Movies and TV Shows".

Reads   data/netflix_titles_raw.csv
Writes  data/netflix_titles_clean.csv  (the cleaned table)
        data/cell_log.csv              (every cell edit, with old and new value)

Run with:  python clean_netflix.py
"""

import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"

# Titles listed twice: {row to remove: row to keep}.
# Found by matching type, director, release year and duration, then reading
# the titles side by side.
DUPLICATES = {
    "s6530": "s3372",  # Consequences (hidden space after the title)
    "s6706": "s304",   # Esperando la carroza
    "s7346": "s160",   # Love in a Puff
    "s8023": "s1271",  # Sin senos sí hay paraíso
    "s5966": "s4523",  # 22 July, damaged to "22-Jul"
    "s5965": "s3997",  # February 9, damaged to "Feb-09"
    "s5967": "s3963",  # 15 August, damaged to "15-Aug"
    "s7091": "s52",    # InuYasha the Movie 2
    "s6450": "s2271",  # Chashme Baddoor
}

# Similar names that may belong to different people, so they are not merged.
KEEP_APART = [
    "Cesar Romero", "JR", "Nicolas Martinez", "Nicolas Lopez", "Sean Cullen",
    "So-yeon", "Jorge Garcia", "Kentaro Ito", "Shashikala", "Shin Mina",
    "Michael O'Neill",
]

# Spellings chosen by hand, where the counts were close or the most frequent
# spelling looked wrong. All other names use their most frequent spelling.
PREFERRED = [
    "Edin Hasanović", "Kevin Macdonald", "LaKeith Stanfield", "Kirk DeMicco",
    "Norm Macdonald", "Adam DeVine", "Shauna Macdonald", "Dalal Abdel Aziz",
    "Vetrimaaran", "Felix van Groeningen", "Fernando Frías de la Parra",
    "Roman Polanski", "Moisés Arias", "Dragoș Bucur", "Şebnem Sönmez",
    "Sofia Black-D'Elia", "Seyi Law", "Rakeen Sa'ad", "Kimberly Hébert Gregory",
    "Kokoy De Santos", "V. K. Naresh", "Go Ara", "PJ Boudousqué",
    "Hsia Ching-ting", "Ahmed El Sakka", "Shen Hai-jung", "Tony Leung Chiu-wai",
    "Tony Leung Ka-fai", "Zhang Jingchu", "Liu Kai-chi", "LisaGay Hamilton",
    "Lan Wei-hua", "Nam Da-reum", "Nour Al Ghandour", "María Fernanda Yepes",
    "Maisa Silva",
]

log = []  # one entry per edit


def edit(df, show_id, column, new, change):
    """Change one cell and record it, but only if the value is different."""
    old = df.at[show_id, column]
    if old != new:
        df.at[show_id, column] = new
        log.append((show_id, column, old or "(blank)", new or "(blank)", change))


def split_list(text):
    """Turn "A, B, C" into ["A", "B", "C"], ignoring empty items."""
    return [item.strip() for item in text.split(",") if item.strip()]


def name_key(name):
    """Reduce a name to plain letters: "Skarsgård" and "Skarsgard" match."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", plain.lower())


def count_accents(name):
    return sum(unicodedata.combining(ch) > 0 for ch in unicodedata.normalize("NFKD", name))


def remove_duplicates(df):
    same = ["type", "director", "release_year", "duration"]
    for remove, keep in DUPLICATES.items():
        if not (df.loc[remove, same] == df.loc[keep, same]).all():
            raise ValueError(f"{remove} and {keep} do not match")
        log.append((remove, "(whole row)", df.at[remove, "title"],
                    f"Row removed. Kept {keep}: {df.at[keep, 'title']}", "C01"))
    return df.drop(index=list(DUPLICATES))


def fix_misplaced_values(df):
    # A spreadsheet turned the film title "October 1" into a date.
    edit(df, "s5964", "title", "October 1", "C02")
    # Three rows have the running time in the rating column.
    for show_id in df.index[df["rating"].str.fullmatch(r"\d+ min")]:
        edit(df, show_id, "duration", df.at[show_id, "rating"], "C03")
        edit(df, show_id, "rating", "", "C03")


def fix_spacing_and_commas(df):
    for show_id in df.index:
        edit(df, show_id, "date_added", df.at[show_id, "date_added"].strip(), "C04")
        for column in ["title", "cast", "description"]:
            text = re.sub("[\u200b-\u200f\ufeff]", "", df.at[show_id, column])  # invisible
            edit(df, show_id, column, re.sub(r"\s+", " ", text).strip(), "C05")
        edit(df, show_id, "country", ", ".join(split_list(df.at[show_id, "country"])), "C06")
        cast = re.sub(r", Jr\.(?=,|$)", " Jr.", df.at[show_id, "cast"])
        edit(df, show_id, "cast", cast, "C07")


def unify_names(df, column):
    spellings = defaultdict(Counter)
    for text in df[column]:
        for name in split_list(text):
            if name_key(name):
                spellings[name_key(name)][name] += 1

    keep_apart = {name_key(name) for name in KEEP_APART}
    preferred = {name_key(name): name for name in PREFERRED}
    replace = {}
    for key, counts in spellings.items():
        if len(counts) > 1 and key not in keep_apart:
            best = preferred.get(key) or max(
                counts, key=lambda name: (counts[name], count_accents(name)))
            replace.update({name: best for name in counts if name != best})

    for show_id in df.index:
        names = split_list(df.at[show_id, column])
        changed = [name for name in names if name in replace]
        if changed:
            # dict.fromkeys drops a name that now appears twice in the cell
            df.at[show_id, column] = ", ".join(
                dict.fromkeys(replace.get(name, name) for name in names))
            log.extend((show_id, column, name, replace[name], "C08") for name in changed)


def fill_gaps(df):
    for show_id in df.index[df["rating"] == "UR"]:
        edit(df, show_id, "rating", "NR", "C09")
    for column in ["director", "cast", "country", "rating"]:
        for show_id in df.index[df[column] == ""]:
            edit(df, show_id, column, "Unknown", "C10")


def convert_types(df):
    # C11: text dates to yyyy-mm-dd. The 10 missing dates stay blank.
    dates = pd.to_datetime(df["date_added"].replace("", None), format="%B %d, %Y")
    df["date_added"] = dates.dt.strftime("%Y-%m-%d")
    # C12: "90 min" or "2 Seasons" becomes a number and a unit.
    parts = df["duration"].str.extract(r"^(\d+) (min|Season)s?$")
    position = df.columns.get_loc("duration")
    df = df.drop(columns="duration")
    df.insert(position, "duration_value", parts[0].astype(int))
    df.insert(position + 1, "duration_unit",
              parts[1].map({"min": "minutes", "Season": "seasons"}))
    return df


def main():
    raw = pd.read_csv(DATA / "netflix_titles_raw.csv", dtype=str, keep_default_na=False)
    df = remove_duplicates(raw.set_index("show_id"))
    fix_misplaced_values(df)
    fix_spacing_and_commas(df)
    unify_names(df, "director")
    unify_names(df, "cast")
    fill_gaps(df)
    df = convert_types(df).reset_index()

    # utf-8-sig lets Excel show accented names correctly
    df.to_csv(DATA / "netflix_titles_clean.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(log, columns=["show_id", "column", "before", "after", "change"]).to_csv(
        DATA / "cell_log.csv", index=False, encoding="utf-8-sig")

    print(f"Raw:   {raw.shape[0]:,} rows, {raw.shape[1]} columns")
    print(f"Clean: {df.shape[0]:,} rows, {df.shape[1]} columns")
    for change, count in sorted(Counter(entry[4] for entry in log).items()):
        print(f"  {change}: {count:,} edits")


if __name__ == "__main__":
    main()
