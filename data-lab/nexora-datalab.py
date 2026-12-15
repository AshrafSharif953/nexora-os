#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NEXORA Data Lab - Arabic-first workbench for tabular data.

It opens what people actually have (CSV, TSV, JSON, SQLite, and Excel when openpyxl
is installed), reads Arabic text and Arabic-Indic digits, describes every column,
groups and aggregates, runs read-only SQL over the loaded table, and draws charts
whose labels are shaped Arabic rather than boxes.

Everything that does not need a window is importable and tested headless:

    nexora-datalab.py --self-test
    nexora-datalab.py --stats sales.csv
    nexora-datalab.py --group city --agg sum --value amount sales.csv
    nexora-datalab.py --query "SELECT city, SUM(amount) FROM data GROUP BY city" sales.csv
    nexora-datalab.py --chart bar --x city --y amount --out chart.png sales.csv

The graphical window is the same code with a GTK front end on top of it.
"""
import argparse
import csv
import io
import json
import os
import re
import sqlite3
import statistics
import sys
import tempfile
import unicodedata

MISSING_TOKENS = {
    "", "-", "--", "—", "–", "?", "NA", "N/A", "n/a", "null", "NULL", "None",
    "NaN", "nan", "غير متوفر", "غير معروف", "لا يوجد",
}

ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
EXTENDED_ARABIC_INDIC = "۰۱۲۳۴۵۶۷۸۹"
_TO_ASCII_DIGITS = str.maketrans(
    ARABIC_INDIC + EXTENDED_ARABIC_INDIC,
    "0123456789" * 2,
)
_NUMBER_JUNK = str.maketrans({
    "٫": ".",   # Arabic decimal separator
    "٬": "",    # Arabic thousands separator
    ",": "",
    "\u00a0": "",
    " ": "",
    "٪": "",
    "%": "",
})

_DATE_PATTERNS = (
    re.compile(r"^\d{4}-\d{1,2}-\d{1,2}$"),
    re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$"),
    re.compile(r"^\d{1,2}-\d{1,2}-\d{4}$"),
)


class DataLabError(Exception):
    """Something the person can act on: an unreadable file, a bad query."""


# ---------------------------------------------------------------- values

def clean_text(value):
    """Trim, drop a byte-order mark and normalise the presentation forms that
    spreadsheet exports put in Arabic cells."""
    if value is None:
        return ""
    text = str(value).replace("\ufeff", "")
    text = unicodedata.normalize("NFC", text)
    return text.strip()


def is_missing(value):
    return clean_text(value) in MISSING_TOKENS


def parse_number(value):
    """A number from a cell, or None. Arabic-Indic digits and the Arabic decimal
    and thousands separators are read the same as ASCII ones, because a file
    exported from an Arabic spreadsheet uses them."""
    text = clean_text(value)
    if text in MISSING_TOKENS:
        return None
    text = text.translate(_TO_ASCII_DIGITS)
    negative = text.startswith("(") and text.endswith(")")     # (1,200) = -1200
    if negative:
        text = text[1:-1]
    text = text.replace("−", "-").translate(_NUMBER_JUNK)
    if not re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", text):
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    return -number if negative else number


def looks_like_date(value):
    text = clean_text(value)
    return any(pattern.match(text) for pattern in _DATE_PATTERNS)


# ---------------------------------------------------------------- reading

def decode(raw):
    """Bytes to text. UTF-8 first, then the Arabic Windows code page that older
    Arabic spreadsheets still export, then Latin-1 so nothing is ever lost."""
    for encoding in ("utf-8-sig", "utf-8", "cp1256", "iso-8859-6", "cp1252"):
        try:
            return raw.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace"), "latin-1"


def sniff_delimiter(sample):
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        counts = {d: sample.count(d) for d in (",", ";", "\t", "|")}
        best = max(counts, key=counts.get)
        return best if counts[best] else ","


class Dataset(object):
    """A header and rows of text cells, plus where they came from."""

    def __init__(self, name, header, rows, source="", encoding=""):
        self.name = name or "data"
        self.header = [clean_text(h) or ("عمود %d" % (i + 1)) for i, h in enumerate(header)]
        width = len(self.header)
        self.rows = [list(row) + [""] * (width - len(row)) for row in rows]
        self.rows = [row[:width] for row in self.rows]
        self.source = source
        self.encoding = encoding

    @property
    def n_rows(self):
        return len(self.rows)

    @property
    def n_cols(self):
        return len(self.header)

    def column(self, index):
        return [row[index] for row in self.rows]

    def column_index(self, name):
        """Column by header name, or by its 1-based position when the name is a
        number, which is what a person typing a column into the CLI means."""
        if isinstance(name, int):
            return name
        name = clean_text(name)
        if name in self.header:
            return self.header.index(name)
        if name.isdigit() and 1 <= int(name) <= self.n_cols:
            return int(name) - 1
        raise DataLabError("لا يوجد عمود اسمه %r. الأعمدة: %s"
                           % (name, "، ".join(self.header)))


def load_csv(path, delimiter=None, encoding=None):
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        raise DataLabError("لا يمكن قراءة الملف: %s" % exc)
    text, used = decode(raw)
    if encoding:
        try:
            text, used = raw.decode(encoding), encoding
        except (UnicodeDecodeError, LookupError):
            raise DataLabError("الترميز %s لا يصلح لهذا الملف" % encoding)
    sample = text[:8192]
    sep = delimiter or sniff_delimiter(sample)
    rows = list(csv.reader(io.StringIO(text), delimiter=sep))
    rows = [row for row in rows if any(clean_text(cell) for cell in row)]
    if not rows:
        raise DataLabError("الملف فارغ")
    header, body = rows[0], rows[1:]
    return Dataset(os.path.basename(path), header, body, source=path, encoding=used)


def load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, ValueError) as exc:
        raise DataLabError("لا يمكن قراءة JSON: %s" % exc)
    if isinstance(payload, dict):
        for key in ("rows", "data", "records", "items"):
            if isinstance(payload.get(key), list):
                payload = payload[key]
                break
    if not isinstance(payload, list) or not payload:
        raise DataLabError("JSON لازم يكون قائمة صفوف أو كائن فيه rows")
    if isinstance(payload[0], dict):
        header = []
        for record in payload:
            for key in record:
                if key not in header:
                    header.append(key)
        rows = [[record.get(key, "") for key in header] for record in payload]
    else:
        header = ["عمود %d" % (i + 1) for i in range(len(payload[0]))]
        rows = payload
    return Dataset(os.path.basename(path), header, rows, source=path, encoding="utf-8")


def load_sqlite(path, table=None):
    try:
        conn = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    except sqlite3.Error as exc:
        raise DataLabError("لا يمكن فتح قاعدة البيانات: %s" % exc)
    try:
        names = [row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table','view') ORDER BY name")]
        if not names:
            raise DataLabError("لا توجد جداول في قاعدة البيانات")
        table = table or names[0]
        if table not in names:
            raise DataLabError("لا يوجد جدول %r. الجداول: %s" % (table, "، ".join(names)))
        cursor = conn.execute('SELECT * FROM "%s"' % table.replace('"', '""'))
        header = [description[0] for description in cursor.description]
        rows = [[("" if value is None else value) for value in row] for row in cursor]
    finally:
        conn.close()
    return Dataset(os.path.basename(path), header, rows, source=path, encoding="sqlite")


def load_xlsx(path, sheet=None):
    try:
        import openpyxl
    except ImportError:
        raise DataLabError("قراءة Excel تحتاج python3-openpyxl: apt install python3-openpyxl")
    try:
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as exc:                      # openpyxl raises many types
        raise DataLabError("لا يمكن قراءة ملف Excel: %s" % exc)
    try:
        sheet = sheet or book.sheetnames[0]
        if sheet not in book.sheetnames:
            raise DataLabError("لا يوجد ورقة %r. الأوراق: %s" % (sheet, "، ".join(book.sheetnames)))
        rows = [[("" if cell is None else cell) for cell in row]
                for row in book[sheet].iter_rows(values_only=True)]
    finally:
        book.close()
    rows = [row for row in rows if any(clean_text(cell) for cell in row)]
    if not rows:
        raise DataLabError("الورقة فارغة")
    return Dataset(os.path.basename(path), rows[0], rows[1:], source=path, encoding="xlsx")


def load_any(path, **kwargs):
    extension = os.path.splitext(path)[1].lower()
    if extension in (".xlsx", ".xlsm"):
        return load_xlsx(path, sheet=kwargs.get("sheet"))
    if extension in (".json",):
        return load_json(path)
    if extension in (".db", ".sqlite", ".sqlite3"):
        return load_sqlite(path, table=kwargs.get("table"))
    return load_csv(path, delimiter=kwargs.get("delimiter"), encoding=kwargs.get("encoding"))


# ---------------------------------------------------------------- describing

def column_kind(values):
    """numeric, date or text, decided by what most of the non-missing cells are."""
    present = [value for value in values if not is_missing(value)]
    if not present:
        return "empty"
    numbers = sum(1 for value in present if parse_number(value) is not None)
    if numbers >= max(1, int(len(present) * 0.8)):
        return "numeric"
    dates = sum(1 for value in present if looks_like_date(value))
    if dates >= max(1, int(len(present) * 0.8)):
        return "date"
    return "text"


def column_stats(dataset, index):
    values = dataset.column(index)
    kind = column_kind(values)
    present = [value for value in values if not is_missing(value)]
    stats = {
        "column": dataset.header[index],
        "index": index,
        "kind": kind,
        "count": len(values),
        "present": len(present),
        "missing": len(values) - len(present),
        "unique": len({clean_text(value) for value in present}),
    }
    if kind == "numeric":
        numbers = [parse_number(value) for value in present]
        numbers = [number for number in numbers if number is not None]
        if numbers:
            stats.update({
                "sum": sum(numbers),
                "mean": statistics.fmean(numbers),
                "median": statistics.median(numbers),
                "min": min(numbers),
                "max": max(numbers),
            })
            if len(numbers) > 1:
                stats["stdev"] = statistics.stdev(numbers)
            stats["negative"] = sum(1 for number in numbers if number < 0)
            stats["zero"] = sum(1 for number in numbers if number == 0)
    elif kind == "date":
        ordered = sorted(clean_text(value) for value in present)
        stats["first"] = ordered[0]
        stats["last"] = ordered[-1]
    else:
        counts = {}
        for value in present:
            text = clean_text(value)
            counts[text] = counts.get(text, 0) + 1
        top = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:5]
        stats["top"] = top
    return stats


def dataset_stats(dataset):
    return [column_stats(dataset, index) for index in range(dataset.n_cols)]


def _numeric_pairs(dataset, key_index, value_index):
    groups = {}
    for row in dataset.rows:
        key = clean_text(row[key_index]) or "(فارغ)"
        number = parse_number(row[value_index])
        groups.setdefault(key, [])
        if number is not None:
            groups[key].append(number)
    return groups


AGGREGATES = ("sum", "mean", "count", "min", "max", "median")


def group_by(dataset, key_index, value_index, agg="sum"):
    if agg not in AGGREGATES:
        raise DataLabError("التجميع لازم يكون واحد من: %s" % "، ".join(AGGREGATES))
    groups = _numeric_pairs(dataset, key_index, value_index)
    out = []
    for key, numbers in groups.items():
        if agg == "count":
            value = float(len(numbers))
        elif not numbers:
            value = None
        elif agg == "sum":
            value = sum(numbers)
        elif agg == "mean":
            value = statistics.fmean(numbers)
        elif agg == "median":
            value = statistics.median(numbers)
        elif agg == "min":
            value = min(numbers)
        else:
            value = max(numbers)
        out.append((key, value))
    out.sort(key=lambda item: (item[1] is None, -(item[1] or 0), item[0]))
    return out


# ---------------------------------------------------------------- SQL

_ALLOWED_SQL = {"SELECT", "READ", "FUNCTION", "RECURSIVE", "WITH"}


def run_sql(dataset, query, limit=1000):
    """Run one read-only statement over the loaded table, which is called `data`.

    A SQLite authorizer allows reads and refuses everything that would write, so a
    query pasted from somewhere else cannot change the file it came from.
    """
    statement = query.strip().rstrip(";")
    if not statement:
        raise DataLabError("لا توجد استعلامات")
    if ";" in statement:
        raise DataLabError("استعلام واحد في المرة")
    conn = sqlite3.connect(":memory:")
    columns = ", ".join('"%s"' % name.replace('"', '""') for name in dataset.header)
    conn.execute("CREATE TABLE data (%s)" % columns)
    placeholders = ", ".join("?" for _ in dataset.header)
    # Numeric columns go in as numbers, not as the text they were in the file, so SUM
    # and AVG work on a column of Arabic-Indic digits too. A cell that is not a number
    # in a numeric column becomes NULL, which is what a spreadsheet would show as empty.
    kinds = [column_kind(dataset.column(index)) for index in range(dataset.n_cols)]
    typed_rows = []
    for row in dataset.rows:
        typed_rows.append([parse_number(cell) if kinds[index] == "numeric" else clean_text(cell)
                           for index, cell in enumerate(row)])
    conn.executemany("INSERT INTO data VALUES (%s)" % placeholders, typed_rows)

    # The table is loaded first and the authorizer is installed after it, so the query
    # cannot be the thing that writes: reads and functions are allowed, everything else
    # is refused before SQLite runs it.
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
    allowed.add(getattr(sqlite3, "SQLITE_RECURSIVE", -1))

    def authorize(action, *_args):
        return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY

    conn.set_authorizer(authorize)
    try:
        cursor = conn.execute(statement)
        header = [description[0] for description in cursor.description or []]
        rows = [["" if value is None else value for value in row] for row in cursor.fetchmany(limit)]
    except sqlite3.Error as exc:
        raise DataLabError("الاستعلام رفض: %s" % exc)
    finally:
        conn.close()
    return header, rows


# ---------------------------------------------------------------- charts

PALETTE = ("#2ee6c5", "#6fa8ff", "#ffd166", "#ff8a8a", "#b28dff", "#8ee06a")
BACKGROUND = (0.043, 0.059, 0.078)
FOREGROUND = (0.902, 0.949, 0.949)
GRID = (0.145, 0.196, 0.235)


def _hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _text_width(ctx, text, size=12, bold=False):
    width, _height = _text_size(ctx, text, size, bold)
    return width


def _text_size(ctx, text, size=12, bold=False):
    import gi
    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Pango, PangoCairo
    layout = PangoCairo.create_layout(ctx)
    description = Pango.FontDescription("Noto Sans Arabic %s %d" % ("Bold" if bold else "", size))
    layout.set_font_description(description)
    layout.set_text(text, -1)
    layout.set_auto_dir(True)
    return layout.get_pixel_size()


def _draw_text(ctx, text, x, y, size=12, bold=False, anchor="start", color=FOREGROUND):
    """Draw shaped text. Pango is what makes Arabic join and read right to left;
    cairo's own text API would draw disconnected letters."""
    import gi
    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Pango, PangoCairo
    layout = PangoCairo.create_layout(ctx)
    description = Pango.FontDescription("Noto Sans Arabic %s %d" % ("Bold" if bold else "", size))
    layout.set_font_description(description)
    layout.set_text(text, -1)
    layout.set_auto_dir(True)
    width, height = layout.get_pixel_size()
    if anchor == "middle":
        x -= width / 2.0
    elif anchor == "end":
        x -= width
    ctx.save()
    ctx.set_source_rgb(*color)
    ctx.move_to(x, y - height / 2.0)
    PangoCairo.show_layout(ctx, layout)
    ctx.restore()
    return width, height


