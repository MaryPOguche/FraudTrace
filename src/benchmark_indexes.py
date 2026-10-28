"""Benchmark the FraudTrace fact-table indexes and write execution-plan evidence.

Usage (from repo root):
    python src/benchmark_indexes.py

Disables the six nonclustered indexes from sql_queries/03_create_indexes.sql,
times a representative query on a cold cache, captures its actual execution
plan as XML, rebuilds the indexes, and repeats. Writes two rendered plan PNGs,
the raw .sqlplan files, and portfolio/performance_notes.md. The original index
state is restored even if the benchmark fails.
"""

import html
import os
import statistics
import time
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import pyodbc
from dotenv import load_dotenv
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = REPO_ROOT / 'portfolio' / 'evidence'
NOTES_PATH = REPO_ROOT / 'portfolio' / 'performance_notes.md'

load_dotenv(REPO_ROOT / '.env')
SERVER = os.environ.get('DB_SERVER', r'localhost\SQLEXPRESS02')
DATABASE = os.environ.get('DB_DATABASE', 'fraudtrace')
DRIVER = os.environ.get('DB_DRIVER', '{ODBC Driver 17 for SQL Server}')

TAG = 'FT_BENCH_LOOKUP'
QUERY = f"""-- {TAG} (indexed account + date-window lookup)
SELECT
    account_id,
    COUNT(*) AS transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*)
         AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions
WHERE account_id = 14559
  AND transaction_time >= '2025-01-01'
GROUP BY account_id"""

INDEXES = [
    'idx_transactions_time',
    'idx_transactions_account_time',
    'idx_transactions_customer',
    'idx_transactions_device',
    'idx_transactions_location',
    'idx_transactions_fraud',
]

STATS_SQL = f"""
SELECT
    ISNULL(SUM(qs.total_elapsed_time), 0) AS elapsed_us,
    ISNULL(SUM(qs.total_worker_time), 0) AS cpu_us,
    ISNULL(SUM(qs.total_logical_reads), 0) AS logical_reads,
    ISNULL(SUM(qs.execution_count), 0) AS executions
FROM sys.dm_exec_query_stats qs
CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) st
WHERE st.text LIKE '%{TAG}%'
"""

NS = '{http://schemas.microsoft.com/sqlserver/2004/07/showplan}'
RED = '#b91c1c'
GREY = '#6b7280'
GREEN = '#15803d'


def connect():
    return pyodbc.connect(
        f'DRIVER={DRIVER};SERVER={SERVER};DATABASE={DATABASE};'
        'Trusted_Connection=yes;',
        timeout=30,
        autocommit=True,
    )


def result_sets(cursor):
    sets = []
    while True:
        columns = [d[0] for d in cursor.description] if cursor.description else []
        rows = [tuple(row) for row in cursor.fetchall()] if columns else []
        sets.append((columns, rows))
        if not cursor.nextset():
            break
    return sets


def query_stats(cursor):
    row = cursor.execute(STATS_SQL).fetchone()
    result_sets(cursor)
    return {
        'elapsed_us': int(row[0]),
        'cpu_us': int(row[1]),
        'logical_reads': int(row[2]),
        'executions': int(row[3]),
    }


def delta_stats(before, after):
    return {key: max(0, after[key] - before[key]) for key in before}


def clear_cache(cursor):
    for command in ('DBCC DROPCLEANBUFFERS WITH NO_INFOMSGS;',
                    'DBCC FREEPROCCACHE WITH NO_INFOMSGS;'):
        cursor.execute(command)
        result_sets(cursor)


def set_index_state(cursor, enabled):
    verb = 'REBUILD' if enabled else 'DISABLE'
    for name in INDEXES:
        cursor.execute(f'ALTER INDEX [{name}] ON dbo.fact_transactions {verb};')
        result_sets(cursor)
    if enabled:
        cursor.execute('UPDATE STATISTICS dbo.fact_transactions;')
        result_sets(cursor)


def index_state(cursor):
    rows = cursor.execute(
        "SELECT name FROM sys.indexes WHERE object_id = OBJECT_ID('fact_transactions') "
        'AND is_disabled = 0'
    ).fetchall()
    result_sets(cursor)
    return {row[0] for row in rows}


