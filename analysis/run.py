"""Local pipeline. Default output and custom output stay separate."""

from pathlib import Path
import pandas as pd, sqlite3, json, sys, os

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)


def read(p):
    d = pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    cols = Path("data/template.csv").read_text().strip().split(",")
    if list(d.columns) != cols or d.empty:
        raise ValueError("Use the exact template columns and at least one row")

    def check(mask, msg):
        if mask.any():
            raise ValueError(f"{msg} (CSV row {int(mask[mask].index[0])+2})")

    for col in cols[:7]:
        d[col] = d[col].str.strip()
        check(
            d[col].eq("") | d[col].str.contains(r"^[=+@-]|[\x00-\x1f]"),
            "Invalid " + col,
        )
    for col in ["date", "expiry"]:
        d[col] = pd.to_datetime(d[col], format="%Y-%m-%d", errors="raise")
    for col in cols[7:]:
        check(~d[col].str.fullmatch(r"\d{1,9}(?:\.\d{1,2})?"), "Invalid " + col)
        d[col] = pd.to_numeric(d[col])
        if col not in ["cost", "price", "discount_pct"]:
            check(d[col] % 1 != 0, "Expected whole units in " + col)
            d[col] = d[col].astype("int64")
    check(
        (d.discounted > d.sold)
        | (d.discount_pct > 100)
        | ((d.discounted > 0) != (d.discount_pct > 0)),
        "Invalid discount",
    )
    check(
        d.opening + d.received != d.sold + d.expired + d.damaged + d.closing,
        "Stock does not balance",
    )
    check((d.expiry < d.date) & (d.sold > 0), "Sales after expiry")
    check((d.expiry > d.date) & (d.expired > 0), "Expiry before printed date")
    check(
        (d.supplier == "None") & (d.received + d.opening > 0),
        "None is reserved for empty rows",
    )
    check(
        d.groupby("product").category.transform("nunique") > 1,
        "Multiple categories for a product",
    )
    keys = ["store", "product", "batch"]
    check(d.duplicated(keys + ["date"]), "Duplicate batch day")
    d = d.sort_values(keys + ["date"])
    g = d.groupby(keys)
    for k in ["supplier", "expiry", "cost"]:
        check(g[k].transform("nunique") > 1, "Inconsistent batch " + k)
    check(
        g.closing.shift().fillna(0).ne(d.opening) & d.date.ne(d.date.min()),
        "Opening does not match previous close",
    )
    check(
        (d.closing > 0)
        & (d.date != d.date.max())
        & (g.date.shift(-1) - d.date).dt.days.ne(1),
        "Missing next day for remaining stock",
    )
    d["days_left"] = (d.expiry - d.date.max()).dt.days
    for col in ["date", "expiry"]:
        d[col] = d[col].dt.strftime("%Y-%m-%d")
    return d.rename(columns={"date": "day"})


def build(src=None):
    d = read(src or "data/sample.csv")
    base = Path("private" if src else ".")
    out = base / "output"
    out.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(":memory:")
    db.executescript(Path("sql/schema.sql").read_text())
    d.to_sql("inventory", db, index=False, if_exists="append")
    db.executescript(Path("sql/core.sql").read_text())
    tables = {}
    for k in [
        "daily",
        "alerts",
        "replenishment",
        "suppliers",
        "product_summary",
        "branches",
    ]:
        df = pd.read_sql_query("SELECT * FROM " + k + " ORDER BY 1,2,3", db)
        tables[k] = json.loads(df.to_json(orient="records"))
        df.to_csv(out / (k + ".csv"), index=False)
    t = pd.DataFrame(tables["daily"])
    final = d.loc[d.day == d.day.max(), "closing"].sum()
    assert t.supply.sum() == t.sold.sum() + t.wasted.sum() + final
    assert abs(t.loss.sum() - ((d.expired + d.damaged) * d.cost).sum()) < 0.01
    assert sum(x["closing"] for x in tables["alerts"]) == final
    d.to_csv(out / "clean.csv", index=False)
    tables["label"] = "Custom CSV" if src else "Simulated supermarket"
    with (out / "answers.txt").open("w", encoding="utf8") as file:
        for q in Path("sql/questions.sql").read_text().split(";"):
            if q.strip():
                print(
                    q.strip().splitlines()[0],
                    pd.read_sql_query(q, db).head(20).to_string(index=False),
                    sep="\n",
                    file=file,
                )
    with sqlite3.connect(out / "analysis.sqlite") as obj:
        db.backup(obj)
    db.close()
    # Keep one offline dashboard. Replace just its embedded JSON on refresh.
    page = Path("index.html").read_text(encoding="utf8")
    marker = '<script id="records" type="application/json">'
    start = page.index(marker) + len(marker)
    end = page.index("</script>", start)
    data = json.dumps(tables, separators=(",", ":")).replace("<", r"\u003c")
    (base / "index.html").write_text(page[:start] + data + page[end:], encoding="utf8")
    from build_powerbi import generate

    generate(base)
    print(
        t.groupby("store")[
            ["supply", "sold", "wasted", "loss", "revenue", "contribution"]
        ]
        .sum()
        .to_string()
    )
    print("Balances verified. Open", base / "index.html")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else None)