def _surface(path, width, height):
    import cairo
    if path.endswith(".svg"):
        return cairo.SVGSurface(path, width, height)
    if path.endswith(".pdf"):
        return cairo.PDFSurface(path, width, height)
    return cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)


def _shorten(text, limit=18):
    text = clean_text(text)
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _format_value(value):
    if value is None:
        return "—"
    if abs(value) >= 1000 or float(value).is_integer():
        return "{:,.0f}".format(value) if float(value).is_integer() else "{:,.2f}".format(value)
    return "{:,.3f}".format(value).rstrip("0").rstrip(".")


def render_chart(kind, labels, values, path, title="", width=960, height=600, subtitle=""):
    """Draw a bar, line or pie chart to path (.png, .svg or .pdf).

    Bars run right to left, because the labels are Arabic and a chart that grows
    left to right under Arabic labels reads backwards.
    """
    import cairo
    labels = [clean_text(label) for label in labels]
    values = [0.0 if value is None else float(value) for value in values]
    if not labels or not values:
        raise DataLabError("لا توجد بيانات للرسم")
    if len(labels) != len(values):
        raise DataLabError("عدد التسميات لا يساوي عدد القيم")
    if kind not in ("bar", "line", "pie"):
        raise DataLabError("نوع الرسم لازم bar أو line أو pie")

    surface = _surface(path, width, height)
    ctx = cairo.Context(surface)
    ctx.set_source_rgb(*BACKGROUND)
    ctx.paint()

    margin_left, margin_right = 70, 40
    margin_top = 80 if subtitle else 66
    margin_bottom = 90
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    if title:
        _draw_text(ctx, title, width - margin_right, 30, size=18, bold=True, anchor="end")
    if subtitle:
        _draw_text(ctx, subtitle, width - margin_right, 54, size=11, anchor="end",
                   color=(0.65, 0.72, 0.75))

    if kind == "pie":
        total = sum(abs(value) for value in values) or 1.0
        center_x = margin_left + plot_w * 0.42
        center_y = margin_top + plot_h / 2.0
        radius = min(plot_w * 0.36, plot_h * 0.46)
        angle = -1.5707963
        for position, value in enumerate(values):
            sweep = 2 * 3.14159265 * (abs(value) / total)
            ctx.set_source_rgb(*_hex_to_rgb(PALETTE[position % len(PALETTE)]))
            ctx.move_to(center_x, center_y)
            ctx.arc(center_x, center_y, radius, angle, angle + sweep)
            ctx.close_path()
            ctx.fill_preserve()
            ctx.set_source_rgb(*BACKGROUND)
            ctx.set_line_width(2)
            ctx.stroke()
            angle += sweep
        legend_x = center_x + radius + 60
        legend_y = margin_top + 10
        for position, (label, value) in enumerate(zip(labels, values)):
            ctx.set_source_rgb(*_hex_to_rgb(PALETTE[position % len(PALETTE)]))
            ctx.rectangle(legend_x + 190, legend_y - 6, 14, 14)
            ctx.fill()
            percent = 100.0 * abs(value) / total
            _draw_text(ctx, "%s  %s (%.0f%%)" % (_shorten(label, 16), _format_value(value), percent),
                       legend_x + 180, legend_y, size=12, anchor="end")
            legend_y += 26
    else:
        low = min(0.0, min(values))
        high = max(0.0, max(values))
        span = (high - low) or 1.0
        ctx.set_line_width(1)
        for step in range(5):
            y = margin_top + plot_h * step / 4.0
            ctx.set_source_rgb(*GRID)
            ctx.move_to(margin_left, y)
            ctx.line_to(margin_left + plot_w, y)
            ctx.stroke()
            value = high - span * step / 4.0
            _draw_text(ctx, _format_value(value), margin_left - 10, y, size=10, anchor="end",
                       color=(0.6, 0.67, 0.7))
        baseline = margin_top + plot_h * (high / span)
        ctx.set_source_rgb(*GRID)
        ctx.set_line_width(2)
        ctx.move_to(margin_left, baseline)
        ctx.line_to(margin_left + plot_w, baseline)
        ctx.stroke()

        count = len(values)
        slot = plot_w / float(count)
        order = list(range(count - 1, -1, -1))          # right to left
        if kind == "bar":
            bar_w = max(6.0, min(70.0, slot * 0.62))
            for position, index in enumerate(order):
                value = values[index]
                x = margin_left + slot * position + (slot - bar_w) / 2.0
                top = margin_top + plot_h * ((high - max(value, 0.0)) / span)
                bottom = margin_top + plot_h * ((high - min(value, 0.0)) / span)
                ctx.set_source_rgb(*_hex_to_rgb(PALETTE[index % len(PALETTE)]))
                ctx.rectangle(x, top, bar_w, max(1.5, bottom - top))
                ctx.fill()
                _draw_text(ctx, _format_value(value), x + bar_w / 2.0, top - 12, size=10,
                           anchor="middle")
                if slot > 34:
                    _draw_text(ctx, _shorten(labels[index]), x + bar_w / 2.0,
                               margin_top + plot_h + 16, size=11, anchor="middle")
        else:
            points = []
            for position, index in enumerate(order):
                x = margin_left + slot * position + slot / 2.0
                y = margin_top + plot_h * ((high - values[index]) / span)
                points.append((x, y))
            ctx.set_source_rgb(*_hex_to_rgb(PALETTE[0]))
            ctx.set_line_width(2.5)
            for position, (x, y) in enumerate(points):
                ctx.line_to(x, y) if position else ctx.move_to(x, y)
            ctx.stroke()
            for position, (x, y) in enumerate(points):
                ctx.set_source_rgb(*_hex_to_rgb(PALETTE[0]))
                ctx.arc(x, y, 3.5, 0, 6.2832)
                ctx.fill()
                if slot > 34:
                    _draw_text(ctx, _shorten(labels[order[position]]), x, margin_top + plot_h + 16,
                               size=11, anchor="middle")

    surface.flush()
    if hasattr(surface, "write_to_png"):
        surface.write_to_png(path)
    if hasattr(surface, "finish"):
        surface.finish()
    return path


