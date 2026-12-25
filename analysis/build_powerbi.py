from pathlib import Path
import base64, hashlib, zlib, json


def generate(base_dir):
    base = "https://developer.microsoft.com/json-schemas/fabric/item/"

    def write(p, schema, **kw):
        p = (base_dir / "powerbi") / p
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(
            json.dumps(
                {
                    "$schema": (
                        base.replace("item/", "pbip/")
                        if schema.startswith("pbip")
                        else base
                    )
                    + schema
                    + "/schema.json",
                    **kw,
                },
                indent=2,
            ),
            encoding="utf8",
        )

    def uid(s):
        return hashlib.sha256(s.encode()).hexdigest()[:20]

    rep = "FreshTrack.Report/"
    sem = "FreshTrack.SemanticModel/"
    write(
        "FreshTrack.pbip",
        "pbipProperties/1.0.0",
        version="1.0",
        artifacts=[{"report": {"path": rep[:-1]}}],
        settings={"enableAutoRecovery": True},
    )
    write(
        rep + "definition.pbir",
        "report/definitionProperties/2.0.0",
        version="4.0",
        datasetReference={"byPath": {"path": "../" + sem[:-1]}},
    )
    write(
        sem + "definition.pbism",
        "semanticModel/definitionProperties/1.0.0",
        version="1.0",
        settings={},
    )
    root = rep + "definition/"
    write(
        root + "version.json",
        "report/definition/versionMetadata/1.0.0",
        version="2.0.0",
    )
    write(
        root + "report.json",
        "report/definition/report/2.1.0",
        themeCollection={
            "baseTheme": {
                "name": "CY24SU10",
                "reportVersionAtImport": "5.59",
                "type": "SharedResources",
            }
        },
    )
    tables = []

    def model(name, file, text, measures):
        raw = (base_dir / "output" / (file + ".csv")).read_bytes()
        keys = raw.decode().splitlines()[0].split(",")
        data = base64.b64encode(zlib.compress(raw)[2:-4]).decode()
        types = {
            k: (
                "string"
                if k in text
                else (
                    "double"
                    if k
                    in [
                        "loss",
                        "revenue",
                        "markdown",
                        "stock_cost",
                        "contribution",
                        "exposure",
                        "mean_sales",
                        "suggested",
                        "prior_share",
                    ]
                    else "int64"
                )
            )
            for k in keys
        }
        casts = ", ".join(
            '{"'
            + k
            + '", '
            + {"string": "type text", "int64": "Int64.Type", "double": "type number"}[v]
            + "}"
            for k, v in types.items()
        )
        expr = (
            'let Raw = Csv.Document(Binary.Decompress(Binary.FromText("'
            + data
            + '", BinaryEncoding.Base64), Compression.Deflate),[Delimiter=",", Encoding=65001]), Headers = Table.PromoteHeaders(Raw), Typed = Table.TransformColumnTypes(Headers, {'
            + casts
            + '}, "en-US") in Typed'
        )
        tables.append(
            dict(
                name=name,
                columns=[
                    dict(name=k, dataType=v, sourceColumn=k, summarizeBy="none")
                    for k, v in types.items()
                ],
                partitions=[
                    dict(
                        name=name, mode="import", source=dict(type="m", expression=expr)
                    )
                ],
                measures=[
                    dict(
                        name=k,
                        expression=v,
                        formatString=(
                            "0.00%"
                            if "%" in k
                            else "#,##0.00" if "INR" in k else "#,##0"
                        ),
                    )
                    for k, v in measures.items()
                ],
            )
        )

    model(
        "Sales",
        "daily",
        ["day", "store", "product", "category"],
        {
            "Units sold": "SUM(Sales[sold])",
            "Net sales INR": "SUM(Sales[revenue])",
            "Waste cost INR": "SUM(Sales[loss])",
        },
    )
    model(
        "Products",
        "product_summary",
        ["product", "category", "abc"],
        {
            "Units wasted": "SUM(Products[wasted])",
            "Waste %": "DIVIDE([Units wasted],SUM(Products[supply]))",
            "Contribution INR": "SUM(Products[contribution])",
        },
    )
    model(
        "Expiry",
        "alerts",
        ["store", "product", "batch", "category", "supplier", "expiry", "priority"],
        {
            "Stock units": "SUM(Expiry[closing])",
            "Stock value INR": "SUM(Expiry[exposure])",
        },
    )
    model(
        "Purchasing",
        "replenishment",
        ["product", "category", "store", "last_seen"],
        {
            "Available units": "SUM(Purchasing[on_hand])",
            "Suggested units": "SUM(Purchasing[suggested])",
        },
    )
    model(
        "Vendors",
        "suppliers",
        ["store", "supplier", "category"],
        {
            "Supply units": "SUM(Vendors[supply])",
            "Vendor waste %": "DIVIDE(SUM(Vendors[wasted]),[Supply units])",
        },
    )
    model(
        "Stores",
        "branches",
        ["store"],
        {
            "Store sales INR": "SUM(Stores[revenue])",
            "Empty close %": "DIVIDE(SUM(Stores[empty_days]),SUM(Stores[observed_days]))",
            "Store losses INR": "SUM(Stores[loss])",
        },
    )
    (base_dir / "powerbi" / sem / "model.bim").write_text(
        json.dumps(
            dict(
                name="FreshTrack",
                compatibilityLevel=1600,
                model=dict(culture="en-US", tables=tables),
            ),
            indent=2,
        )
    )
    pages = []
    for t, (name, axis, detail) in zip(
        tables,
        [
            ("Sales and waste", "day", ["store"]),
            ("Product review", "category", ["product", "abc"]),
            ("Expiry queue", "priority", ["store", "product", "batch", "expiry"]),
            ("Order review", "store", ["product"]),
            ("Suppliers", "supplier", ["category"]),
            ("Store comparison", "store", []),
        ],
    ):
        pn = uid(name)
        pages.append(pn)
        path = root + "pages/" + pn + "/"
        write(
            path + "page.json",
            "report/definition/page/1.4.0",
            name=pn,
            displayName=name,
            displayOption="FitToPage",
            height=720,
            width=1280,
        )
        ent = t["name"]
        ms = [m["name"] for m in t["measures"]]

        def proj(k):
            prop = "Measure" if k in ms else "Column"
            return {
                "field": {
                    prop: {"Expression": {"SourceRef": {"Entity": ent}}, "Property": k}
                },
                "queryRef": ent + "." + k,
            }

        def visual(v, x, y, w, h, roles):
            vid = uid(name + str(x) + str(y))
            write(
                path + "visuals/" + vid + "/visual.json",
                "report/definition/visualContainer/2.1.0",
                name=vid,
                position=dict(x=x, y=y, width=w, height=h, z=y + x, tabOrder=y + x),
                visual={
                    "visualType": v,
                    "query": {
                        "queryState": {
                            r: {"projections": [proj(k) for k in fields]}
                            for r, fields in roles.items()
                        }
                    },
                    "drillFilterOtherVisuals": True,
                },
            )

        for j, k in enumerate(ms):
            w = 1240 // len(ms)
            visual("card", 20 + w * j, 15, w - 8, 115, {"Values": [k]})
        visual(
            "clusteredColumnChart",
            20,
            150,
            600,
            540,
            {"Category": [axis], "Y": [ms[1]]},
        )
        visual("tableEx", 640, 150, 620, 540, {"Values": [axis] + detail + ms})
    write(
        root + "pages/pages.json",
        "report/definition/pagesMetadata/1.0.0",
        pageOrder=pages,
        activePageName=pages[0],
    )
