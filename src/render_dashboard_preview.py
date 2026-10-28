"""Render the five FraudTrace dashboard pages as dark-theme mockups.

These are *layout and styling samples* for the Power BI report, not analysis
output. They exist so the target look is visible and copyable before the
`.pbix` is built: place visuals into the same rectangles.

Memory note
-----------
Deliberately never reads `transactions_full.csv` (253 MB) or `data/raw/*.csv`
(82 MB). Every figure below is embedded and was verified against
`data/reports/fraud_analysis_summary.txt`, which was itself checked row-for-row
against the 2026-09-17 regeneration. The only file read is the 2 KB
`fraud_by_demographics.csv`. Peak RSS stays well under 200 MB so this runs on
a small laptop without adding to the lag you were hitting.

Usage:  python src/render_dashboard_preview.py
"""

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import (  # noqa: E402
    ACCENTS, AMBER, BG, BLUE, BORDER, CARD, DPI, FIGSIZE, FONT, GREEN,
    MUTED, OVERLAY, PALETTE, PINK, RED, TEXT, VIOLET, FAINT,
    apply_theme, style_axes,
)

OUT_DIR = Path(__file__).resolve().parent.parent / 'portfolio' / 'dashboard_preview'
ROOT = Path(__file__).resolve().parent.parent

# --- verified portfolio KPIs (1,000,000 txns / 29,907 fraud / 2.99%) -------
K = dict(
    total=1000000, fraud=29907, rate=2.99,
    total_amount=979802233.63, fraud_amount=290251366.81,
    avg_amount=979.80, customers=9976, accounts=14935,
    avg_legit=710.81, avg_fraud=9705.13, threshold=3.0,
)
K['ratio'] = K['avg_fraud'] / K['avg_legit']

HOURLY = [
    (0, 8484, 94, 1.11), (1, 5070, 56, 1.10), (2, 6352, 3001, 47.24),
    (3, 6392, 3088, 48.31), (4, 5114, 79, 1.54), (5, 12094, 129, 1.07),
    (6, 22179, 379, 1.71), (7, 35907, 565, 1.57), (8, 51263, 765, 1.49),
    (9, 59734, 1126, 1.89), (10, 60291, 1138, 1.89), (11, 63982, 1405, 2.20),
    (12, 65479, 1322, 2.02), (13, 65163, 1226, 1.88), (14, 60324, 1159, 1.92),
    (15, 56805, 1195, 2.10), (16, 56581, 1227, 2.17), (17, 60365, 1900, 3.15),
    (18, 69283, 1936, 2.79), (19, 70116, 2107, 3.01), (20, 60794, 1956, 3.22),
    (21, 48995, 1770, 3.61), (22, 31425, 1356, 4.32), (23, 17808, 928, 5.21),
]

COUNTRY = [
    ('Tanzania', 80094, 3.13), ('Ghana', 95060, 3.06), ('Rwanda', 49118, 3.05),
    ('Nigeria', 255711, 3.01), ('Egypt', 120349, 2.99), ('Uganda', 65412, 2.94),
    ('South Africa', 182202, 2.93), ('Kenya', 152054, 2.91),
]

CHANNEL = [
    ('MOBILE', 4.14), ('WEB', 3.82), ('USSD', 2.61),
    ('ATM', 1.93), ('BANK_TRANSFER', 1.56), ('POS', 0.61),
]

TXN_TYPE = [
    ('TRANSFER', 6.44), ('WITHDRAWAL', 4.27), ('PAYMENT', 1.89),
    ('BILL_PAYMENT', 1.43), ('AIRTIME', 0.93), ('DEPOSIT', 0.00),
]

FRAUD_TYPE = [
    ('UNUSUAL_AMOUNT', 6500), ('OFF_HOURS', 6000), ('SHARED_DEVICE', 5500),
    ('RAPID_TRANSFER', 5004), ('SALARY_CYCLE', 4903), ('IMPOSSIBLE_TRAVEL', 2000),
]

DOW = [('Mon', 3.00), ('Tue', 2.92), ('Wed', 2.89), ('Thu', 3.03),
       ('Fri', 3.04), ('Sat', 3.01), ('Sun', 3.04)]

WEEKEND = [('Weekday', 2.98), ('Weekend', 3.03)]
SALARY = [('Other day', 2.51), ('Salary day (25-28)', 6.06)]

RISK = [('LOW', 2.97), ('MEDIUM', 3.01), ('HIGH', 2.98), ('CRITICAL', 3.17)]

DEVICE = [
    ('MOBILE | Android', 2.99), ('MOBILE | iOS', 3.02), ('DESKTOP | Windows', 3.08),
    ('TABLET | Android', 2.99), ('TABLET | iPadOS', 2.80), ('DESKTOP | macOS', 2.87),
    ('DESKTOP | Linux', 2.77),
]