def chart_from_dataset(dataset, kind, x_name, y_name, path, agg="sum", title="", limit=12):
    """Group the data by the x column and chart the aggregate of the y column."""
    key_index = dataset.column_index(x_name)
    value_index = dataset.column_index(y_name)
    grouped = [(key, value) for key, value in group_by(dataset, key_index, value_index, agg)
               if value is not None]
    if not grouped:
        raise DataLabError("لا توجد قيم رقمية في العمود %s" % dataset.header[value_index])
    grouped = grouped[:limit]
    labels = [key for key, _value in grouped]
    values = [value for _key, value in grouped]
    if not title:
        title = "%s %s حسب %s" % (
            {"sum": "مجموع", "mean": "متوسط", "count": "عدد", "min": "أصغر",
             "max": "أكبر", "median": "وسيط"}.get(agg, agg),
            dataset.header[value_index], dataset.header[key_index])
    subtitle = "%d صف · %s" % (dataset.n_rows, dataset.name)
    return render_chart(kind, labels, values, path, title=title, subtitle=subtitle)


# ---------------------------------------------------------------- self test

def self_test():
    sample = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "مبيعات.csv")
    if not os.path.exists(sample):
        print("FAIL: the sample file is missing: %s" % sample)
        return 1
    dataset = load_any(sample)
    print("ok: loaded %s (%d rows, %d columns, %s)"
          % (dataset.name, dataset.n_rows, dataset.n_cols, dataset.encoding))
    for stats in dataset_stats(dataset):
        print("   %-14s %-8s present=%d missing=%d unique=%d"
              % (stats["column"], stats["kind"], stats["present"], stats["missing"], stats["unique"]))
    header, rows = run_sql(dataset, "SELECT COUNT(*) FROM data")
    print("ok: SQL counted %s rows" % rows[0][0])
    numeric = [item["column"] for item in dataset_stats(dataset) if item["kind"] == "numeric"]
    text = [item["column"] for item in dataset_stats(dataset) if item["kind"] == "text"]
    assert numeric and text, "the sample needs one text and one numeric column"
    python_total = sum(value for _key, value in group_by(
        dataset, dataset.column_index(text[0]), dataset.column_index(numeric[0]), "sum"))
    sql_total = run_sql(dataset, 'SELECT SUM("%s") FROM data' % numeric[0])[1][0][0]
    assert abs(float(sql_total) - python_total) < 1e-9, (sql_total, python_total)
    print("ok: SQL and Python agree on the total (%s)" % _format_value(python_total))
    out = os.path.join(tempfile.mkdtemp(), "chart.png")
    chart_from_dataset(dataset, "bar", text[0], numeric[0], out)
    print("ok: chart written to %s (%d bytes)" % (out, os.path.getsize(out)))
    return 0


