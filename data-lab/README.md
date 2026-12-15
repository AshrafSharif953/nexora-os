# data-lab/ — the data workbench

**Status: shipped in 0.6.0 as NEXORA Data Lab** (`nexora-datalab`, desktop entry
"مختبر البيانات").

It opens what people actually have: CSV and TSV (any delimiter, UTF-8 or the CP1256
code page that older Arabic spreadsheets export), JSON, SQLite, and Excel when
`python3-openpyxl` is installed, which it is in the image.

What it does with the file:

- **البيانات** — the rows, right to left, with the header the file gave them.
- **الإحصاء** — every column typed as numeric, date or text, with count, missing,
  distinct, and for numbers the sum, mean, median, standard deviation, min and max.
  Arabic-Indic digits (١٢٠) and the Arabic decimal and thousands separators (٫ ٬) are
  read as the numbers they are, and a cell that says "غير متوفر" counts as missing
  instead of as zero.
- **تجميع** — group by any column and sum, average, count, min, max or median another.
- **SQL** — one read-only statement over the loaded table, which is called `data`.
  SQLite's authorizer refuses anything that would write.
- **رسم بياني** — bar, line or pie, drawn with cairo and shaped with Pango so Arabic
  labels are connected and read correctly, exported to PNG, SVG or PDF. Bars run right
  to left, because a chart that grows left to right under Arabic labels reads backwards.

The same code runs headless, which is what the tests and the CI evidence use:

    nexora-datalab --stats sales.csv
    nexora-datalab --group المدينة --agg sum --value الكمية sales.csv
    nexora-datalab --query "SELECT المدينة, SUM(الكمية) FROM data GROUP BY المدينة" sales.csv
    nexora-datalab --chart bar --x المدينة --y الكمية --out chart.png sales.csv

`tests/test-datalab.py` has 50 checks: number parsing, CP1256 decoding, delimiter
sniffing, column kinds, statistics, missing values, grouping, SQL agreement with
Python, SQL refusing writes, and all three chart formats.

**Not here:** pandas, numpy and matplotlib. The ISO has to stay under the 2 GiB
release limit, so the Python data stack is a one-click install from the store's
"حزمة تحليل البيانات" instead of 400 MB inside the image.