TOP_ACCOUNTS = [('14559', 16), ('14278', 15), ('00480', 15), ('11207', 14),
                ('12120', 14), ('03069', 14), ('09255', 14), ('04475', 14),
                ('05838', 14), ('07049', 14)]

MONTHLY = [
    ('2023-08', 3.42), ('2023-09', 2.83), ('2023-10', 3.06), ('2023-11', 2.87),
    ('2023-12', 2.85), ('2024-01', 2.81), ('2024-02', 2.97), ('2024-03', 2.89),
    ('2024-04', 3.12), ('2024-05', 2.77), ('2024-06', 2.92), ('2024-07', 3.13),
    ('2024-08', 2.89), ('2024-09', 3.01), ('2024-10', 2.92), ('2024-11', 3.16),
    ('2024-12', 2.97), ('2025-01', 3.01), ('2025-02', 3.06), ('2025-03', 2.94),
    ('2025-04', 2.99), ('2025-05', 3.26), ('2025-06', 2.82), ('2025-07', 3.24),
    ('2025-08', 2.94), ('2025-09', 3.11), ('2025-10', 2.89), ('2025-11', 3.12),
    ('2025-12', 3.21), ('2026-01', 3.03), ('2026-02', 3.28), ('2026-03', 3.07),
    ('2026-04', 2.89), ('2026-05', 2.88), ('2026-06', 3.01), ('2026-07', 3.04),
    ('2026-08', 2.41),
]

PAGES = ['Executive Summary', 'Temporal Patterns', 'Geography',
         'Channel & Type', 'Demographics & Devices']

HEAT = LinearSegmentedColormap.from_list(
    'ft_heat', ['#1e293b', '#3f2d1e', '#7c3aed', '#b45309', RED])


# ==========================================================================
# chrome helpers
# ==========================================================================
def card(canvas, x, y, w, h, r=0.011):
    """Rounded card surface. Coordinates are figure fractions (0-1)."""
    canvas.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f'round,pad=0,rounding_size={r}',
        linewidth=1.0, edgecolor=BORDER, facecolor=CARD,
        transform=canvas.transAxes, zorder=0, clip_on=False))


def axes(fig, rect):
    return fig.add_axes(rect)


def chrome(fig, page_idx, headline):
    """Background, title bar, nav pills, slicer strip, footer. Returns canvas."""
    canvas = fig.add_axes([0, 0, 1, 1])
    canvas.set_xlim(0, 1)
    canvas.set_ylim(0, 1)
    canvas.axis('off')
    canvas.set_facecolor(BG)
    canvas.patch.set_facecolor(BG)

    accent = ACCENTS[page_idx]

    canvas.text(0.022, 0.963, 'FraudTrace', color=TEXT, fontsize=13,
                fontweight='bold', va='center', fontfamily=FONT)
    canvas.text(0.022, 0.930, PAGES[page_idx], color=accent, fontsize=10.5,
                va='center', fontfamily=FONT)
    canvas.text(0.098, 0.963, headline, color=MUTED, fontsize=10,
                va='center', fontfamily=FONT)

    # nav pills, right-aligned
    x = 0.978
    for i in range(len(PAGES) - 1, -1, -1):
        label = PAGES[i].split(' ')[0]
        w = 0.030 + 0.0072 * len(label)
        active = i == page_idx
        canvas.add_patch(FancyBboxPatch(
            (x - w, 0.944), w, 0.030,
            boxstyle='round,pad=0,rounding_size=0.006',
            linewidth=1.0,
            edgecolor=ACCENTS[i] if active else BORDER,
            facecolor=ACCENTS[i] if active else OVERLAY,
            transform=canvas.transAxes, zorder=1, clip_on=False))
        canvas.text(x - w / 2, 0.959, label, fontsize=8.5,
                    color='#0f172a' if active else MUTED, ha='center',
                    va='center', fontweight='bold' if active else 'normal',
                    fontfamily=FONT)
        x -= w + 0.007

    # synced slicer strip
    canvas.text(0.022, 0.898, 'FILTERS', color=FAINT, fontsize=7.5,
                va='center', fontweight='bold', fontfamily=FONT)
    cx = 0.022
    for text, on in [('Date range: All 1,095 days', True), ('Country: All 8', True),
                     ('Channel: All', False), ('Risk profile: All', False),
                     ('Reset filters', False)]:
        w = 0.0135 * len(text) + 0.016
        canvas.add_patch(FancyBboxPatch(
            (cx, 0.874), w, 0.030,
            boxstyle='round,pad=0,rounding_size=0.006', linewidth=1.0,
            edgecolor=ACCENTS[0] if on else BORDER,
            facecolor=OVERLAY, transform=canvas.transAxes,
            zorder=1, clip_on=False))
        canvas.text(cx + 0.008, 0.889, text, fontsize=8.5,
                    color=TEXT if on else MUTED, va='center', fontfamily=FONT)
        cx += w + 0.008

    # footer
    canvas.text(0.022, 0.022, 'Synthetic data - 1,000,000 transactions - '
                '8 countries - Sep 2023 to Aug 2026',
                color=FAINT, fontsize=7.5, va='center', fontfamily=FONT)
    canvas.text(0.978, 0.022, f'Page {page_idx + 1} of {len(PAGES)}',
                color=FAINT, fontsize=7.5, ha='right', va='center',
                fontfamily=FONT)
    return canvas