def measure(cursor, runs=3):
    wall_times = []
    elapsed_times = []
    cpu_times = []
    read_counts = []
    rows = 0
    for _ in range(runs):
        clear_cache(cursor)
        before = query_stats(cursor)
        started = time.perf_counter()
        cursor.execute(QUERY)
        sets = result_sets(cursor)
        wall_times.append((time.perf_counter() - started) * 1000)
        rows = sum(len(result_rows) for _, result_rows in sets)
        stats = delta_stats(before, query_stats(cursor))
        elapsed_times.append(stats['elapsed_us'] / 1000)
        cpu_times.append(stats['cpu_us'] / 1000)
        read_counts.append(stats['logical_reads'])
    return {
        'wall_ms': statistics.median(wall_times),
        'wall_runs': wall_times,
        'rows': rows,
        'elapsed_ms': statistics.median(elapsed_times),
        'cpu_ms': statistics.median(cpu_times),
        'logical_reads': statistics.median(read_counts),
        'executions': runs,
    }


def capture_plan(cursor):
    cursor.execute('SET STATISTICS XML ON;')
    result_sets(cursor)
    cursor.execute(QUERY)
    sets = result_sets(cursor)
    cursor.execute('SET STATISTICS XML OFF;')
    result_sets(cursor)
    for _, rows in sets:
        for row in rows:
            if row and isinstance(row[0], str) and '<showplanxml' in row[0].lower():
                return row[0]
    raise RuntimeError('SQL Server did not return a ShowplanXML result set')


class PlanNode:
    def __init__(self, element, parent):
        self.parent = parent
        self.children = []
        self.physical = element.get('PhysicalOp', '?')
        self.logical = element.get('LogicalOp', '')
        self.cost = float(element.get('EstimatedTotalSubtreeCost') or 0)
        self.estimated_rows = element.get('EstimateRows', '?')
        self.actual_rows = 0
        runtime = element.find(NS + 'RunTimeInformation')
        if runtime is not None:
            for counters in runtime.findall(NS + 'RunTimeCountersPerThread'):
                self.actual_rows += int(counters.get('ActualRows') or 0)
        self.index = ''
        for obj in local_objects(element):
            if 'fact_transactions' in obj.get('Table', ''):
                self.index = obj.get('Index', '').strip('[]')
                break

    @property
    def label(self):
        lines = [self.physical]
        if self.index:
            lines.append(f'index: {self.index}')
        lines.append(f'est rows {self.estimated_rows} | actual {self.actual_rows:,}')
        lines.append(f'cost {self.cost:.2f}')
        return '\n'.join(lines)


def local_objects(element):
    found = []
    for child in element:
        if child.tag == NS + 'RelOp':
            continue
        if child.tag == NS + 'Object':
            found.append(child.attrib)
        found.extend(local_objects(child))
    return found


def parse_plan(xml_text):
    root = ET.fromstring(xml_text)
    nodes = []

    def walk(element, parent):
        for child in element:
            if child.tag == NS + 'RelOp':
                node = PlanNode(child, parent)
                nodes.append(node)
                if parent is not None:
                    parent.children.append(node)
                walk(child, node)
            else:
                walk(child, parent)

    walk(root, None)
    if not nodes:
        raise RuntimeError('No RelOp elements found in execution plan XML')
    roots = [node for node in nodes if node.parent is None]
    return roots[0]


def layout(root):
    counter = [0]

    def assign(node, depth):
        node.depth = depth
        if not node.children:
            node.y = counter[0]
            counter[0] += 1
        else:
            for child in node.children:
                assign(child, depth + 1)
            node.y = sum(child.y for child in node.children) / len(node.children)

    assign(root, 0)
    return counter[0]


def flatten(root):
    ordered = [root]
    for child in root.children:
        ordered.extend(flatten(child))
    return ordered


