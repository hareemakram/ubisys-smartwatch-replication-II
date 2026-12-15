"""
compare_replays.py  -  Did REPLAY2 and REPLAY3 work?

For each run, this compares what the PRINTER WAS TOLD TO DO (the G-code path)
with what the WATCH on the print head MEASURED, and puts all three runs
(REPLAY1, 2, 3) side by side in a summary panel.
(REPLAY1 has its own, more detailed figure: compare_replay.py.)

Run from the project folder:
    python replicator/compare_replays.py
Writes results/replay2_comparison.png and results/replay3_comparison.png
and prints the key numbers.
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
FS = 12.5                     # the watch sampled at 12.5 Hz in every run
G = 9810.0                    # 1 g in mm/s^2
BLUE, ORANGE, GREY, AQUA, VIOLET = "#257de0", "#f47230", "#9a9a9a", "#00b894", "#6a4ce2"

# One entry per run. START and STRETCH were found from the data:
#  - the 3 sync moves (printer X only) show up on watch x; the path starts
#    1 s after the last one;
#  - the best match of watch x with planned X then fixes the exact start, and
#    in both runs the path took 1% longer than planned (STRETCH = 1.01).
RUNS = {
    "REPLAY2": dict(csv="watch_replay2.csv", gcode="REPLAY2.gcode", size=50, k=2.0, dt=0.04,
                    start=46.32, stretch=1.01, band=(0.15, 2.5), zoom=(60, 80), sync=43.7,
                    headline="the watch picks up the replayed X motion"),
    "REPLAY3": dict(csv="watch_replay3.csv", gcode="REPLAY3.gcode", size=25, k=1.0, dt=0.02,
                    start=31.98, stretch=1.01, band=(0.3, 5.0), zoom=(40, 48), sync=29.4,
                    headline="the watch follows the replayed motion on both axes"),
}


def band(sig, fs, lo, hi):
    """Keep only the jogging band (original 0.3-5 Hz, divided by the slowdown k)."""
    b, a = butter(2, [lo, hi], btype="band", fs=fs)
    return filtfilt(b, a, sig)


def rms(v):
    return float(np.sqrt(np.mean(np.asarray(v) ** 2)))


def load_watch(name):
    """Read a watch CSV and put it on an even 0.08 s grid (fills short gaps)."""
    w = pd.read_csv(ROOT / "data" / "replay" / name)
    t = w["time"].to_numpy() - w["time"].iloc[0]
    tw = np.arange(0, t[-1], 1 / FS)
    return tw, {c: np.interp(tw, t, w[c].to_numpy()) for c in "xyz"}


def load_plan(name, dt):
    """Read the planned path out of a G-code file -> acceleration in g."""
    lines = (ROOT / "gcode" / name).read_text().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("; path"))
    X, Y = [110.0], [110.0]
    for l in lines[start + 1:]:
        if l.startswith("M400"):
            break
        m = re.match(r"G1 X([\d.]+) Y([\d.]+)", l)
        X.append(float(m[1]) if m else X[-1])   # a G4 pause = stay put
        Y.append(float(m[2]) if m else Y[-1])
    X, Y = np.array(X[1:]), np.array(Y[1:])
    ax = np.gradient(np.gradient(X, dt), dt) / G
    ay = np.gradient(np.gradient(Y, dt), dt) / G
    return np.arange(len(X)) * dt, ax, ay


def analyse(name, cfg):
    """Align plan and watch for one run, print the numbers, return everything."""
    tw, W = load_watch(cfg["csv"])
    tp, pax, pay = load_plan(cfg["gcode"], cfg["dt"])
    fs_plan = 1 / cfg["dt"]
    lo, hi = cfg["band"]
    tt = tp * cfg["stretch"] + cfg["start"]          # watch time of every planned move
    d = dict(cfg=cfg, tw=tw, W=W, pax=pax, pay=pay, fs_plan=fs_plan)
    d["inside"] = (tw >= tt[0] + 2) & (tw <= tt[-1] - 2)
    d["moving"] = (tw >= tt[0]) & (tw <= tt[-1])
    d["rest"] = tw > tt[-1] + 3
    d["t_end"] = tt[-1]
    d["Wb"] = {c: band(W[c], FS, lo, hi) for c in "xyz"}
    d["plan_x"] = np.interp(tw, tt, band(pax, fs_plan, lo, hi))   # on the watch's time grid
    d["plan_y"] = np.interp(tw, tt, band(pay, fs_plan, lo, hi))
    print(f"{name} (0 = {pd.to_datetime(pd.read_csv(ROOT / 'data' / 'replay' / cfg['csv'])['time'].iloc[0], unit='s')} UTC)")
    d["r"] = {}
    for c in "xyz":
        for pn in "XY":
            p = d["plan_" + pn.lower()][d["inside"]]
            m = d["Wb"][c][d["inside"]]
            r = np.corrcoef(m, p)[0, 1]
            gain = np.dot(m, p) / np.dot(p, p)
            d["r"][c + pn] = (r, gain)
            print(f"  watch {c} vs planned {pn}: r = {r:+.2f}, size ratio = {gain:+.2f}")
    d["summary"] = dict(plan_x=rms(band(pax, fs_plan, lo, hi)), plan_y=rms(band(pay, fs_plan, lo, hi)),
                        watch_x=rms(d["Wb"]["x"][d["moving"]]), watch_y=rms(d["Wb"]["y"][d["moving"]]),
                        noise=rms(d["Wb"]["y"][d["rest"]]))
    print("  sizes (g RMS):", {a: round(b, 4) for a, b in d["summary"].items()})
    return d


def replay1_summary():
    """Same numbers for REPLAY1 (watch started late; motion until 79.5 s)."""
    tw, W = load_watch("watch_replay1.csv")
    _, pax, pay = load_plan("REPLAY1.gcode", 0.08)
    b = lambda s: band(s, FS, 0.15, 1.5)
    mov, rest = tw < 79.5, tw > 84.5
    return dict(plan_x=rms(b(pax)), plan_y=rms(b(pay)), watch_x=rms(b(W["x"])[mov]),
                watch_y=rms(b(W["y"])[mov]), noise=rms(b(W["y"])[rest]))


def figure(name, d, summary):
    cfg, tw, W, Wb = d["cfg"], d["tw"], d["W"], d["Wb"]
    K, start, stretch = cfg["k"], cfg["start"], cfg["stretch"]
    rest = d["rest"]
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#888", "axes.titleweight": "bold", "axes.titlesize": 12})
    fig = plt.figure(figsize=(16, 9.5))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.45, 1], hspace=0.5, wspace=0.22)

    # A: the whole recording
    axA = fig.add_subplot(gs[0, 0])
    axA.plot(tw, W["x"] - W["x"][rest].mean(), color=AQUA, lw=0.8, label="watch x")
    axA.plot(tw, W["y"] - W["y"][rest].mean() - 0.6, color=ORANGE, lw=0.8, label="watch y (shifted down)")
    axA.axvspan(start, d["t_end"], color=BLUE, alpha=0.07, lw=0)
    axA.annotate("3 sync moves\n(printer X only)\nshow on watch x", xy=(cfg["sync"], -0.17),
                 xytext=(cfg["sync"] - 26, -0.32), fontsize=9.5,
                 arrowprops=dict(arrowstyle="->", color="#444"))
    axA.text((start + d["t_end"]) / 2, 0.33, f"jogging path ({d['t_end'] - start:.0f} s)",
             ha="center", fontsize=9.5, color="#1a5fb0")
    axA.set(xlim=(0, tw[-1]), ylim=(-0.95, 0.42), xlabel="watch time (s)", ylabel="acceleration change (g)",
            title=f"A  {name} recorded from start to end, sync moves included")
    axA.set_yticks([-0.6, 0], ["y: 0", "x: 0"])
    axA.legend(loc="lower right", fontsize=9.5, frameon=False, ncol=2)

    # B: all runs side by side
    axB = fig.add_subplot(gs[0, 1])
    names = list(summary)
    xs = np.arange(len(names))
    wbar = 0.19
    for j, (key, lab, col) in enumerate((("plan_x", "printer X, planned", BLUE),
                                         ("watch_x", "watch x, measured", AQUA),
                                         ("plan_y", "printer Y, planned", VIOLET),
                                         ("watch_y", "watch y, measured", ORANGE))):
        axB.bar(xs + (j - 1.5) * (wbar + 0.015), [summary[n][key] for n in names],
                width=wbar, color=col, label=lab)
    noise = np.mean([summary[n]["noise"] for n in names])
    axB.axhline(noise, color=GREY, ls="--", lw=1.2, label="watch noise, head still")
    axB.set_yscale("log")
    axB.set_ylim(1e-3, 0.8)
    axB.set_xticks(xs, names, fontsize=10)
    axB.set_ylabel("size of the rhythm (g, RMS, log)")
    axB.legend(fontsize=9, frameon=False, loc="upper left", ncol=2)
    axB.set_title("B  All three runs: the stronger the replay,\nthe closer planned and measured get")

    # C: overlays, watch x vs X and watch y vs -Y
    sub = gs[1, 0].subgridspec(2, 1, hspace=0.15)
    z = (tw >= cfg["zoom"][0]) & (tw <= cfg["zoom"][1])
    pairs = ((AQUA, "x", d["plan_x"], 1, "watch x", "printer X (planned)"),
             (ORANGE, "y", d["plan_y"], -1, "watch y", "printer Y, sign flipped (planned)"))
    for i, (col, c, p, sign, lab_w, lab_p) in enumerate(pairs):
        ax = fig.add_subplot(sub[i])
        ax.plot(tw[z], Wb[c][z], color=col, lw=1.6, label=lab_w + " (measured)")
        ax.plot(tw[z], sign * p[z], color=BLUE, lw=2, label=lab_p)
        ax.axhline(0, color="#ccc", lw=0.8)
        lim = 1.35 * max(np.abs(Wb[c][z]).max(), np.abs(p[z]).max())
        ax.set_ylim(-lim, lim * 1.35)
        r = sign * d["r"][c + c.upper()][0]
        ax.text(0.005, 0.97, f"r = {r:.2f}", transform=ax.transAxes, va="top", fontsize=10, fontweight="bold")
        ax.legend(loc="upper right", fontsize=9, frameon=False, ncol=2)
        ax.set_ylabel(f"{c} (g)")
        if i == 0:
            top = ax.secondary_xaxis("top", functions=(lambda t: (t - start) / stretch / K,
                                                       lambda u: u * K * stretch + start))
            top.set_xlabel("time in the original jogging recording (s)", fontsize=9.5)
            ax.set_title(f"C  Same time, same scale: the watch follows the planned motion "
                         f"({cfg['band'][0]}-{cfg['band'][1]} Hz)")
            ax.tick_params(labelbottom=False)
        else:
            ax.set_xlabel("watch time (s)")

    # D: spectra
    axD = fig.add_subplot(gs[1, 1])
    mov = d["moving"]
    nps = 256 if mov.sum() > 400 else 128
    for sig, fs, col, lab, ls in ((W["x"][mov], FS, AQUA, "watch x, head moving", "-"),
                                  (d["pax"], d["fs_plan"], BLUE, "printer X, planned", "-"),
                                  (W["y"][mov], FS, ORANGE, "watch y, head moving", "-"),
                                  (d["pay"], d["fs_plan"], VIOLET, "printer Y, planned", "-"),
                                  (W["x"][rest], FS, GREY, "watch x, head still (noise)", "-")):
        n = int(nps * fs / FS)
        f, P = welch(sig - sig.mean(), fs=fs, nperseg=n, noverlap=n * 3 // 4)
        axD.semilogy(f, P, color=col, lw=1.6, ls=ls, label=lab)
    for fr, txt, y in ((1.24 / K, f"arm swing {1.24 / K:.2f} Hz", 3e-1), (2.48 / K, f"steps {2.48 / K:.2f} Hz", 3e-2)):
        axD.axvline(fr, color=BLUE, lw=0.8, ls=":")
        axD.text(fr + 0.04, y, txt, fontsize=9, color=BLUE, va="top")
    axD.set(xlim=(0, 6.25 if K == 1 else 3), ylim=(1e-7, 1e3), xlabel="frequency on the printer (Hz)",
            ylabel="power (g²/Hz, log)", title="D  Spectra: the jogging peaks show up in the watch")
    axD.legend(loc="upper right", fontsize=8.5, frameon=False, ncol=2)

    fig.suptitle(f"{name} (jogging, sbj22 right wrist, size {cfg['size']} mm, "
                 f"{'real speed' if K == 1 else f'{K:g}x slower'}): " + cfg["headline"],
                 fontsize=14, fontweight="bold", x=0.01, ha="left")
    out = ROOT / "results" / f"{name.lower()}_comparison.png"
    fig.savefig(out, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out}")


if __name__ == "__main__":
    results = {n: analyse(n, c) for n, c in RUNS.items()}
    summary = {"REPLAY1\nsize 30, 4x slower": replay1_summary()}
    for n, d in results.items():
        k = d["cfg"]["k"]
        summary[f"{n}\nsize {d['cfg']['size']}, " + ("real speed" if k == 1 else f"{k:g}x slower")] = d["summary"]
    for n, d in results.items():
        figure(n, d, summary)