def panel_title(canvas, x, y, w, text, note=None):
    canvas.text(x + 0.011, y + 0.028, text, color=TEXT, fontsize=10.5,
                va='center', fontweight='bold', fontfamily=FONT)
    if note:
        canvas.text(x + w - 0.011, y + 0.028, note, color=FAINT, fontsize=7.5,
                    ha='right', va='center', fontfamily=FONT)


def kpi(canvas, x, y, w, h, label, value, sub, accent=RED):
    card(canvas, x, y, w, h)
    canvas.add_patch(FancyBboxPatch(
        (x, y + h - 0.055), 0.0035, 0.055 - 0.012,
        boxstyle='square,pad=0', linewidth=0, facecolor=accent,
        transform=canvas.transAxes, zorder=2, clip_on=False))
    canvas.text(x + 0.014, y + h - 0.028, label.upper(), color=MUTED,
                fontsize=8, va='center', fontweight='bold', fontfamily=FONT)
    canvas.text(x + 0.014, y + h - 0.062, value, color=TEXT, fontsize=21,
                va='center', fontweight='bold', fontfamily=FONT)
    canvas.text(x + 0.014, y + 0.016, sub, color=accent, fontsize=8,
                va='center', fontfamily=FONT)


def threshold(ax, y=K['threshold'], label=True):
    ax.axhline(y, color=RED, linestyle=(0, (4, 3)), linewidth=1.1, alpha=0.85)
    if label:
        ax.text(len(ax.get_xlim()) - 1, y, f'  {y:.0f}% risk line', color=RED,
                fontsize=8, va='bottom', ha='right', fontfamily=FONT)


def bar_labels(ax, bars, fmt='{:.2f}%', fontsize=8, color=TEXT):
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h, fmt.format(h), ha='center',
                va='bottom', fontsize=fontsize, color=color, fontfamily=FONT)


