"""
original_vs_watch.py  -  One picture: original jogging vs what the watch on the
printer measured in REPLAY3 (size 25, real speed).

The watch signal is scaled back up by 1/s = 20 (REPLAY3 made the motion 20x
smaller) and watch y is flipped (printer Y = watch -y), so both curves are in
the same units as the original. Both are filtered to 0.3-5 Hz, the band the
printer replays (make_gcode.py removes gravity and slow drift below 0.3 Hz).

Run from the project folder:
    python replicator/original_vs_watch.py
Writes results/original_vs_watch_replay3.png
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt

ROOT = Path(__file__).resolve().parent.parent
S = 0.05                      # REPLAY3 amplitude scale (k = 1, so acceleration x 0.05)
START, STRETCH = 31.98, 1.01  # REPLAY3 path start on the watch clock (see compare_replays.py)
BLUE, AQUA, ORANGE = "#257de0", "#00b894", "#f47230"


def band(sig, fs, lo=0.3, hi=5.0):
    b, a = butter(2, [lo, hi], btype="band", fs=fs)
    return filtfilt(b, a, sig)


o = pd.read_csv(ROOT / "data" / "selected" / "jogging_sbj22_1025s.csv")
to = o["t"].to_numpy()
orig = {"x": band(o["ax"].to_numpy(), 50), "y": band(o["ay"].to_numpy(), 50)}

w = pd.read_csv(ROOT / "data" / "replay" / "watch_replay3.csv")
t = w["time"].to_numpy() - w["time"].iloc[0]
tw = np.arange(0, t[-1], 0.08)
t_orig = (tw - START) / STRETCH                     # watch time -> original time
watch = {"x": band(np.interp(tw, t, w["x"].to_numpy()), 12.5) / S,
         "y": -band(np.interp(tw, t, w["y"].to_numpy()), 12.5) / S}
keep = (t_orig >= 0) & (t_orig <= to[-1])

plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#888"})
fig, axs = plt.subplots(2, 1, figsize=(16, 8), sharex=True)
for ax, c, col, lab in ((axs[0], "x", AQUA, "watch x on printer, x20"),
                        (axs[1], "y", ORANGE, "watch y on printer, x20, flipped")):
    r = np.corrcoef(np.interp(t_orig[keep], to, orig[c]), watch[c][keep])[0, 1]
    ax.plot(to, orig[c], color=BLUE, lw=1.6, label="original wrist (WEAR sbj22)")
    ax.plot(t_orig[keep], watch[c][keep], color=col, lw=1.6, label=lab)
    ax.axhline(0, color="#ccc", lw=0.8)
    ax.set_ylabel(f"{c} acceleration (g)")
    ax.text(0.005, 0.97, f"r = {r:.2f}", transform=ax.transAxes, va="top", fontweight="bold")
    ax.legend(loc="upper right", frameon=False, ncol=2)
    lim = 1.15 * max(np.abs(orig[c]).max(), np.abs(watch[c][keep]).max())
    ax.set_ylim(-lim, lim * 1.3)
axs[1].set_xlabel("time in the original jogging recording (s)")
fig.suptitle("Original jogging vs. the watch on the printer (REPLAY3, real speed): "
             "same rhythm, same timing", fontsize=14, fontweight="bold", x=0.01, ha="left")
fig.text(0.01, 0.005, "Both filtered to 0.3-5 Hz. Watch scaled back up 20x (REPLAY3 shrank the motion to 1/20). "
         "The first and last second are faded in/out on the printer.", fontsize=9.5, color="#555")
fig.tight_layout(rect=(0, 0.02, 1, 1))
out = ROOT / "results" / "original_vs_watch_replay3.png"
fig.savefig(out, dpi=130)
print(f"Saved {out}")