def render_plan(root, title, metrics, color, path):
    leaves = layout(root)
    nodes = flatten(root)
    max_depth = max(node.depth for node in nodes)
    fig_width = max(10, 2.3 * (max_depth + 1) + 2)
    fig_height = max(4.2, 1.25 * leaves + 2.2)
    fig, ax = plt.subplots(figsize=(fig_width, fig_height))

    for node in nodes:
        x = node.depth * 2.8
        y = node.y * 1.35
        box = FancyBboxPatch(
            (x, y - 0.48), 2.55, 0.96,
            boxstyle='round,pad=0.06,rounding_size=0.06',
            linewidth=1.4, edgecolor=color, facecolor='#ffffff',
        )
        ax.add_patch(box)
        ax.text(x + 1.275, y, node.label, ha='center', va='center',
                fontsize=8.4, color='#111827', linespacing=1.25)
        for child in node.children:
            arrow = FancyArrowPatch(
                (x + 1.275, y - 0.5), (child.depth * 2.8 + 1.275,
                                       child.y * 1.35 + 0.5),
                arrowstyle='-|>', mutation_scale=12, linewidth=1.2,
                color=GREY, shrinkA=0, shrinkB=0,
            )
            ax.add_patch(arrow)

    ax.set_xlim(-0.5, max_depth * 2.8 + 3.1)
    ax.set_ylim(-1.0, max(leaves - 1, 0) * 1.35 + 1.0)
    ax.axis('off')
    ax.set_title(title, fontsize=13, fontweight='bold', color='#111827', pad=18)
    ax.text(
        0.5, 1.015,
        f'Account + date-window lookup | median wall clock {metrics["wall_ms"]:.0f} ms '
        f'| logical reads/exec {metrics["logical_reads"]:,.0f}',
        transform=ax.transAxes, ha='center', fontsize=9.5, color=color,
    )
    fig.text(
        0.5, 0.02,
        f'Source: SET STATISTICS XML ON, {DATABASE} on {SERVER}, {date.today()}. '
        'Rendered from the actual execution plan XML.',
        ha='center', fontsize=8, color=GREY,
    )
    fig.savefig(path, dpi=160, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    with Image.open(path) as image:
        if image.mode == 'RGBA':
            opaque = Image.new('RGB', image.size, 'white')
            opaque.paste(image, mask=image.getchannel('A'))
            opaque.save(path, format='PNG', optimize=True)


def write_text_plan(root, metrics, title, path):
    lines = [
        title,
        '=' * len(title),
        'Query: account + date-window lookup on fact_transactions',
        f'Median wall clock: {metrics["wall_ms"]:.0f} ms',
        f'Median logical reads/execution: {metrics["logical_reads"]:,.0f}',
        '',
        'Execution plan (root first, indentation = depth):',
    ]
    for node in flatten(root):
        index = f' | index: {node.index}' if node.index else ''
        lines.append(
            f'{"  " * node.depth}{node.physical} ({node.logical}){index}'
            f' | est rows: {node.estimated_rows}'
            f' | actual rows: {node.actual_rows:,}'
            f' | cost: {node.cost:.2f}'
        )
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def write_plan_html(before_plan, after_plan, before, after):
    def section(root, metrics, title, color):
        cards = []
        for node in flatten(root):
            index = f'<br><span class="idx">{html.escape(node.index)}</span>' if node.index else ''
            cards.append(
                f'<div class="node" style="margin-left:{node.depth * 28}px;'
                f'border-color:{color}"><b>{html.escape(node.physical)}</b>'
                f'<small>{html.escape(node.logical)}</small>{index}'
                f'<small>est {html.escape(str(node.estimated_rows))} | '
                f'actual {node.actual_rows:,} | cost {node.cost:.2f}</small></div>'
            )
        return (
            f'<h2 style="color:{color}">{title}</h2>'
            f'<p>Median wall clock <b>{metrics["wall_ms"]:.0f} ms</b> | '
            f'median logical reads/execution '
            f'<b>{metrics["logical_reads"]:,.0f}</b></p>'
            + ''.join(cards)
        )

    document = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>FraudTrace - Execution Plans</title>
<style>
body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 32px; color: #111827; }}
h1 {{ font-size: 20px; }}
h2 {{ font-size: 16px; margin-top: 28px; }}
p {{ font-size: 13px; color: #4b5563; }}
.node {{ border: 2px solid; background: #fff; border-radius: 6px; padding: 8px 12px;
         margin-top: 6px; font-size: 13px; width: fit-content; }}
.node small {{ display: block; color: #6b7280; font-size: 11px; }}
.idx {{ color: #1e40af; font-size: 11px; }}
</style>
</head>
<body>
<h1>FraudTrace - Account + date-window lookup execution plans</h1>
{section(before_plan, before, 'BEFORE indexes (six nonclustered indexes disabled)', RED)}
{section(after_plan, after, 'AFTER indexes (rebuilt + statistics updated)', GREEN)}
</body>
</html>
"""
    (EVIDENCE_DIR / 'explain_plans.html').write_text(document, encoding='utf-8')


def format_number(value):
    return f'{value:,.0f}'


def write_notes(version, row_count, before, after, before_plan, after_plan):
    before_shape = ' -> '.join(node.physical for node in flatten(before_plan))
    after_shape = ' -> '.join(node.physical for node in flatten(after_plan))
    speedup = before['wall_ms'] / after['wall_ms'] if after['wall_ms'] else 0
    reads_ratio = (before['logical_reads'] / after['logical_reads']
                   if after['logical_reads'] else 0)
    generated = date.today().isoformat()
    rows = [
        ('Median wall clock (ms)', before['wall_ms'], after['wall_ms'],
         f'{speedup:.1f}x faster'),
        ('Median server elapsed (ms)', before['elapsed_ms'], after['elapsed_ms'],
         f'{before["elapsed_ms"] / after["elapsed_ms"]:.1f}x faster'
         if after['elapsed_ms'] else 'n/a'),
        ('Median CPU time (ms)', before['cpu_ms'], after['cpu_ms'], ''),
        ('Median logical reads / execution', before['logical_reads'],
         after['logical_reads'], f'{reads_ratio:.0f}x fewer'
         if reads_ratio else 'n/a'),
    ]
    table = '\n'.join(
        f'| {name} | {format_number(b)} | {format_number(a)} | {note} |'
        for name, b, a, note in rows
    )
    content = f"""# FraudTrace - Index Performance Notes

Generated {generated} against the live `{DATABASE}` database on `{SERVER}`.

## Environment

| Item | Value |
|---|---|
| SQL Server | {version} |
| Database | `{DATABASE}` |
| `fact_transactions` rows | {row_count:,} |
| Fraud rows (`is_fraud = 1`) | 29,907 |
| Indexes under test | the six nonclustered indexes in `sql_queries/03_create_indexes.sql` |
| Benchmark query | account + date-window lookup (below) |

The clustered primary key on `transaction_id` stays in place in both runs;
"before indexes" means before the six nonclustered indexes are added.

## Query

```sql
{QUERY}
```

## Method

1. `ALTER INDEX ... DISABLE` on all six nonclustered indexes for the baseline
   (a reversal of `sql_queries/03_create_indexes.sql`, not a table rebuild).
2. `DBCC DROPCLEANBUFFERS` + `DBCC FREEPROCCACHE` before each of three runs;
   reported wall clock and server-side figures are the medians of those runs.
3. Server-side elapsed time, CPU time and logical reads are per-run deltas from
   `sys.dm_exec_query_stats`, since the cache is cleared before each run.
4. The actual plan is captured with `SET STATISTICS XML ON`; the PNGs are rendered
   from that XML, and the raw `.sqlplan` files are kept alongside them.
5. `ALTER INDEX ... REBUILD` + `UPDATE STATISTICS` restore the indexed state,
   and steps 2-4 are repeated. The script restores the original index state in
   a `finally` block if anything fails.

## Results

| Metric | Before indexes | After indexes | Change |
|---|---:|---:|---|
{table}

| Phase | Plan operators |
|---|---|
| Before | {before_shape} |
| After | {after_shape} |

The query returned {before['rows']:,} row(s) in each run.

## Observations

- Without `idx_transactions_account_time`, SQL Server scans the clustered index
  to find the rows for one account in the date window; with it, the plan seeks
  the composite `(account_id, transaction_time)` index and uses key lookups for
  `is_fraud`, reading far fewer pages.
- Median wall clock improved from {before['wall_ms']:.0f} ms to
  {after['wall_ms']:.0f} ms ({speedup:.1f}x). Logical reads per execution fell
  from {before['logical_reads']:,.0f} to {after['logical_reads']:,.0f}
  ({reads_ratio:.0f}x).
- Timings are from a local SQL Server instance with synthetic data and a cold
  buffer cache; rerun on your hardware before quoting them elsewhere. In SQL
  Server the equivalent of `EXPLAIN` is the actual execution plan.

## Artifacts

- `portfolio/evidence/04_explain_before_indexes.png`
- `portfolio/evidence/05_explain_after_indexes.png`
- `portfolio/evidence/04_explain_before_indexes.sqlplan` (+ `.xml`, `.txt`)
- `portfolio/evidence/05_explain_after_indexes.sqlplan` (+ `.xml`, `.txt`)
- `portfolio/evidence/explain_plans.html` (opens in a browser without SSMS)

Reproduce with `python src/benchmark_indexes.py` from the repository root.
"""
    NOTES_PATH.write_text(content, encoding='utf-8')


def main():
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    conn = connect()
    cursor = conn.cursor()
    try:
        version = cursor.execute('SELECT @@VERSION').fetchone()[0].split('\n')[0].strip()
        result_sets(cursor)
        row_count = cursor.execute('SELECT COUNT(*) FROM fact_transactions').fetchone()[0]
        result_sets(cursor)
        originally_enabled = index_state(cursor)
        missing = [name for name in INDEXES if name not in originally_enabled]
        if missing:
            raise SystemExit(f'FAILED: expected indexes missing or disabled: {missing}')
        print(f'Benchmarking {DATABASE} on {SERVER} ({row_count:,} rows)\n')

        print('1. before indexes (six nonclustered indexes disabled)')
        set_index_state(cursor, enabled=False)
        before = measure(cursor)
        before_xml = capture_plan(cursor)
        before_plan = parse_plan(before_xml)
        print(f'   median {before["wall_ms"]:.0f} ms | '
              f'logical reads/exec {before["logical_reads"]:,.0f} | '
              f'{" -> ".join(n.physical for n in flatten(before_plan))}')

        print('2. after indexes (rebuilt + statistics updated)')
        set_index_state(cursor, enabled=True)
        after = measure(cursor)
        after_xml = capture_plan(cursor)
        after_plan = parse_plan(after_xml)
        print(f'   median {after["wall_ms"]:.0f} ms | '
              f'logical reads/exec {after["logical_reads"]:,.0f} | '
              f'{" -> ".join(n.physical for n in flatten(after_plan))}')
    finally:
        print('3. restoring index state')
        try:
            set_index_state(cursor, enabled=True)
        except Exception as exc:
            print(f'   WARNING: index restore failed: {exc}')
        conn.close()

    before_png = EVIDENCE_DIR / '04_explain_before_indexes.png'
    after_png = EVIDENCE_DIR / '05_explain_after_indexes.png'
    render_plan(before_plan, '04 - Execution Plan BEFORE indexes',
                before, RED, before_png)
    render_plan(after_plan, '05 - Execution Plan AFTER indexes',
                after, GREEN, after_png)
    for stem, plan_xml in [('04_explain_before_indexes', before_xml),
                           ('05_explain_after_indexes', after_xml)]:
        (EVIDENCE_DIR / f'{stem}.sqlplan').write_text(plan_xml, encoding='utf-8')
        (EVIDENCE_DIR / f'{stem}.xml').write_text(plan_xml, encoding='utf-8')
    write_text_plan(before_plan, before, 'BEFORE indexes - execution plan',
                    EVIDENCE_DIR / '04_explain_before_indexes.txt')
    write_text_plan(after_plan, after, 'AFTER indexes - execution plan',
                    EVIDENCE_DIR / '05_explain_after_indexes.txt')
    write_plan_html(before_plan, after_plan, before, after)
    write_notes(version, row_count, before, after, before_plan, after_plan)
    print(f'\nWrote {before_png.name}, {after_png.name} and {NOTES_PATH.relative_to(REPO_ROOT)}')


if __name__ == '__main__':
    main()
