import os
import csv
import pandas as pd
from app.database import get_db

REPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'reports')


def _ensure_dir():
    os.makedirs(REPORT_DIR, exist_ok=True)


def _save_csv(df, filename):
    _ensure_dir()
    df.to_csv(os.path.join(REPORT_DIR, filename), index=False)
    return filename


def _save_html(table_html, filename):
    _ensure_dir()
    with open(os.path.join(REPORT_DIR, filename), 'w') as f:
        f.write(f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{filename}</title>
<style>body{{font-family:sans-serif;margin:20px}}
table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ddd;padding:8px;text-align:left}}
th{{background-color:#3498db;color:white}}
tr:nth-child(even){{background-color:#f2f2f2}}</style></head>
<body>{table_html}</body></html>""")
    return filename


def report_by_source():
    conn = get_db()
    rows = conn.execute("""
        SELECT source, COUNT(*) as count
        FROM news WHERE source IS NOT NULL
        GROUP BY source ORDER BY count DESC
    """).fetchall()
    conn.close()
    df = pd.DataFrame(rows, columns=['source', 'count'])
    table = df.to_html(index=False)
    return {
        'csv': _save_csv(df, 'report_by_source.csv'),
        'html': _save_html(table, 'report_by_source.html'),
        'data': df.to_dict('records')
    }


def report_by_fakes():
    conn = get_db()
    rows = conn.execute("""
        SELECT source, COUNT(*) as fake_count
        FROM news WHERE real_label = 'fake' AND source IS NOT NULL
        GROUP BY source ORDER BY fake_count DESC
    """).fetchall()
    conn.close()
    df = pd.DataFrame(rows, columns=['source', 'fake_count'])
    table = df.to_html(index=False)
    return {
        'csv': _save_csv(df, 'report_by_fakes.csv'),
        'html': _save_html(table, 'report_by_fakes.html'),
        'data': df.to_dict('records')
    }


def report_by_model_results():
    conn = get_db()
    rows = conn.execute("""
        SELECT predicted_label as label, COUNT(*) as count
        FROM news WHERE predicted_label IS NOT NULL
        GROUP BY predicted_label
    """).fetchall()
    conn.close()
    df = pd.DataFrame(rows, columns=['label', 'count'])
    table = df.to_html(index=False)
    return {
        'csv': _save_csv(df, 'report_by_model_results.csv'),
        'html': _save_html(table, 'report_by_model_results.html'),
        'data': df.to_dict('records')
    }


def generate_all_reports():
    return {
        'by_source': report_by_source(),
        'by_fakes': report_by_fakes(),
        'by_model_results': report_by_model_results()
    }