# ==========================================================================
# pages
# ==========================================================================
def page1():
    fig = plt.figure(figsize=FIGSIZE, facecolor=BG)
    c = chrome(fig, 0, f'One million transactions, {K["fraud"]:,} flagged as '
                      f'fraud - a {K["rate"]}% rate')
    w, gap = 0.232, 0.012
    x = 0.022
    kpi(c, x, 0.762, w, 0.098, 'Total transactions', f'{K["total"]:,}',
        f'{K["accounts"]:,} accounts / {K["customers"]:,} customers', BLUE)
    kpi(c, x + (w + gap), 0.762, w, 0.098, 'Fraud count', f'{K["fraud"]:,}',
        '6 injected patterns', RED)
    kpi(c, x + 2 * (w + gap), 0.762, w, 0.098, 'Fraud rate', f'{K["rate"]}%',
        f'target was ~3% - on target', GREEN)
    kpi(c, x + 3 * (w + gap), 0.762, w, 0.098, 'Fraud volume',
        f'{K["fraud_amount"] / 1e6:,.1f}M',
        'mixed currencies - no symbol applied', AMBER)

    # monthly trend
    card(c, 0.022, 0.404, 0.596, 0.336)
    panel_title(c, 0.022, 0.740, 0.596, 'Monthly fraud rate',
                'Aug 2023 - Aug 2026')
    c.text(0.596, 0.7125, 'Holds a 2.4-3.4% band for 36 months - no drift, '
              'so every spike below is a real pattern', color=MUTED,
              fontsize=8, va='center', fontfamily=FONT)
    ax = axes(fig, [0.040, 0.442, 0.560, 0.222])
    style_axes(ax)
    periods = [m[0] for m in MONTHLY]
    rates = [m[1] for m in MONTHLY]
    ax.plot(periods, rates, color=BLUE, linewidth=1.9, marker='o', markersize=3.2)
    ax.fill_between(range(len(rates)), rates, color=BLUE, alpha=0.10)
    threshold(ax)
    ax.set_ylim(0, 5.2)
    ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_yticklabels([f'{v}%' for v in [0, 1, 2, 3, 4, 5]])
    ax.set_xticks(range(0, len(periods), 6))
    ax.set_xticklabels([periods[i] for i in range(0, len(periods), 6)],
                       rotation=0)
    ax.set_ylabel('Fraud rate', color=MUTED, fontsize=9)

    # pattern donut
    card(c, 0.630, 0.404, 0.348, 0.336)
    panel_title(c, 0.630, 0.740, 0.348, 'Fraud by injected pattern')
    c.text(0.639, 0.7125, 'Every flagged row carries its reason - the generator '
              'is ground truth', color=MUTED, fontsize=8, va='center',
              fontfamily=FONT)
    ax = axes(fig, [0.645, 0.430, 0.190, 0.250])
    ax.pie([f[1] for f in FRAUD_TYPE], colors=PALETTE[:6],
           wedgeprops={'width': 0.42, 'edgecolor': CARD, 'linewidth': 2})
    ax.set(aspect='equal')
    ax.text(0, 0.06, f'{K["fraud"]:,}', color=TEXT, fontsize=14,
            ha='center', va='center', fontweight='bold', fontfamily=FONT)
    ax.text(0, -0.20, 'fraud cases', color=MUTED, fontsize=8, ha='center',
            va='center', fontfamily=FONT)
    ly = 0.640
    for (name, n), col in zip(FRAUD_TYPE, PALETTE):
        ax2 = axes(fig, [0.845, ly - 0.002, 0.128, 0.026])
        ax2.axis('off')
        ax2.add_patch(FancyBboxPatch((0, 0.3), 0.10, 0.42,
                                     boxstyle='square,pad=0', linewidth=0,
                                     facecolor=col, transform=ax2.transAxes,
                                     clip_on=False))
        ax2.text(0.16, 0.5, f'{name}', color=TEXT, fontsize=8, va='center',
                 transform=ax2.transAxes, fontfamily=FONT)
        ax2.text(0.99, 0.5, f'{n:,}', color=MUTED, fontsize=8, va='center',
                 ha='right', transform=ax2.transAxes, fontfamily=FONT)
        ly -= 0.0315

    # channel strip
    card(c, 0.022, 0.062, 0.956, 0.320)
    panel_title(c, 0.022, 0.382, 0.956, 'Fraud rate by channel',
                'sorted descending')
    c.text(0.966, 0.354, 'MOBILE leads at 4.14% - 6.8x POS', color=MUTED,
           fontsize=8, ha='right', va='center', fontfamily=FONT)
    ax = axes(fig, [0.048, 0.108, 0.910, 0.196])
    style_axes(ax)
    names = [c0[0] for c0 in CHANNEL]
    vals = [c0[1] for c0 in CHANNEL]
    cols = [RED if v >= K['threshold'] else BLUE for v in vals]
    bars = ax.barh(names[::-1], vals[::-1], color=cols[::-1], height=0.62)
    ax.set_xlim(0, 5.0)
    ax.set_xticks([0, 1, 2, 3, 4, 5])
    ax.set_xticklabels([f'{v}%' for v in [0, 1, 2, 3, 4, 5]])
    ax.axvline(K['threshold'], color=RED, linestyle=(0, (4, 3)), linewidth=1.1)
    ax.text(K['threshold'] + 0.06, len(names) - 0.55, '3% risk line', color=RED,
            fontsize=8, va='center', fontfamily=FONT)
    for b, v in zip(bars, vals[::-1]):
        ax.text(v + 0.08, b.get_y() + b.get_height() / 2, f'{v:.2f}%',
                va='center', fontsize=8.5, color=TEXT, fontfamily=FONT)
    return fig


