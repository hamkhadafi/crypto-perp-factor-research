"""Figures for the reports. Palette validated for colour-blind readers on white."""

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from perpfactors.research import ENSEMBLE, Study

INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"
SERIES = ("#257de0", "#f47230", "#00b894")


def _axes(title: str, subtitle: str) -> tuple[plt.Figure, plt.Axes]:
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=160)
    fig.subplots_adjust(left=0.08, right=0.84, top=0.82, bottom=0.11)
    fig.text(0.08, 0.93, title, fontsize=12.5, fontweight="bold", color=INK)
    fig.text(0.08, 0.875, subtitle, fontsize=9, color=MUTED)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, labelsize=8.5, length=0)
    return fig, ax


def _growth_axis(ax: plt.Axes, ticks: list[float]) -> None:
    ax.set_yscale("log")
    ax.set_yticks(ticks, [f"${t:g}" for t in ticks])
    ax.minorticks_off()


def _label_end(ax: plt.Axes, line: pd.Series, text: str) -> None:
    ax.annotate(
        text,
        (line.index[-1], line.iloc[-1]),
        xytext=(8, 0),
        textcoords="offset points",
        va="center",
        fontsize=8.5,
        color=INK,
        annotation_clip=False,
    )


def _save(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def ensemble(study: Study, path: Path) -> None:
    growth = (1 + study.net[ENSEMBLE]).cumprod()
    fig, ax = _axes(
        "Growth of $1 in the ensemble, net of costs",
        "Development period, log scale. The holdout is not shown.",
    )
    ax.plot(growth.index, growth, color=SERIES[0], linewidth=2)
    _growth_axis(ax, [t for t in (0.5, 1, 1.5, 2, 3, 4, 6, 8) if t < growth.max() * 1.15])
    _label_end(ax, growth, f"${growth.iloc[-1]:.2f}")
    _save(fig, path)


def carry_myx(study: Study, path: Path) -> None:
    names = {"carry_7d": "7 days", "carry_14d": "14 days", "carry_30d": "30 days"}
    window = study.net.loc["2025-06-01":, list(names)]
    growth = (1 + window).cumprod()
    fig, ax = _axes(
        "One coin split three versions of the same signal",
        "Growth of $1 in carry by lookback, June to November 2025, no daily trim",
    )
    for color, (column, label) in zip(SERIES, names.items(), strict=True):
        ax.plot(growth.index, growth[column], color=color, linewidth=2, label=label)
    ax.legend(loc="upper left", frameon=False, fontsize=8.5, labelcolor=INK)
    ax.axvline(pd.Timestamp("2025-09-08"), color=MUTED, linewidth=1.2, dashes=(5, 3), zorder=1)
    ax.annotate(
        "MYX rises 298%\non 8 September",
        (pd.Timestamp("2025-09-08"), ax.get_ylim()[1]),
        xytext=(-6, -4),
        textcoords="offset points",
        ha="right",
        va="top",
        fontsize=8.5,
        color=INK,
    )
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"${y:.2f}"))
    ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator())
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))
    _label_end(ax, growth["carry_30d"], f"30 days ${growth['carry_30d'].iloc[-1]:.2f}")
    _save(fig, path)


def capacity(study: Study, path: Path) -> None:
    curve = study.capacity
    fig, ax = _axes(
        "Net Sharpe ratio falls as capital grows",
        "Ensemble with market impact estimated from order book depth",
    )
    ax.plot(curve.index, curve, color=SERIES[0], linewidth=2, marker="o", markersize=7)
    ax.set_xscale("log")
    ax.set_xticks(list(curve.index), [f"${c / 1e6:g}m" for c in curve.index])
    ax.minorticks_off()
    ax.axhline(0, color=MUTED, linewidth=1.2, dashes=(5, 3))
    for capital in (curve.index[0], curve.index[-1]):
        ax.annotate(
            f"{curve[capital]:.2f}",
            (capital, curve[capital]),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            fontsize=8.5,
            color=INK,
        )
    ax.margins(y=0.15)
    _save(fig, path)


def draw_all(study: Study, folder: Path) -> None:
    ensemble(study, folder / "ensemble.png")
    carry_myx(study, folder / "carry_myx.png")
    capacity(study, folder / "capacity.png")