# ---------------------------------------------------------------- window

S = {
    "title": "مختبر البيانات",
    "open": "افتح ملفًا",
    "samples": "أمثلة",
    "tab_data": "البيانات",
    "tab_stats": "الإحصاء",
    "tab_group": "تجميع",
    "tab_sql": "SQL",
    "tab_chart": "رسم بياني",
    "rows": "%d صف · %d عمود",
    "no_file": "لم يُفتح ملف بعد",
    "column": "العمود",
    "kind": "النوع",
    "present": "قيم",
    "missing": "ناقصة",
    "unique": "مختلفة",
    "value": "القيمة",
    "group_by": "تجميع حسب",
    "aggregate": "الدالة",
    "run": "نفّذ",
    "chart_type": "نوع الرسم",
    "export": "تصدير",
    "bar": "أعمدة",
    "line": "خط",
    "pie": "دائري",
    "sum": "مجموع",
    "mean": "متوسط",
    "count": "عدد",
    "min": "أصغر",
    "max": "أكبر",
    "median": "وسيط",
    "x_axis": "المحور الأفقي",
    "y_axis": "المحور الرأسي",
    "open_title": "افتح ملف بيانات",
    "all_files": "كل الملفات المدعومة",
    "save_title": "احفظ الرسم",
    "chart_ready": "الرسم جاهز: %s",
    "error": "خطأ",
    "sql_hint": "SELECT * FROM data LIMIT 20",
    "kinds": {"numeric": "رقمي", "text": "نصّي", "date": "تاريخ", "empty": "فارغ"},
    "encoding": "الترميز: %s",
}