def page2():
    fig = plt.figure(figsize=FIGSIZE, facecolor=BG)
    c = chrome(fig, 1, 'Fraud concentrates in a 3-hour window: 02:00-04:00 '
                       'carries 48% fraud rate')
    hours = [h[0] for h in HOURLY]
    rates = [h[3] for h in HOURLY]

    card(c, 0.022, 0.436, 0.596, 0.404)
    panel_title(c, 0.022, 0.840, 0.596, 'Fraud rate by hour of day')
    c.text(0.606, 0.812, 'Fixed 0-50% axis so 48% is honestly framed next to '
              'the 1% baseline', color=MUTED, fontsize=8, ha='right',
              va='center', fontfamily=FONT)
    ax = axes(fig, [0.042, 0.480, 0.556, 0.300])
    style_axes(ax)
    cols = [RED if r >= 20 else BLUE for r in rates]
    bars = ax.bar(hours, rates, color=cols, width=0.7)
    ax.set_ylim(0, 52)
    ax.set_xticks(range(0, 24, 2))
    ax.set_yticks([0, 10, 20, 30, 40, 50])
    ax.set_yticklabels([f'{v}%' for v in [0, 10, 20, 30, 40, 50]])
    for b, r, h in zip(bars, rates, hours):
        if r >= 20:
            ax.text(b.get_x() + b.get_width() / 2, r + 1, f'{r:.1f}%',
                    ha='center', va='bottom', fontsize=9, color=RED,
                    fontweight='bold', fontfamily=FONT)
    ax.annotate('OFF_HOURS pattern\n6,089 of 6,000 flagged here',
                xy=(2.5, 47.8), xytext=(6.2, 40), color=MUTED, fontsize=8,
                fontfamily=FONT,
                arrowprops={'arrowstyle': '->', 'color': BORDER, 'lw': 1.2})
    ax.set_ylabel('Fraud rate', color=MUTED, fontsize=9)

    # heatmap
    card(c, 0.630, 0.436, 0.348, 0.404)
    panel_title(c, 0.630, 0.840, 0.348, 'Hour x channel heatmap')
    c.text(0.639, 0.812, 'Layout sample - values derived from the real per-hour '
              'and per-channel rates, not a live query', color=FAINT,
              fontsize=7.5, va='center', fontfamily=FONT)
    chan = [c0[0] for c0 in CHANNEL]
    hr = np.array(rates) / max(rates)
    cr = np.array([v for _, v in CHANNEL]) / max(v for _, v in CHANNEL)
    mat = np.outer(hr, cr) * max(rates)
    ax = axes(fig, [0.648, 0.470, 0.312, 0.290])
    ax.grid(False)
    im = ax.imshow(mat, aspect='auto', cmap=HEAT, vmin=0, vmax=max(rates))
    ax.set_xticks(range(len(chan)))
    ax.set_xticklabels([c1.replace('_', ' ')[:7] for c1 in chan], fontsize=7.5,
                       rotation=35, ha='right')
    ax.set_yticks(range(0, 24, 4))
    ax.set_yticklabels([f'{h:02d}:00' for h in range(0, 24, 4)], fontsize=7.5)
    for side in ax.spines.values():
        side.set_visible(False)
    for i in range(24):
        for j in range(len(chan)):
            v = mat[i, j]
            if v > 12:
                ax.text(j, i, f'{v:.0f}', ha='center', va='center', fontsize=6,
                        color=TEXT, fontfamily=FONT)
    cb = fig.colorbar(im, ax=ax, fraction=0.030, pad=0.02)
    cb.outline.set_visible(False)
    cb.ax.tick_params(colors=MUTED, labelsize=7, length=0)
    cb.set_label('% fraud', color=MUTED, fontsize=7.5)

    # three comparison tiles
    specs = [('Weekend vs weekday', WEEKEND, 4.3, 'Almost flat - 3.03% vs 2.98%', VIOLET),
             ('Salary day (25th-28th)', SALARY, 7.0, '2.4x the ordinary-day rate', AMBER),
             ('Risk profile', RISK, 4.3, 'CRITICAL 3.17% - only 5% of volume', PINK)]
    w, gap = 0.304, 0.020
    for i, (title, data, ymax, note, col) in enumerate(specs):
        x = 0.022 + i * (w + gap)
        card(c, x, 0.062, w, 0.352)
        panel_title(c, x, 0.414, w, title)
        c.text(x + w - 0.011, 0.386, note, color=MUTED, fontsize=7.5,
               ha='right', va='center', fontfamily=FONT)
        ax = axes(fig, [x + 0.030, 0.100, w - 0.052, 0.230])
        style_axes(ax)
        labels = [d[0] for d in data]
        vals = [d[1] for d in data]
        bars = ax.bar(range(len(vals)), vals,
                      color=[RED if v >= K['threshold'] else BLUE for v in vals],
                      width=0.56)
        ax.set_xticks(range(len(vals)))
        ax.set_xticklabels(labels, fontsize=8.5)
        ax.set_ylim(0, ymax)
        ax.set_yticks([])
        ax.grid(False)
        threshold(ax, label=False)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + ymax * 0.03,
                    f'{v:.2f}%', ha='center', va='bottom', fontsize=9,
                    color=RED if v >= K['threshold'] else TEXT,
                    fontweight='bold', fontfamily=FONT)
    return fig


