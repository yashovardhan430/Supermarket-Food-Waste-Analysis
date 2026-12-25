# FreshTrack | Supermarket food waste and expiry analysis

**Which product should a supermarket order in smaller batches first?** Across three simulated stores, spinach had the most discarded units. Cut fruit cost more than twice as much to discard. FreshTrack uses batch-level inventory records to identify where a change in ordering could save money and how to check whether it hurts availability.

[Business report](analysis/Business_Report.pdf) · [SQL questions](sql/questions.sql) · [Analysis notebook](analysis/Analysis.ipynb) · [Sample data](data/sample.csv)

**Explore the dashboard** — Download and extract the repository, then open `index.html` in a browser. No installation is required to explore the sample. Filter by store or category and switch between Overview, Product losses, Expiry queue, Reorder review, Suppliers and Savings pilot.

## What the data shows

The sample contains **5,342 batch records** for 12 products across 3 stores over 84 days, from 28 September to 20 December 2026. All store transactions are simulated. Amounts are in Indian rupees.

| Units available | Units sold | Units wasted | Closing stock | Waste rate | Waste cost |
|---:|---:|---:|---:|---:|---:|
| 87,982 | 84,132 | 3,613 | 237 | 4.11% | ₹1,00,376 |

Of the 3,613 units discarded, 3,253 expired and 360 were damaged. The distinction matters because changing order quantities may reduce expiry while handling problems need a separate review.

| Product | Units discarded | Cost per unit | Waste cost | Share of total waste cost |
|---|---:|---:|---:|---:|
| Cut fruit | 1,115 | ₹41 | ₹45,715 | 45.5% |
| Spinach | 1,378 | ₹14 | ₹19,292 | 19.2% |

### Where to test a change

**Start with cut fruit at City Centre.** The store discarded 477 packs worth ₹19,557. It finished all 84 days with some cut fruit in stock. Hill View ended 2 days empty and Lake Road ended 4 days empty. That makes City Centre a reasonable place to test smaller deliveries.

For a two-week pilot, compare waste cost per 100 packs supplied, sales and days ending with zero stock against the previous two matching weeks. Track extra delivery costs. Check for midday stockouts separately because closing inventory cannot show everything that happened during the day.

### Why an expiry alert and a reorder can appear together

On 20 December, City Centre had **32 cut fruit packs** due to expire the next day. Their purchase cost was ₹1,312. The store averaged 30.14 sales per day over the last seven days.

- **Expiry queue** flags those 32 packs for review so staff can rotate the earliest-expiring stock first.
- **Reorder review** suggests 28 packs for two days of cover, calculated as `round(2 × 30.14 − 32)`.
- **Manager decision** depends on how many packs are likely to sell before expiry and when the next delivery arrives. The suggestion counts all stock on hand and does not place an order.

## Run the analysis

### Windows

Install Python 3.12, extract the project and double-click `Run_Project.bat`. The first run needs internet access to install pandas in a local virtual environment. The launcher opens the dashboard after the stock checks pass.

### Terminal

From the project root, run these commands in a Python environment.

```bash
python -m pip install -r analysis/requirements.txt
python analysis/run.py
```

The script validates the CSV, builds a SQLite database, runs 20 SQL queries and refreshes the HTML dashboard and Power BI project. No database server is required for this workflow.

A successful sample run ends with `Balances verified. Open index.html`. Check the stock balance against the first result in `output/answers.txt`.

```text
87,982 available = 84,132 sold + 3,613 wasted + 237 remaining
```

| File | What to inspect |
|---|---|
| [analysis/run.py](analysis/run.py) | Input checks, SQLite execution, stock reconciliation and exports |
| [sql/schema.sql](sql/schema.sql) | Inventory table and the key for each store, product, batch and date |
| [sql/core.sql](sql/core.sql) | Eight views for daily totals, expiry, rolling sales, ordering, suppliers and performance |
| [sql/questions.sql](sql/questions.sql) | Twenty analyses using common table expressions, rankings and rolling windows |
| `output/analysis.sqlite` | Local database used by the notebook |
| `output/answers.txt` | First 20 rows of each query result |
| `output/*.csv` | Clean data, daily totals, alerts, reorder suggestions and summary tables |

## Run the sample in MySQL

[FreshTrack_MySQL.sql](sql/FreshTrack_MySQL.sql) is a standalone script for MySQL 8.0 or later. It includes the sample records, eight views and twenty queries. It uses a separate database called `freshtrack_sample_2026`. The Python workflow continues to use SQLite.

Connect to a local MySQL server with permission to create a database. In the MySQL Command Line Client, replace the example path with the actual path to your downloaded script.

```sql
SOURCE C:/FreshTrack/sql/FreshTrack_MySQL.sql
USE freshtrack_sample_2026;

SELECT product,
       SUM(wasted) AS units_discarded,
       SUM(loss) AS waste_cost_inr
FROM daily
GROUP BY product
ORDER BY waste_cost_inr DESC
LIMIT 5;
```

The first row should be cut fruit with 1,115 discarded units and ₹45,715 in waste cost. Changes to a local CSV do not update this standalone sample.

## Explore the reports

- **Power BI** — Open [FreshTrack.pbip](powerbi/FreshTrack.pbip) in Power BI Desktop. Keep the Report and SemanticModel folders beside it. Select **Refresh**. Save edits separately before rerunning Python because the script rebuilds the project.
- **Excel** — Open [FreshTrack.xlsx](analysis/FreshTrack.xlsx) and change the yellow cells on the Pilot sheet to compare possible savings with the cost of the trial.
- **Jupyter** — Open [Analysis.ipynb](analysis/Analysis.ipynb) after the sample run to check the balance and inspect the SQLite results.

The Excel workbook and PDF are sample snapshots. Savings are estimates. No store has implemented the proposed pilot in this dataset.

## Use your own inventory

1. Create a folder named `private` in the project root. Copy [template.csv](data/template.csv) into it as `inventory.csv`.
2. Follow the column order in [sample.csv](data/sample.csv). Use one row per store, product, batch and date. Enter dates as `YYYY-MM-DD` and unit prices in INR.
3. Check that `opening + received = sold + expired + damaged + closing`. Include discounted units in sales and carry positive closing stock forward.
4. Run `python analysis/run.py private/inventory.csv`. On Windows, the launcher automatically uses this file when present.
5. Open `private/index.html`. Keep the entire private folder off GitHub because the dashboard embeds the data.

## Metric definitions and data source

- **Available units** include opening stock on the first day plus receipts during the period. Counting every day's opening stock would double-count inventory.
- **Waste rate** divides expired and damaged units by available units.
- **Waste cost** values discarded units at purchase cost. It excludes missed revenue and operating expenses.
- **Expiry exposure** values remaining stock at purchase cost as of the final date in the input. It represents inventory at risk.

The simulated bakery demand uses weekday patterns derived from [French bakery daily sales on Kaggle](https://www.kaggle.com/datasets/matthieugimbert/french-bakery-daily-sales). The store names, inventory movements and loss figures belong to this simulation.
