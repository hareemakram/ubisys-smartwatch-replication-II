"""
compare_replay.py  -  Did the printer replay of the jogging data work?

Compares three things on one figure:
  1. the ORIGINAL jogging acceleration (WEAR sbj22, right wrist, from 1025.7 s)
  2. what the PRINTER WAS TOLD TO DO (REPLAY1.gcode: size 30 mm, 4x slower)
  3. what the WATCH on the print head MEASURED (watch_replay1.csv)

Run from the project folder:
    python replicator/compare_replay.py
Writes results/replay1_comparison.png and prints the key numbers.
"""

import re
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, welch

ROOT = Path(__file__).resolve().parent.parent
WATCH_CSV = ROOT / "data" / "replay" / "watch_replay1.csv"
ORIG_CSV = ROOT / "data" / "selected" / "jogging_sbj22_1025s.csv"
GCODE = ROOT / "gcode" / "REPLAY1.gcode"
OUT_PNG = ROOT / "results" / "replay1_comparison.png"

FS = 12.5          # the watch really sampled at 12.5 Hz (one value every 0.08 s)
DT = 0.08          # REPLAY1 also has one move every 0.08 s (0.02 s x slow 4)
S, K = 0.06, 4.0   # amplitude scale and time stretch used for REPLAY1
G = 9810.0         # 1 g in mm/s^2

# Time on the watch when the printer motion stopped (seen in the data: the
# shaking ends at about 79.5 s). The path is 100 s long, so the watch
# recording started about 20.5 s into the path.
MOTION_END_WATCH = 79.5
PATH_LEN = 100.0
LAG = PATH_LEN - MOTION_END_WATCH  # path time = watch time + LAG

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9a9a9a"


def band(sig, lo=0.15, hi=1.5, fs=FS):
    """Keep only the slow 'jogging rhythm' band of the replay (0.15-1.5 Hz)."""
    b, a = butter(2, [lo, hi], btype="band", fs=fs)
    return filtfilt(b, a, sig)


# ---------- 1. Watch: put it on an even 0.08 s grid ----------
w = pd.read_csv(WATCH_CSV)
t_raw = w["time"].to_numpy() - w["time"].iloc[0]
tw = np.arange(0, t_raw[-1], 1 / FS)
watch = {c: np.interp(tw, t_raw, w[c].to_numpy()) for c in "xyz"}
moving = tw < MOTION_END_WATCH
rest = tw > MOTION_END_WATCH + 5
watch_band = {c: band(watch[c]) for c in "xyz"}
# overall shaking = how far the reading is from its resting value
shake = np.sqrt(sum((watch[c] - watch[c][rest].mean()) ** 2 for c in "xyz"))

# ---------- 2. Printer plan: read the path out of the G-code ----------
lines = GCODE.read_text().splitlines()
start = next(i for i, l in enumerate(lines) if l.startswith("; path"))
X, Y = [110.0], [110.0]
for l in lines[start + 1:]:
    if l.startswith("M400"):
        break
    m = re.match(r"G1 X([\d.]+) Y([\d.]+)", l)
    X.append(float(m[1]) if m else X[-1])   # a G4 pause = stay where you are
    Y.append(float(m[2]) if m else Y[-1])
X, Y = np.array(X[1:]), np.array(Y[1:])
tp = np.arange(len(X)) * DT
plan_ax = np.gradient(np.gradient(X, DT), DT) / G   # position -> acceleration, in g
plan_ay = np.gradient(np.gradient(Y, DT), DT) / G
plan_bx, plan_by = band(plan_ax), band(plan_ay)

# ---------- 3. Original jogging data ----------
o = pd.read_csv(ORIG_CSV)
b, a = butter(4, [0.3, 5.0], btype="band", fs=50.0)   # same filter as make_gcode.py
orig_ay = filtfilt(b, a, o["ay"].to_numpy())

# ---------- 4. Key numbers ----------
rms = lambda v: float(np.sqrt(np.mean(v ** 2)))
num = {
    "orig": rms(orig_ay),
    "plan": rms(plan_by),
    "noise": rms(watch_band["y"][rest]),
    "run": rms(watch_band["y"][moving]),
}
print(f"Replay acceleration factor s/k^2 = {S / K**2:.5f}  (= 1/{K**2 / S:.0f})")
print(f"Wrist y, original jogging          : {num['orig']:.3f} g RMS")
print(f"Printer Y, what it was told to do  : {num['plan']:.4f} g RMS")
print(f"Watch y at rest (noise floor)      : {num['noise']:.4f} g RMS")
print(f"Watch y while printer moved        : {num['run']:.4f} g RMS")
seg = slice(int(round(LAG / DT)), int(round(LAG / DT)) + moving.sum())
for c in "xyz":
    for name, p in (("X", plan_bx), ("Y", plan_by)):
        r = np.corrcoef(watch_band[c][moving], p[seg])[0, 1]
        print(f"correlation watch {c} vs planned {name}: r = {r:+.2f}")