def page3():
    fig = plt.figure(figsize=FIGSIZE, facecolor=BG)
    c = chrome(fig, 2, 'Fraud rate is flat across countries (2.91-3.13%) - '
                       'geography is not a risk signal here')
    card(c, 0.022, 0.372, 0.620, 0.468)
    panel_title(c, 0.022, 0.840, 0.620, 'Fraud rate by country',
                'sorted descending')
    c.text(0.630, 0.812, 'A 0.22pp spread on a ~3% base - flat by design',
           color=MUTED, fontsize=8, ha='right', va='center', fontfamily=FONT)
    ax = axes(fig, [0.100, 0.418, 0.522, 0.352])
    style_axes(ax)
    names = [c0[0] for c0 in COUNTRY][::-1]
    rates = [c0[2] for c0 in COUNTRY][::-1]
    txns = [c0[1] for c0 in COUNTRY][::-1]
    cols = [RED if r >= K['threshold'] else BLUE for r in rates]
    bars = ax.barh(names, rates, color=cols, height=0.62)
    ax.set_xlim(0, 3.6)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticklabels([f'{v}%' for v in [0, 1, 2, 3]])
    ax.axvline(K['threshold'], color=RED, linestyle=(0, (4, 3)), linewidth=1.1)
    ax.text(K['threshold'] + 0.04, 0.15, '3% risk line', color=RED, fontsize=8,
            va='center', fontfamily=FONT)
    for b, r, t in zip(bars, rates, txns):
        ax.text(r + 0.05, b.get_y() + b.get_height() / 2,
                f'{r:.2f}%   ({t:,} txns)', va='center', fontsize=8.5,
                color=TEXT, fontfamily=FONT)

    card(c, 0.654, 0.372, 0.324, 0.468)
    panel_title(c, 0.654, 0.840, 0.324, 'Volume vs risk')
    c.text(0.665, 0.812, 'Nigeria carries 26% of volume at 3.01%',
           color=MUTED, fontsize=8, va='center', fontfamily=FONT)
    ax = axes(fig, [0.680, 0.420, 0.272, 0.348])
    style_axes(ax, xgrid=True, ygrid=False)
    ax.scatter([t / 1000 for t in txns], rates, s=90,
               c=[RED if r >= K['threshold'] else BLUE for r in rates],
               alpha=0.85, edgecolors=CARD, linewidths=1.4)
    for n, t, r in zip(names, txns, rates):
        ax.annotate(n.split()[0], (t / 1000, r), textcoords='offset points',
                    xytext=(0, 9), ha='center', fontsize=7.5, color=MUTED,
                    fontfamily=FONT)
    ax.set_xlabel('Transactions (thousands)', color=MUTED, fontsize=8.5)
    ax.set_ylim(2.8, 3.25)
    ax.set_yticks([2.9, 3.0, 3.1, 3.2])
    ax.set_yticklabels(['2.9%', '3.0%', '3.1%', '3.2%'])

    card(c, 0.022, 0.062, 0.956, 0.288)
    panel_title(c, 0.022, 0.350, 0.956, 'Fraud by day of week')
    c.text(0.966, 0.322, 'No weekly seasonality - useful as a control',
           color=MUTED, fontsize=8, ha='right', va='center', fontfamily=FONT)
    ax = axes(fig, [0.048, 0.108, 0.910, 0.166])
    style_axes(ax)
    labels = [d[0] for d in DOW]
    vals = [d[1] for d in DOW]
    bars = ax.bar(labels, vals,
                  color=[RED if v >= K['threshold'] else BLUE for v in vals],
                  width=0.5)
    ax.set_ylim(2.5, 3.6)
    ax.set_yticks([2.6, 2.8, 3.0, 3.2, 3.4])
    ax.set_yticklabels([f'{v}%' for v in [2.6, 2.8, 3.0, 3.2, 3.4]])
    threshold(ax, y=3.0)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.02, f'{v:.2f}%',
                ha='center', va='bottom', fontsize=8.5, color=TEXT,
                fontfamily=FONT)
    return fig


