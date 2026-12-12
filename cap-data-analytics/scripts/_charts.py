"""Chart helpers (matplotlib). Consistent, readable defaults for reports."""
from __future__ import annotations

from pathlib import Path

PALETTE = ["#2F6DB5", "#E07B39", "#3A9D6E", "#C24B5A", "#7E5BB5", "#8A8F98", "#D4A72C", "#2BA3B5"]
POS, NEG = "#3A9D6E", "#C24B5A"


def plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as _plt
    _plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
        "axes.prop_cycle": __import__("cycler").cycler(color=PALETTE), "figure.dpi": 110,
    })
    return _plt


def _fmt(v, _pos=None):
    a = abs(v)
    def trim(x):
        return f"{x:.2f}".rstrip("0").rstrip(".")
    if a >= 1e9:
        return f"{trim(v / 1e9)}B"
    if a >= 1e6:
        return f"{trim(v / 1e6)}M"
    if a >= 1e3:
        return f"{v / 1e3:.0f}K"
    return f"{v:g}"


def save(fig, path: str | Path) -> str:
    from matplotlib.ticker import FuncFormatter
    for ax in fig.axes:
        if ax.name != "polar":
            for axis in (ax.xaxis, ax.yaxis):
                if axis.get_scale() == "linear" and axis.get_major_formatter().__class__.__name__ == "ScalarFormatter":
                    axis.set_major_formatter(FuncFormatter(_fmt))
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(p, dpi=160, bbox_inches="tight")
    import matplotlib.pyplot as _plt
    _plt.close(fig)
    return str(p)


def contribution_bar(labels, values, title, path, xlabel="Change"):
    p = plt()
    fig, ax = p.subplots(figsize=(8, max(2.5, 0.38 * len(labels) + 1)))
    colors = [POS if v >= 0 else NEG for v in values]
    ax.barh(list(map(str, labels))[::-1], list(values)[::-1], color=colors[::-1])
    ax.axvline(0, color="#444", lw=0.8)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.grid(axis="y", alpha=0)
    return save(fig, path)
