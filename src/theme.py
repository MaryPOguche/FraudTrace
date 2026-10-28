"""Shared dark-theme tokens and drawing helpers for FraudTrace visuals.

Single source of truth for the palette so matplotlib charts
(`src/analyze_fraud.py`) and the dashboard mockups
(`src/render_dashboard_preview.py`) cannot drift apart.

Palette rationale
-----------------
Page `#0f172a` (slate-900) is a dark neutral. The original project palette
(`#b91c1c` red-700 / `#1e40af` blue-800) is a *light-background* palette: on
slate-900 it measures 2.76:1 and 2.05:1 contrast, below even the 3.0 WCAG
minimum for chart graphics, so both go muddy. The marks below are the
lightened equivalents that clear AA on slate-900.

Red is reserved for fraud/alerts only. Legitimate-vs-fraud comparisons use
blue <-> amber rather than blue <-> green, because red/green is the single
worst pairing for the ~8% of men with red-green colour-vision deficiency --
a meaningful accessibility problem for a dashboard that is *about*
red/green semantics.
"""

import matplotlib

# --- surfaces -------------------------------------------------------------
BG = '#0f172a'        # page / canvas
CARD = '#1e293b'      # card + visual-container fill
BORDER = '#334155'    # card outline, gridlines
OVERLAY = '#172033'   # slicer / chip fill

# --- text -----------------------------------------------------------------
TEXT = '#e2e8f0'     # primary text       17.9:1
MUTED = '#94a3b8'    # axis / captions     7.0:1
FAINT = '#64748b'    # footer / watermark

# --- data marks -----------------------------------------------------------
RED = '#f87171'      # fraud / alert       6.5:1
AMBER = '#fbbf24'    # secondary highlight 10.7:1
BLUE = '#60a5fa'     # legitimate          7.0:1
GREEN = '#4ade80'
VIOLET = '#c084fc'
PINK = '#fb7185'

#: Categorical order. Red leads (fraud is the subject), red/green are kept
#: non-adjacent so no adjacent pair is a red-green confusion risk.
PALETTE = [RED, AMBER, BLUE, VIOLET, PINK, GREEN]

#: Page accent colours, indexed by page number.
ACCENTS = [BLUE, AMBER, VIOLET, PINK, GREEN]

FONT = 'DejaVu Sans'

DPI = 100
FIGSIZE = (19.2, 10.8)  # 1920 x 1080


def apply_theme():
    """Point matplotlib rcParams at the dark theme.

    `text.color` matters most: it is the default for bare `ax.text()` calls,
    so data labels inherit a readable colour without being touched one by one.
    """
    matplotlib.rcParams.update({
        'figure.facecolor': BG,
        'savefig.facecolor': BG,
        'axes.facecolor': BG,
        'axes.edgecolor': BORDER,
        'axes.labelcolor': MUTED,
        'axes.titlecolor': TEXT,
        'axes.grid': True,
        'axes.axisbelow': True,
        'grid.color': BORDER,
        'grid.linewidth': 0.8,
        'grid.alpha': 0.55,
        'text.color': TEXT,
        'xtick.color': MUTED,
        'ytick.color': MUTED,
        'xtick.labelsize': 9,
        'ytick.labelsize': 9,
        'axes.labelsize': 10,
        'axes.titlesize': 12,
        'legend.labelcolor': TEXT,
        'legend.fontsize': 9,
        'font.family': 'sans-serif',
        'font.sans-serif': [FONT, 'Segoe UI', 'DejaVu Sans'],
        'figure.dpi': DPI,
        'savefig.dpi': DPI,
    })


def style_axes(ax, ygrid=True, xgrid=False):
    """Strip the box chrome so a chart sits flat on its card surface."""
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color(BORDER)
        ax.spines[side].set_linewidth(1.0)
    ax.grid(ygrid, axis='y')
    ax.grid(xgrid, axis='x')
    ax.tick_params(length=0)
    ax.set_facecolor('none')
    return ax
