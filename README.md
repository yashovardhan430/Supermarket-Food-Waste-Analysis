# FreshTrack | Supermarket waste and expiry analysis

Spinach had the most discarded units in this three-store simulation. Cut fruit cost the most at ₹45,715. I would test smaller cut fruit deliveries and track how often shelves end the day empty.

**Open index.html** in a browser to explore waste, expiring batches, ordering, suppliers and savings. Choose a store or category to filter the dashboard. For GitHub Pages, publish the main branch from /(root).

| Folder | Contents |
|---|---|
| data | Sample inventory and blank CSV template |
| analysis | Python pipeline, notebook, Excel calculator and business report |
| sql | Table definition, analysis views, PostgreSQL loader and 20 business questions |
| powerbi | Six-page Power BI project and its data model |

## Refresh

On Windows with Python 3.12 installed, double-click Run_Project.bat. First use requires internet to install pandas. Or run from the project root:

    python -m pip install -r analysis/requirements.txt
    python analysis/run.py

The offline pipeline uses SQLite and generates output/ with CSVs, SQL results and the notebook database. It also refreshes index.html and the Power BI source. Keep index.html in place and save any Power BI edits separately before rebuilding.

For PostgreSQL, run the Python refresh first. In a fresh database with psql available, run:

    psql -U postgres -d YOUR_DATABASE -f sql/load_postgres.sql

Open powerbi/FreshTrack.pbip in Power BI Desktop with project and enhanced report support enabled. Keep its two companion directories together. Click Refresh to load the embedded data. Excel and the PDF are sample snapshots. Change the yellow cells on Excel's Pilot sheet to test assumptions.

## Personal data

Copy data/template.csv to private/inventory.csv and fill it using the sample format. Run the Windows launcher or use python analysis/run.py private/inventory.csv. Results go to private/ including a separate index.html. Keep private files off GitHub.

Use a row per store, product, batch and day. Opening plus receipts must equal sales, expiry, damage and closing combined. Discounted units are included in sold units. Carry positive closing stock to the next day. Dates use YYYY-MM-DD. Costs and prices are INR per unit.

## Assumptions

All store transactions are simulated. Bakery demand uses weekday patterns derived from [French bakery daily sales](https://www.kaggle.com/datasets/matthieugimbert/french-bakery-daily-sales). The sample covers 28 September to 20 December 2026. Expiry alerts use the final inventory date. Waste cost uses purchase price. Order suggestions compare two days of average sales against current stock. Check shelf life and pending deliveries before ordering. The calculator estimates potential savings.