# ---------- 5. Figure ----------
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#888", "axes.titleweight": "bold", "axes.titlesize": 12})
fig = plt.figure(figsize=(16, 9))
gs = fig.add_gridspec(2, 2, width_ratios=[1.45, 1], hspace=0.45, wspace=0.22)

# A: the whole recording
axA = fig.add_subplot(gs[0, 0])
axA.axvspan(0, MOTION_END_WATCH, color=ORANGE, alpha=0.08, lw=0)
axA.plot(tw, shake, color=ORANGE, lw=0.8)
axA.axvline(MOTION_END_WATCH, color="#444", lw=1, ls="--")
axA.text(MOTION_END_WATCH + 1.5, shake.max() * 0.92,
         "printer stops\n(Pronterface: print ended 16:51:19,\nwatch clock: 16:51:18)", fontsize=9.5, va="top")
axA.text(2, shake.max() * 0.92, "printer moving: last 80 s of REPLAY1", fontsize=9.5, va="top", color="#a04010")
axA.text(120, shake.max() * 0.35, "head standing still", fontsize=9.5, ha="center", color="#555")
axA.set(xlim=(0, tw[-1]), xlabel="watch time (s)  (0 = 16:49:58 local)", ylabel="shaking (g)",
        title="A  The replay ran: the watch shakes exactly while the printer moves")

# B: size ladder
axB = fig.add_subplot(gs[0, 1])
labels = ["original jogging\n(wrist, y)", "printer was told\n(Y, size 30, 4x slower)",
          "watch noise\n(head still)", "watch measured\n(head moving)"]
vals = [num["orig"], num["plan"], num["noise"], num["run"]]
cols = [BLUE, BLUE, GREY, ORANGE]
bars = axB.bar(range(4), vals, color=cols, width=0.6)
axB.set_yscale("log")
axB.set_ylim(1e-3, 5)
for i, v in enumerate(vals):
    axB.text(i, v * 1.25, f"{v:.3f} g" if v > 0.01 else f"{v:.4f} g", ha="center", fontsize=10)
axB.set_xticks(range(4), labels, fontsize=9.5)
axB.set_ylabel("size of the rhythm (g, RMS, log scale)")
axB.set_title(f"B  Shrunk {K**2 / S:.0f}x, jogging is 5x weaker than the printer's shaking")

# C: time overlay, watch vs plan, same scale
axC = fig.add_subplot(gs[1, 0])
win = (tw >= 20) & (tw <= 50)
axC.plot(tw[win], watch_band["y"][win], color=ORANGE, lw=1.4, label="watch y (measured)")
pwin = (tp - LAG >= 20) & (tp - LAG <= 50)
axC.plot(tp[pwin] - LAG, plan_by[pwin], color=BLUE, lw=2, label="printer Y (planned = original x 1/267, 4x slower)")
axC.axhline(0, color="#ccc", lw=0.8)
axC.set(xlabel="watch time (s)", ylabel="acceleration (g), 0.15-1.5 Hz",
        title="C  Same time, same scale: the planned jogging wave is far smaller than what the watch felt")
axC.legend(loc="upper right", fontsize=9.5, frameon=False)
top = axC.secondary_xaxis("top", functions=(lambda t: (t + LAG) / K, lambda u: u * K - LAG))
top.set_xlabel("time in the original jogging recording (s)", fontsize=9.5)

# D: spectra
axD = fig.add_subplot(gs[1, 1])
f, P = welch(watch["y"][moving] - watch["y"][moving].mean(), fs=FS, nperseg=400, noverlap=300)
axD.semilogy(f, P, color=ORANGE, lw=1.6, label="watch y, head moving")
f, P = welch(watch["y"][rest] - watch["y"][rest].mean(), fs=FS, nperseg=400, noverlap=300)
axD.semilogy(f, P, color=GREY, lw=1.6, label="watch y, head still (noise)")
f, P = welch(plan_ay[seg], fs=FS, nperseg=400, noverlap=300)
axD.semilogy(f, P, color=BLUE, lw=2, label="printer Y, planned")
for fr, txt, y in ((1.24 / K, "arm swing 0.31 Hz", 3e-2), (2.48 / K, "steps 0.62 Hz", 8e-3)):
    axD.axvline(fr, color=BLUE, lw=0.8, ls=":")
    axD.text(fr + 0.03, y, txt, fontsize=9, color=BLUE, va="top")
axD.set(xlim=(0, 3), ylim=(1e-8, 1e-1), xlabel="frequency on the printer (Hz)",
        ylabel="power (g²/Hz, log)", title="D  Spectra: the jogging peaks are buried in the shaking")
axD.legend(loc="upper right", fontsize=9.5, frameon=False)

fig.suptitle("REPLAY1 (jogging, sbj22 right wrist): printer moved as planned, "
             "but the watch could not see the jogging rhythm", fontsize=14, fontweight="bold", x=0.01, ha="left")
fig.savefig(OUT_PNG, dpi=130, bbox_inches="tight")
print(f"Saved {OUT_PNG}")