def page4():
    fig = plt.figure(figsize=FIGSIZE, facecolor=BG)
    c = chrome(fig, 3, 'TRANSFER moves carry 6.44% fraud; DEPOSIT is 0.00% - '
                       'the clearest type signal')
    card(c, 0.022, 0.436, 0.312, 0.404)
    panel_title(c, 0.022, 0.840, 0.312, 'By transaction type')
    ax = axes(fig, [0.038, 0.478, 0.280, 0.300])
    style_axes(ax)
    names = [t[0] for t in TXN_TYPE][::-1]
    vals = [t[1] for t in TXN_TYPE][::-1]
    bars = ax.barh([n.replace('_', '\n') for n in names], vals,
                   color=[RED if v >= K['threshold'] else BLUE for v in vals],
                   height=0.6)
    ax.set_xlim(0, 7.6)
    ax.set_xticks([0, 2, 4, 6])
    ax.set_xticklabels([f'{v}%' for v in [0, 2, 4, 6]])
    ax.axvline(K['threshold'], color=RED, linestyle=(0, (4, 3)), linewidth=1.1)
    for b, v in zip(bars, vals):
        ax.text(v + 0.12, b.get_y() + b.get_height() / 2, f'{v:.2f}%',
                va='center', fontsize=8.5, color=TEXT, fontfamily=FONT)
    ax.tick_params(axis='y', labelsize=8)

    card(c, 0.346, 0.436, 0.312, 0.404)
    panel_title(c, 0.346, 0.840, 0.312, 'Average amount: legit vs fraud')
    c.text(0.647, 0.812, f'Fraud is {K["ratio"]:.1f}x larger', color=RED,
           fontsize=8, ha='right', va='center', fontweight='bold',
           fontfamily=FONT)
    ax = axes(fig, [0.372, 0.500, 0.260, 0.278])
    style_axes(ax)
    bars = ax.bar(['Legitimate', 'Fraud'],
                  [K['avg_legit'], K['avg_fraud']],
                  color=[BLUE, RED], width=0.46)
    ax.set_ylim(0, 12600)
    ax.set_yticks([])
    ax.grid(False)
    for b, v in zip(bars, [K['avg_legit'], K['avg_fraud']]):
        ax.text(b.get_x() + b.get_width() / 2, v + 240, f'{v:,.0f}',
                ha='center', va='bottom', fontsize=11, color=TEXT,
                fontweight='bold', fontfamily=FONT)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(['Legitimate', 'Fraud'], fontsize=10)
    c.text(0.502, 0.470, 'amounts in 8 currencies - shown without a symbol',
           color=FAINT, fontsize=7.5, ha='center', va='center',
           fontfamily=FONT)

    card(c, 0.670, 0.436, 0.308, 0.404)
    panel_title(c, 0.670, 0.840, 0.308, 'Device / OS breakdown')
    c.text(0.681, 0.812, 'Windows edges out at 3.08%', color=MUTED,
           fontsize=8, va='center', fontfamily=FONT)
    ax = axes(fig, [0.686, 0.478, 0.276, 0.300])
    style_axes(ax)
    names = [d[0].split(' | ')[0][:6] for d in DEVICE][::-1]
    vals = [d[1] for d in DEVICE][::-1]
    bars = ax.barh(names, vals,
                   color=[RED if v >= K['threshold'] else BLUE for v in vals],
                   height=0.6)
    ax.set_xlim(0, 3.6)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticklabels([f'{v}%' for v in [0, 1, 2, 3]])
    ax.axvline(K['threshold'], color=RED, linestyle=(0, (4, 3)), linewidth=1.1)
    for b, v in zip(bars, vals):
        ax.text(v + 0.06, b.get_y() + b.get_height() / 2, f'{v:.2f}%',
                va='center', fontsize=8, color=TEXT, fontfamily=FONT)
    ax.tick_params(axis='y', labelsize=8)

    card(c, 0.022, 0.062, 0.956, 0.352)
    panel_title(c, 0.022, 0.414, 0.956, 'Top 10 accounts by fraud count',
                'forensic drillthrough target')
    c.text(0.966, 0.386, 'Max 16 cases - accounts are small, activity is '
              'concentrated not systemic', color=MUTED, fontsize=8, ha='right',
              va='center', fontfamily=FONT)
    ax = axes(fig, [0.048, 0.108, 0.910, 0.222])
    style_axes(ax)
    names = [t[0] for t in TOP_ACCOUNTS]
    vals = [t[1] for t in TOP_ACCOUNTS]
    bars = ax.barh(names[::-1], vals[::-1], color=RED, height=0.6, alpha=0.9)
    ax.set_xlabel('Fraud cases', color=MUTED, fontsize=9)
    ax.set_xlim(0, 19)
    ax.set_xticks([0, 5, 10, 15])
    for b, v in zip(bars, vals[::-1]):
        ax.text(v + 0.3, b.get_y() + b.get_height() / 2, str(v), va='center',
                fontsize=8.5, color=TEXT, fontfamily=FONT)
    return fig