NUMERIC_FIELDS = (("sum", "المجموع"), ("mean", "المتوسط"), ("median", "الوسيط"),
                  ("min", "الأصغر"), ("max", "الأكبر"), ("stdev", "الانحراف المعياري"))


def main_window(initial_path=None, screenshot=None):  # pragma: no cover - needs a display
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib

    Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)

    class Window(Gtk.Window):
        def __init__(self, initial_path=None, screenshot=None):
            Gtk.Window.__init__(self, title="NEXORA Data Lab · %s" % S["title"])
            self.set_default_size(1100, 720)
            self.dataset = None
            self.chart_path = None

            header = Gtk.HeaderBar()
            header.set_show_close_button(True)
            header.set_title("NEXORA Data Lab")
            header.set_subtitle(S["no_file"])
            self.set_titlebar(header)

            open_button = Gtk.Button.new_from_icon_name("document-open", Gtk.IconSize.BUTTON)
            open_button.set_tooltip_text(S["open"])
            open_button.connect("clicked", self.on_open)
            header.pack_start(open_button)

            sample_button = Gtk.MenuButton()
            sample_button.set_label(S["samples"])
            menu = Gtk.Menu()
            samples = sample_files()
            if not samples:
                item = Gtk.MenuItem(label="لا توجد أمثلة")
                item.set_sensitive(False)
                menu.append(item)
            for path in samples:
                item = Gtk.MenuItem(label=os.path.splitext(os.path.basename(path))[0])
                item.connect("activate", lambda _w, p=path: self.load(p))
                menu.append(item)
            menu.show_all()
            sample_button.set_popup(menu)
            header.pack_start(sample_button)

            self.notebook = Gtk.Notebook()
            self.notebook.append_page(self.build_data_tab(), Gtk.Label(label=S["tab_data"]))
            self.notebook.append_page(self.build_stats_tab(), Gtk.Label(label=S["tab_stats"]))
            self.notebook.append_page(self.build_group_tab(), Gtk.Label(label=S["tab_group"]))
            self.notebook.append_page(self.build_sql_tab(), Gtk.Label(label=S["tab_sql"]))
            self.notebook.append_page(self.build_chart_tab(), Gtk.Label(label=S["tab_chart"]))

            self.status = Gtk.Statusbar()
            self.header = header
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.pack_start(self.notebook, True, True, 0)
            box.pack_start(self.status, False, False, 0)
            self.add(box)

            if initial_path:
                GLib.idle_add(self.load, initial_path)
            if screenshot:
                GLib.timeout_add(2500, self.grab, screenshot)
            self.connect("destroy", Gtk.main_quit)

        def grab(self, path):
            """Write the window itself to a PNG. Used by the evidence run, because a
            screenshot of the whole X root depends on a window manager and on the
            pixel format of the server."""
            window = self.get_window()
            if window is None:
                Gtk.main_quit()
                return False
            pixbuf = Gdk.pixbuf_get_from_window(window, 0, 0,
                                                window.get_width(), window.get_height())
            if pixbuf is not None:
                pixbuf.savev(path, "png", [], [])
                print("wrote %s" % path)
            Gtk.main_quit()
            return False

        # ---- tabs
        def build_data_tab(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            box.set_border_width(8)
            scroller = Gtk.ScrolledWindow()
            scroller.set_hexpand(True)
            scroller.set_vexpand(True)
            self.data_view = Gtk.TreeView()
            scroller.add(self.data_view)
            box.pack_start(scroller, True, True, 0)
            return box

        def build_stats_tab(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            box.set_border_width(8)
            self.stats_store = Gtk.ListStore(str, str, int, int, int, str)
            view = Gtk.TreeView(model=self.stats_store)
            for title, column_id in ((S["column"], 0), (S["kind"], 1), (S["present"], 2),
                                     (S["missing"], 3), (S["unique"], 4), (S["value"], 5)):
                renderer = Gtk.CellRendererText()
                column = Gtk.TreeViewColumn(title, renderer, text=column_id)
                view.append_column(column)
            scroller = Gtk.ScrolledWindow()
            scroller.add(view)
            box.pack_start(scroller, True, True, 0)
            return box

        def build_group_tab(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            box.set_border_width(8)
            controls = Gtk.Box(spacing=8)
            self.group_key = Gtk.ComboBoxText()
            self.group_value = Gtk.ComboBoxText()
            self.group_agg = Gtk.ComboBoxText()
            for key in ("sum", "mean", "count", "min", "max", "median"):
                self.group_agg.append(key, S[key])
            self.group_agg.set_active_id("sum")
            run = Gtk.Button(label=S["run"])
            run.connect("clicked", self.on_group)
            controls.pack_start(Gtk.Label(label=S["group_by"]), False, False, 0)
            controls.pack_start(self.group_key, False, False, 0)
            controls.pack_start(Gtk.Label(label=S["value"]), False, False, 0)
            controls.pack_start(self.group_value, False, False, 0)
            controls.pack_start(Gtk.Label(label=S["aggregate"]), False, False, 0)
            controls.pack_start(self.group_agg, False, False, 0)
            controls.pack_start(run, False, False, 0)
            box.pack_start(controls, False, False, 0)
            self.group_store = Gtk.ListStore(str, str)
            view = Gtk.TreeView(model=self.group_store)
            view.append_column(Gtk.TreeViewColumn(S["group_by"], Gtk.CellRendererText(), text=0))
            view.append_column(Gtk.TreeViewColumn(S["value"], Gtk.CellRendererText(), text=1))
            scroller = Gtk.ScrolledWindow()
            scroller.add(view)
            box.pack_start(scroller, True, True, 0)
            return box

        def build_sql_tab(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            box.set_border_width(8)
            controls = Gtk.Box(spacing=8)
            self.sql_entry = Gtk.Entry()
            self.sql_entry.set_text(S["sql_hint"])
            self.sql_entry.set_hexpand(True)
            self.sql_entry.connect("activate", self.on_sql)
            run = Gtk.Button(label=S["run"])
            run.connect("clicked", self.on_sql)
            controls.pack_start(self.sql_entry, True, True, 0)
            controls.pack_start(run, False, False, 0)
            box.pack_start(controls, False, False, 0)
            self.sql_store = Gtk.ListStore(*([str] * 12))
            self.sql_view = Gtk.TreeView(model=self.sql_store)
            scroller = Gtk.ScrolledWindow()
            scroller.add(self.sql_view)
            box.pack_start(scroller, True, True, 0)
            return box

        def build_chart_tab(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            box.set_border_width(8)
            controls = Gtk.Box(spacing=8)
            self.chart_type = Gtk.ComboBoxText()
            for key in ("bar", "line", "pie"):
                self.chart_type.append(key, S[key])
            self.chart_type.set_active_id("bar")
            self.chart_x = Gtk.ComboBoxText()
            self.chart_y = Gtk.ComboBoxText()
            self.chart_agg = Gtk.ComboBoxText()
            for key in ("sum", "mean", "count", "min", "max"):
                self.chart_agg.append(key, S[key])
            self.chart_agg.set_active_id("sum")
            draw = Gtk.Button(label=S["run"])
            draw.connect("clicked", self.on_draw)
            export = Gtk.Button(label=S["export"])
            export.connect("clicked", self.on_export)
            controls.pack_start(Gtk.Label(label=S["chart_type"]), False, False, 0)
            controls.pack_start(self.chart_type, False, False, 0)
            controls.pack_start(Gtk.Label(label=S["x_axis"]), False, False, 0)
            controls.pack_start(self.chart_x, False, False, 0)
            controls.pack_start(Gtk.Label(label=S["y_axis"]), False, False, 0)
            controls.pack_start(self.chart_y, False, False, 0)
            controls.pack_start(self.chart_agg, False, False, 0)
            controls.pack_start(draw, False, False, 0)
            controls.pack_start(export, False, False, 0)
            box.pack_start(controls, False, False, 0)
            self.chart_image = Gtk.Image()
            scroller = Gtk.ScrolledWindow()
            scroller.add(self.chart_image)
            box.pack_start(scroller, True, True, 0)
            return box

        # ---- actions
        def on_open(self, _button):
            dialog = Gtk.FileChooserDialog(
                title=S["open_title"], transient_for=self, action=Gtk.FileChooserAction.OPEN)
            dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                               Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
            filter_all = Gtk.FileFilter()
            filter_all.set_name(S["all_files"])
            for pattern in ("*.csv", "*.tsv", "*.txt", "*.json", "*.db", "*.sqlite", "*.xlsx"):
                filter_all.add_pattern(pattern)
            dialog.add_filter(filter_all)
            if dialog.run() == Gtk.ResponseType.OK:
                path = dialog.get_filename()
                dialog.destroy()
                self.load(path)
            else:
                dialog.destroy()

        def load(self, path):
            try:
                self.dataset = load_any(path)
            except DataLabError as exc:
                self.show_error(str(exc))
                return
            self.refresh()

        def refresh(self):
            dataset = self.dataset
            if dataset is None:
                return
            self.header.set_subtitle("%s · %s" % (dataset.name, S["rows"] % (dataset.n_rows, dataset.n_cols)))
            self.status.push(0, S["encoding"] % (dataset.encoding or "—"))
            self.fill_table()
            self.fill_stats()
            self.fill_columns()
            self.notebook.set_current_page(0)

        def fill_table(self):
            model = Gtk.ListStore(*([str] * self.dataset.n_cols))
            for row in self.dataset.rows[:2000]:
                model.append([clean_text(cell) for cell in row])
            self.data_view.set_model(model)
            for index, title in enumerate(self.dataset.header):
                renderer = Gtk.CellRendererText()
                column = Gtk.TreeViewColumn(title, renderer, text=index)
                column.set_resizable(True)
                self.data_view.append_column(column)

        def fill_stats(self):
            self.stats_store.clear()
            for stats in dataset_stats(self.dataset):
                detail = ""
                if stats["kind"] == "numeric":
                    detail = "، ".join("%s %s" % (label, _format_value(stats[key]))
                                       for key, label in NUMERIC_FIELDS if key in stats)
                elif stats["kind"] == "text":
                    detail = "، ".join("%s (%d)" % (value, count) for value, count in stats.get("top", [])[:3])
                elif stats["kind"] == "date":
                    detail = "%s ← %s" % (stats.get("last", ""), stats.get("first", ""))
                self.stats_store.append([stats["column"], S["kinds"].get(stats["kind"], stats["kind"]),
                                         stats["present"], stats["missing"], stats["unique"], detail])

        def fill_columns(self):
            for combo in (self.group_key, self.group_value, self.chart_x, self.chart_y):
                combo.remove_all()
            for title in self.dataset.header:
                for combo in (self.group_key, self.group_value, self.chart_x, self.chart_y):
                    combo.append_text(title)
            numeric = [stats["column"] for stats in dataset_stats(self.dataset) if stats["kind"] == "numeric"]
            self.group_value.set_active(0)
            self.chart_y.set_active(0)
            if numeric:
                self.chart_y.set_active(self.dataset.header.index(numeric[0]))
                self.group_value.set_active(self.dataset.header.index(numeric[0]))
            self.group_key.set_active(0)
            self.chart_x.set_active(0)

        def on_group(self, _button):
            if not self.dataset:
                return
            try:
                key = self.dataset.column_index(self.group_key.get_active_text())
                value = self.dataset.column_index(self.group_value.get_active_text())
                result = group_by(self.dataset, key, value, self.group_agg.get_active_id() or "sum")
            except DataLabError as exc:
                self.show_error(str(exc))
                return
            self.group_store.clear()
            for name, number in result[:500]:
                self.group_store.append([name, _format_value(number)])

        def on_sql(self, _widget):
            if not self.dataset:
                return
            try:
                header, rows = run_sql(self.dataset, self.sql_entry.get_text())
            except DataLabError as exc:
                self.show_error(str(exc))
                return
            for column in self.sql_view.get_columns():
                self.sql_view.remove_column(column)
            self.sql_store.clear()
            self.sql_store = Gtk.ListStore(*([str] * max(1, min(len(header), 12))))
            self.sql_view.set_model(self.sql_store)
            for index, title in enumerate(header[:12]):
                self.sql_view.append_column(
                    Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=index))
            for row in rows:
                self.sql_store.append([clean_text(cell) for cell in row[:12]])

        def on_draw(self, _button):
            if not self.dataset:
                return
            try:
                path = os.path.join(tempfile.mkdtemp(prefix="nexora-chart-"), "chart.png")
                chart_from_dataset(
                    self.dataset,
                    self.chart_type.get_active_id() or "bar",
                    self.chart_x.get_active_text() or self.dataset.header[0],
                    self.chart_y.get_active_text() or self.dataset.header[-1],
                    path,
                    agg=self.chart_agg.get_active_id() or "sum")
            except DataLabError as exc:
                self.show_error(str(exc))
                return
            self.chart_path = path
            self.chart_image.set_from_file(path)
            self.status.push(0, S["chart_ready"] % path)

        def on_export(self, _button):
            if not self.chart_path or not os.path.exists(self.chart_path):
                self.show_error("ارسم الرسم البياني أولًا")
                return
            dialog = Gtk.FileChooserDialog(
                title=S["save_title"], transient_for=self, action=Gtk.FileChooserAction.SAVE)
            dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                               Gtk.STOCK_SAVE, Gtk.ResponseType.OK)
            dialog.set_current_name("chart.png")
            if dialog.run() == Gtk.ResponseType.OK:
                target = dialog.get_filename()
                dialog.destroy()
                try:
                    chart_from_dataset(
                        self.dataset,
                        self.chart_type.get_active_id() or "bar",
                        self.chart_x.get_active_text() or self.dataset.header[0],
                        self.chart_y.get_active_text() or self.dataset.header[-1],
                        target,
                        agg=self.chart_agg.get_active_id() or "sum")
                except (DataLabError, OSError) as exc:
                    self.show_error(str(exc))
            else:
                dialog.destroy()

        def show_error(self, message):
            dialog = Gtk.MessageDialog(transient_for=self, flags=0,
                                       message_type=Gtk.MessageType.ERROR,
                                       buttons=Gtk.ButtonsType.CLOSE, text=S["error"])
            dialog.format_secondary_text(message)
            dialog.run()
            dialog.destroy()

    window = Window(initial_path, screenshot)
    window.show_all()
    Gtk.main()


def sample_files():
    """The sample datasets: next to the script in the repository, and in
    /usr/share/nexora/datalab/samples on an installed system."""
    for folder in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples"),
                   "/usr/share/nexora/datalab/samples"):
        if os.path.isdir(folder):
            return sorted(os.path.join(folder, name) for name in os.listdir(folder)
                          if name.lower().endswith((".csv", ".json")))
    return []


def main(argv=None):
    parser = argparse.ArgumentParser(description="NEXORA Data Lab")
    parser.add_argument("file", nargs="?", help="CSV, TSV, JSON, SQLite or XLSX file")
    parser.add_argument("--self-test", action="store_true", help="run the built-in checks")
    parser.add_argument("--open", metavar="PATH", help="open this file in the window")
    parser.add_argument("--screenshot", metavar="PATH", help="write the window to a PNG and exit")
    parser.add_argument("--stats", action="store_true", help="describe every column")
    parser.add_argument("--json", action="store_true", help="print stats as JSON")
    parser.add_argument("--group", metavar="COLUMN", help="group by this column")
    parser.add_argument("--value", metavar="COLUMN", help="aggregate this column")
    parser.add_argument("--agg", default="sum", choices=AGGREGATES, help="aggregate function")
    parser.add_argument("--query", metavar="SQL", help="run one read-only statement")
    parser.add_argument("--chart", choices=("bar", "line", "pie"), help="draw a chart")
    parser.add_argument("--x", metavar="COLUMN", help="chart category column")
    parser.add_argument("--y", metavar="COLUMN", help="chart value column")
    parser.add_argument("--out", metavar="PATH", help="chart output (.png, .svg, .pdf)")
    parser.add_argument("--delimiter", help="CSV delimiter")
    parser.add_argument("--encoding", help="force the file encoding")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.open or args.screenshot:
        main_window(args.open, args.screenshot)
        return 0
    if not args.file:
        main_window()
        return 0
    try:
        dataset = load_any(args.file, delimiter=args.delimiter, encoding=args.encoding)
    except DataLabError as exc:
        print(exc, file=sys.stderr)
        return 1

    if args.stats or not (args.group or args.query or args.chart):
        stats = dataset_stats(dataset)
        if args.json:
            print(json.dumps({"file": dataset.name, "rows": dataset.n_rows,
                              "columns": stats}, ensure_ascii=False, indent=2))
        else:
            print("%s: %d rows, %d columns (%s)" % (dataset.name, dataset.n_rows,
                                                    dataset.n_cols, dataset.encoding))
            for item in stats:
                line = "  %-18s %-8s present=%-5d missing=%-4d unique=%d" % (
                    item["column"], item["kind"], item["present"], item["missing"], item["unique"])
                if item["kind"] == "numeric":
                    line += " mean=%s median=%s min=%s max=%s" % (
                        _format_value(item["mean"]), _format_value(item["median"]),
                        _format_value(item["min"]), _format_value(item["max"]))
                elif item["kind"] == "text":
                    line += " top=%s" % ", ".join("%s(%d)" % (v, c) for v, c in item.get("top", [])[:3])
                print(line)
    if args.query:
        header, rows = run_sql(dataset, args.query)
        print("\t".join(header))
        for row in rows:
            print("\t".join(clean_text(cell) for cell in row))
    if args.group:
        value = args.value or dataset.header[-1]
        for name, number in group_by(dataset, dataset.column_index(args.group),
                                     dataset.column_index(value), args.agg):
            print("%s\t%s" % (name, _format_value(number)))
    if args.chart:
        out = args.out or "chart.png"
        chart_from_dataset(dataset, args.chart, args.x or dataset.header[0],
                           args.y or dataset.header[-1], out, agg=args.agg)
        print(out)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except DataLabError as error:
        print("nexora-datalab: %s" % error, file=sys.stderr)
        sys.exit(1)
