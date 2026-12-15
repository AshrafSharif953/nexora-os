#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Headless test for NEXORA Data Lab.

It loads the real application module and exercises the parts that decide whether a
number in an Arabic spreadsheet is a number: decoding, Arabic-Indic digits, column
kinds, statistics, grouping, SQL and chart rendering. No window is opened.

    python3 tests/test-datalab.py
"""
import importlib.util
import io
import os
import sqlite3
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
APP = os.path.join(ROOT, "data-lab", "nexora-datalab.py")
SALES = os.path.join(ROOT, "data-lab", "samples", "مبيعات.csv")

failures = []


def check(name, condition, detail=""):
    if condition:
        print("ok:   %s" % name)
    else:
        print("FAIL: %s %s" % (name, detail))
        failures.append(name)


def load_module():
    spec = importlib.util.spec_from_file_location("nexora_datalab", APP)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lab = load_module()

# ---- numbers written the way Arabic spreadsheets write them
check("Arabic-Indic digits parse", lab.parse_number("١٢٠") == 120.0, lab.parse_number("١٢٠"))
check("Arabic decimal separator parses", lab.parse_number("١٢٣٤٫٥") == 1234.5,
      lab.parse_number("١٢٣٤٫٥"))
check("Arabic thousands separator parses", lab.parse_number("١٬٢٣٤") == 1234.0,
      lab.parse_number("١٬٢٣٤"))
check("accounting parentheses are negative", lab.parse_number("(1,200)") == -1200.0)
check("a word is not a number", lab.parse_number("قمح") is None)
check("a missing token is not a number", lab.parse_number("غير متوفر") is None)
check("percent sign does not break a number", lab.parse_number("٪٤٥") == 45.0,
      lab.parse_number("٪٤٥"))

# ---- decoding: a legacy Arabic file is CP1256, not UTF-8
text, encoding = lab.decode("المدينة,السعر\nالقاهرة,3500\n".encode("cp1256"))
check("cp1256 decodes to Arabic", "القاهرة" in text, encoding)
check("utf-8 wins when it is valid", lab.decode("مبيعات".encode("utf-8"))[1] in ("utf-8", "utf-8-sig"))

# ---- reading the shipped sample
dataset = lab.load_any(SALES)
check("sample loads", dataset.n_rows == 12 and dataset.n_cols == 5,
      "%d x %d" % (dataset.n_rows, dataset.n_cols))
check("sample header is Arabic", dataset.header[0] == "المدينة", dataset.header)
check("sample is recognised as UTF-8", dataset.encoding.startswith("utf-8"), dataset.encoding)

# ---- a CP1256 file on disk, and a semicolon file, both read correctly
tmp = tempfile.mkdtemp(prefix="nexora-datalab-test-")
legacy = os.path.join(tmp, "قديم.csv")
with open(legacy, "wb") as handle:
    handle.write("المدينة;الكمية\nالقاهرة;120\nأسيوط;80\n".encode("cp1256"))
legacy_set = lab.load_any(legacy)
check("cp1256 file reads Arabic", legacy_set.header == ["المدينة", "الكمية"], legacy_set.header)
check("semicolon delimiter is detected", legacy_set.n_rows == 2, legacy_set.n_rows)
check("a CP1256 file keeps its numbers", lab.parse_number(legacy_set.rows[0][1]) == 120.0,
      legacy_set.rows[0][1])

# ---- JSON and SQLite
json_path = os.path.join(tmp, "rows.json")
io.open(json_path, "w", encoding="utf-8").write(
    u'[{"المدينة": "القاهرة", "الكمية": 10}, {"المدينة": "أسيوط", "الكمية": 5}]')
json_set = lab.load_any(json_path)
check("JSON list of objects loads", json_set.n_rows == 2 and json_set.header == ["المدينة", "الكمية"],
      json_set.header)

db_path = os.path.join(tmp, "data.db")
conn = sqlite3.connect(db_path)
conn.execute("CREATE TABLE sales (city TEXT, amount INTEGER)")
conn.executemany("INSERT INTO sales VALUES (?, ?)", [("القاهرة", 10), ("أسيوط", 5)])
conn.commit()
conn.close()
db_set = lab.load_any(db_path)
check("SQLite table loads", db_set.n_rows == 2 and db_set.header == ["city", "amount"],
      db_set.header)

# ---- column kinds and statistics
stats = {item["column"]: item for item in lab.dataset_stats(dataset)}
check("text column is text", stats["المدينة"]["kind"] == "text", stats["المدينة"]["kind"])
check("quantity is numeric", stats["الكمية"]["kind"] == "numeric", stats["الكمية"]["kind"])
check("date column is a date", stats["التاريخ"]["kind"] == "date", stats["التاريخ"]["kind"])
check("quantity sum is right", stats["الكمية"]["sum"] == 1700.0, stats["الكمية"]["sum"])
check("quantity mean is right", abs(stats["الكمية"]["mean"] - 141.6667) < 0.01,
      stats["الكمية"]["mean"])
check("quantity median is right", stats["الكمية"]["median"] == 140.0, stats["الكمية"]["median"])
check("no missing values in the sample", stats["الكمية"]["missing"] == 0)
check("top city is Cairo", stats["المدينة"]["top"][0] == ("القاهرة", 4), stats["المدينة"]["top"][:1])

# ---- missing values are counted, not guessed
missing_path = os.path.join(tmp, "missing.csv")
io.open(missing_path, "w", encoding="utf-8").write(u"المدينة,الكمية\nالقاهرة,10\nأسيوط,\nسوهاج,غير متوفر\n")
missing_set = lab.load_any(missing_path)
missing_stats = {item["column"]: item for item in lab.dataset_stats(missing_set)}
check("missing cells are counted", missing_stats["الكمية"]["missing"] == 2,
      missing_stats["الكمية"]["missing"])
check("missing cells are not zero", missing_stats["الكمية"]["sum"] == 10.0,
      missing_stats["الكمية"]["sum"])

# ---- grouping
grouped = dict(lab.group_by(dataset, dataset.column_index("المدينة"),
                            dataset.column_index("الكمية"), "sum"))
check("group sum for Cairo", grouped.get("القاهرة") == 550.0, grouped.get("القاهرة"))
check("group sum for Assiut", grouped.get("أسيوط") == 280.0, grouped.get("أسيوط"))
counts = dict(lab.group_by(dataset, dataset.column_index("المدينة"),
                           dataset.column_index("الكمية"), "count"))
check("group count for Cairo", counts.get("القاهرة") == 4.0, counts.get("القاهرة"))

# ---- SQL: reads agree with Python, writes are refused
header, rows = lab.run_sql(dataset, 'SELECT SUM("الكمية") FROM data')
check("SQL sum matches Python", float(rows[0][0]) == 1700.0, rows)
header, rows = lab.run_sql(dataset, 'SELECT "المدينة", COUNT(*) AS n FROM data GROUP BY "المدينة" ORDER BY n DESC')
check("SQL groups Arabic identifiers", rows and rows[0][0] == "القاهرة", rows[:1])
for bad in ('DELETE FROM data', 'DROP TABLE data', 'UPDATE data SET "الكمية" = 0',
            'SELECT 1; SELECT 2', 'INSERT INTO data VALUES (1,2,3,4,5)'):
    try:
        lab.run_sql(dataset, bad)
        check("SQL refuses %r" % bad, False)
    except lab.DataLabError:
        check("SQL refuses %r" % bad, True)

# ---- charts
bar = os.path.join(tmp, "bar.png")
lab.chart_from_dataset(dataset, "bar", "المدينة", "الكمية", bar)
check("bar chart is written", os.path.exists(bar) and os.path.getsize(bar) > 5000,
      os.path.getsize(bar) if os.path.exists(bar) else "missing")
pie = os.path.join(tmp, "pie.svg")
lab.chart_from_dataset(dataset, "pie", "المنتج", "السعر", pie)
check("pie chart writes SVG", os.path.exists(pie) and os.path.getsize(pie) > 2000)
line = os.path.join(tmp, "line.pdf")
lab.chart_from_dataset(dataset, "line", "التاريخ", "الكمية", line)
check("line chart writes PDF", os.path.exists(line) and os.path.getsize(line) > 2000)
try:
    lab.render_chart("bar", ["a"], [1.0], os.path.join(tmp, "x.png"), kind="bar")
except TypeError:
    check("render_chart keeps its signature", True)
except lab.DataLabError:
    check("render_chart keeps its signature", True)

# ---- the app's own self test
check("built-in self test passes", lab.self_test() == 0)

if failures:
    print("\ntest-datalab: %d FAILED" % len(failures))
    sys.exit(1)
print("\ntest-datalab: OK")