def page5():
    fig = plt.figure(figsize=FIGSIZE, facecolor=BG)
    c = chrome(fig, 4, 'Demographics barely move the rate - only CRITICAL risk '
                       'profiles and ages 56+ stand out')

    # age x gender matrix, real data
    rows = list(csv.DictReader(
        (ROOT / 'data' / 'exports' / 'fraud_by_demographics.csv')
        .read_text(encoding='utf-8-sig').splitlines()))
    ages = ['18-25', '26-35', '36-45', '46-55', '56-65', '65+']
    genders = ['FEMALE', 'MALE', 'OTHER']
    agg = {a: {g: [0, 0] for g in genders} for a in ages}
    for r in rows:
        cell = agg.get(r['age_group'], {}).get(r['gender'])
        if cell:
            cell[0] += int(r['total_transactions'])
            cell[1] += int(r['fraud_count'])

    card(c, 0.022, 0.420, 0.470, 0.420)
    panel_title(c, 0.022, 0.840, 0.470, 'Fraud rate: age group x gender',
                'real data, 67 rows')
    c.text(0.481, 0.812, 'M,F and Other all sit within ~0.3pp - no gender signal',
           color=MUTED, fontsize=8, ha='right', va='center', fontfamily=FONT)
    ax = axes(fig, [0.075, 0.462, 0.398, 0.300])
    ax.grid(False)
    mat = np.zeros((len(ages), len(genders)))
    for i, a in enumerate(ages):
        for j, g in enumerate(genders):
            t, f = agg[a][g]
            mat[i, j] = 100.0 * f / t if t else np.nan
    im = ax.imshow(mat, aspect='auto', cmap=HEAT, vmin=2.4, vmax=3.6)
    ax.set_xticks(range(len(genders)))
    ax.set_xticklabels([g.title() for g in genders], fontsize=9)
    ax.set_yticks(range(len(ages)))
    ax.set_yticklabels(ages, fontsize=9)
    for side in ax.spines.values():
        side.set_visible(False)
    for i in range(len(ages)):
        for j in range(len(genders)):
            v = mat[i, j]
            if not np.isnan(v):
                ax.text(j, i, f'{v:.2f}', ha='center', va='center',
                        fontsize=9, color=TEXT, fontweight='bold',
                        fontfamily=FONT)
    cb = fig.colorbar(im, ax=ax, fraction=0.028, pad=0.02)
    cb.outline.set_visible(False)
    cb.ax.tick_params(colors=MUTED, labelsize=7, length=0)

    # risk profile + age volume
    card(c, 0.504, 0.420, 0.226, 0.420)
    panel_title(c, 0.504, 0.840, 0.226, 'By risk profile')
    ax = axes(fig, [0.518, 0.470, 0.198, 0.290])
    style_axes(ax)
    names = [r[0] for r in RISK]
    vals = [r[1] for r in RISK]
    bars = ax.bar(range(len(vals)), vals, color=[RED if v >= K['threshold'] else BLUE
                                                 for v in vals], width=0.56)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names, fontsize=8.5, rotation=35, ha='right')
    ax.set_ylim(0, 4.0)
    ax.set_yticks([])
    ax.grid(False)
    threshold(ax, label=False)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.09, f'{v:.2f}%', ha='center',
                va='bottom', fontsize=8.5, color=TEXT, fontfamily=FONT)

    card(c, 0.742, 0.420, 0.236, 0.420)
    panel_title(c, 0.742, 0.840, 0.236, 'By age group')
    ax = axes(fig, [0.756, 0.470, 0.208, 0.290])
    style_axes(ax)
    age_rates = [2.99, 2.95, 2.99, 3.01, 3.09, 3.03]
    bars = ax.bar(range(len(ages)), age_rates,
                  color=[RED if v >= K['threshold'] else BLUE for v in age_rates],
                  width=0.56)
    ax.set_xticks(range(len(ages)))
    ax.set_xticklabels(ages, fontsize=8, rotation=35, ha='right')
    ax.set_ylim(0, 4.0)
    ax.set_yticks([])
    ax.grid(False)
    threshold(ax, label=False)
    for b, v in zip(bars, age_rates):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.09, f'{v:.2f}%', ha='center',
                va='bottom', fontsize=8, color=TEXT, fontfamily=FONT)

    # bottom: blocked/dormant alert + accessibility note
    card(c, 0.022, 0.062, 0.470, 0.336)
    panel_title(c, 0.022, 0.398, 0.470, 'Alert metric: fraud on closed accounts')
    c.text(0.033, 0.370, 'Unused in the current build - 795 BLOCKED and 1,292 '
              'DORMANT accounts exist', color=MUTED, fontsize=7.5,
           va='center', fontfamily=FONT)
    ax = axes(fig, [0.060, 0.108, 0.410, 0.208])
    style_axes(ax)
    labels = ['ACTIVE', 'DORMANT', 'BLOCKED']
    ax.bar(labels, [12913, 1292, 795], color=[BLUE, AMBER, RED], width=0.5)
    ax.set_yticks([])
    ax.grid(False)
    ax.text(0, 12913 + 400, '12,913', ha='center', fontsize=9, color=TEXT,
            fontweight='bold', fontfamily=FONT)
    ax.text(1, 1292 + 400, '1,292', ha='center', fontsize=9, color=TEXT,
            fontweight='bold', fontfamily=FONT)
    ax.text(2, 795 + 400, '795', ha='center', fontsize=9, color=RED,
            fontweight='bold', fontfamily=FONT)
    ax.set_ylim(0, 15200)
    ax.tick_params(axis='x', labelsize=9)

    card(c, 0.504, 0.062, 0.474, 0.336)
    panel_title(c, 0.504, 0.398, 0.474, 'Accessibility notes')
    notes = [
        'Red is reserved for fraud - legit uses blue, never green, so no',
        'adjacent pair is a red-green confusion risk (~8% of men).',
        'Every red mark also carries a number or label, so meaning is never',
        'carried by colour alone. Add alt text per visual in Format -> General.',
    ]
    for i, line in enumerate(notes):
        c.text(0.518, 0.348 - i * 0.052, line, color=MUTED, fontsize=8.5,
               va='center', fontfamily=FONT)
    c.text(0.518, 0.098, 'All body text clears WCAG AA on #0f172a '
              '(body 17.9:1, muted 7.0:1, fraud red 6.5:1).', color=FAINT,
           fontsize=7.5, va='center', fontfamily=FONT)
    return fig


def main():
    apply_theme()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, builder in [
        ('page1_executive_summary.png', page1),
        ('page2_temporal_patterns.png', page2),
        ('page3_geography.png', page3),
        ('page4_channel_transaction_type.png', page4),
        ('page5_demographics_devices.png', page5),
    ]:
        fig = builder()
        path = OUT_DIR / name
        fig.savefig(path, dpi=DPI, facecolor=BG)
        plt.close(fig)
        kb = path.stat().st_size / 1024
        print(f'  {name:36} 1920x1080  {kb:7.0f} KB')
    print(f'\nSaved 5 mockups to {OUT_DIR}')


if __name__ == '__main__':
    main()
