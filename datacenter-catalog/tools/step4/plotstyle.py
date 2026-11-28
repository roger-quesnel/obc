"""Shared matplotlib style for the step 4 charts (static PNG, light surface).

Follows the dataviz reference palette: fixed categorical order, 2px lines,
hairline solid gridlines, text in text inks (never series colors), legend for
>= 2 series, one y-axis per chart.
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

SERIES = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
SEQ = ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e']
INK = '#191919'
INK2 = '#666666'
GRID = '#e7e7e7'
AXIS = '#c2c2c2'
SURFACE = '#ffffff'

plt.rcParams.update({
    'figure.facecolor': SURFACE, 'axes.facecolor': SURFACE, 'savefig.facecolor': SURFACE,
    'font.family': 'DejaVu Sans', 'font.size': 9,
    'text.color': INK, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
    'axes.edgecolor': AXIS, 'axes.linewidth': 0.8,
    'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8, 'grid.linestyle': '-',
    'axes.axisbelow': True, 'axes.prop_cycle': matplotlib.cycler(color=SERIES),
    'lines.linewidth': 2, 'lines.solid_capstyle': 'round', 'lines.solid_joinstyle': 'round',
    'lines.markersize': 4, 'legend.frameon': False, 'legend.fontsize': 8,
    'axes.titlesize': 10, 'axes.titleweight': 'semibold', 'axes.titlelocation': 'left',
    'axes.titlecolor': INK, 'figure.dpi': 100, 'savefig.dpi': 200,
})


def finish(fig, path, note=None):
    if note:
        fig.text(0.01, 0.005, note, fontsize=7, color=INK2, ha='left', va='bottom')
    fig.tight_layout(rect=(0, 0.03 if note else 0, 1, 1))
    fig.savefig(path)
    plt.close(fig)
