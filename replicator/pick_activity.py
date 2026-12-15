"""
pick_activity.py  -  Step 1 of the project: look at one WEAR subject file,
rank the activities, and save a short x,y window of ONE activity.

How to run (from the project folder, with the virtual environment active):

  1) See what is inside the file and get a ranking of all activities:
       python replicator/pick_activity.py data/raw/sbj_22.csv

  2) Save a 25-second window of the activity you chose (copy the name
     exactly as it is printed in step 1, with quotes if it has spaces):
       python replicator/pick_activity.py data/raw/sbj_22.csv --activity "stretching (shoulders)"

What you get:
  - a table printed in the terminal (activities, seconds, rhythm, size of motion)
  - results/activity_ranking.csv          (the same table as a file)
  - data/selected/<activity>_sbj22_<start>s.csv   (columns t, ax, ay, in g)
  - results/window_<activity>.png         (plot of the saved window)
"""

import argparse
import os
import re

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")            # save plots to files, no window needed
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt

FS = 50.0                        # WEAR inertial data: 50 samples per second
LOW_HZ, HIGH_HZ = 0.3, 5.0       # keep only arm motion between 0.3 and 5 Hz
G_TO_MM_S2 = 9810.0              # 1 g = 9810 mm/s^2
PRINTER_ACCEL = 3000.0           # mm/s^2, a safe first guess for the Ultimaker 2
BED_HALF = 80.0                  # mm we allow on each side of the bed centre


def band_pass(signal, lo=LOW_HZ, hi=HIGH_HZ, fs=FS):
    """Remove gravity / slow drift (below lo) and jitter (above hi)."""
    b, a = butter(4, [lo, hi], btype="band", fs=fs)
    return filtfilt(b, a, signal)


def dominant_freq(signal, fs=FS):
    """Frequency (Hz) of the strongest repeating rhythm in the signal."""
    spectrum = np.abs(np.fft.rfft(signal))
    freqs = np.fft.rfftfreq(len(signal), 1 / fs)
    ok = (freqs >= LOW_HZ) & (freqs <= HIGH_HZ)
    return float(freqs[ok][np.argmax(spectrum[ok])])


def safe_name(text):
    """Turn 'stretching (shoulders)' into 'stretching_shoulders' for file names."""
    return re.sub(r"[^A-Za-z0-9]+", "_", str(text)).strip("_").lower()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("csv", help="path to a WEAR subject file, e.g. data/raw/sbj_22.csv")
    p.add_argument("--arm", default="right_arm", help="right_arm (default) or left_arm")
    p.add_argument("--activity", help="activity to cut a window from (exact name)")
    p.add_argument("--seconds", type=float, default=25.0, help="window length (default 25)")
    args = p.parse_args()

    os.makedirs("results", exist_ok=True)
    os.makedirs(os.path.join("data", "selected"), exist_ok=True)

    # ---------- 1. Load the file ----------
    print(f"Loading {args.csv} (this can take ~20 seconds) ...")
    df = pd.read_csv(args.csv)
    print("Columns in the file:", list(df.columns))
    xcol, ycol, zcol = f"{args.arm}_acc_x", f"{args.arm}_acc_y", f"{args.arm}_acc_z"
    for c in (xcol, ycol, "label"):
        if c not in df.columns:
            raise SystemExit(f"Column '{c}' not found. Check the column list above.")

    # The file has no time column: rows are 1/50 s apart, so time = row / 50.
    df["t"] = np.arange(len(df)) / FS
    # Rows between activities have an empty (NaN) or 'null' label -> call them NULL.
    df["label"] = df["label"].fillna("NULL").astype(str)
    df.loc[df["label"].str.lower().isin(["null", "nan", ""]), "label"] = "NULL"
    print(f"Total length: {len(df) / FS / 60:.1f} minutes")

    # Unit check: a watch at rest feels about 1 g in total. If the median
    # length of (x, y, z) is near 1, the data is in g (what we expect).
    if zcol in df.columns:
        mag = np.sqrt(df[xcol] ** 2 + df[ycol] ** 2 + df[zcol] ** 2).median()
        print(f"Median |acc| = {mag:.2f} (about 1.0 means the unit is g)")

    # ---------- 2. Rank every activity ----------
    rows = []
    for label, part in df[df["label"] != "NULL"].groupby("label"):
        if len(part) < 10 * FS:          # skip anything shorter than 10 s
            continue
        x = band_pass(part[xcol].to_numpy())
        y = band_pass(part[ycol].to_numpy())
        main_axis = x if x.std() >= y.std() else y
        f = dominant_freq(main_axis)
        # peak acceleration of a sine with this RMS, in mm/s^2
        a_peak = np.sqrt(2) * max(x.std(), y.std()) * G_TO_MM_S2
        # a sine with peak accel a at frequency f moves a / (2*pi*f)^2 mm
        disp = a_peak / (2 * np.pi * f) ** 2
        # how much we must shrink it so it fits the bed AND the printer's accel
        scale_needed = min(1.0, BED_HALF / disp, PRINTER_ACCEL / a_peak)
        rows.append({
            "activity": label,
            "seconds": round(len(part) / FS),
            "rhythm_hz": round(f, 2),
            "peak_acc_mm_s2": round(a_peak),
            "motion_size_mm": round(disp, 1),
            "scale_needed": round(scale_needed, 3),
        })
    rank = pd.DataFrame(rows).sort_values("scale_needed", ascending=False)
    rank.to_csv(os.path.join("results", "activity_ranking.csv"), index=False)
    pd.set_option("display.width", 140)
    print("\nActivities, best fit for the printer first")
    print("(scale_needed = 1 means it fits as is; 0.05 means shrink to 5 %):\n")
    print(rank.to_string(index=False))

    if not args.activity:
        print("\nNext: choose one activity and run again with --activity \"<name>\"")
        return

    # ---------- 3. Cut and save one clean window ----------
    sel = df["label"] == args.activity
    if not sel.any():
        raise SystemExit(f"No activity called '{args.activity}'. Copy a name from the table.")
    # Find the longest uninterrupted stretch (bout) of this activity.
    bout_id = (sel != sel.shift()).cumsum()
    bouts = df[sel].groupby(bout_id[sel])
    bout = max((b for _, b in bouts), key=len)
    n_win = int(args.seconds * FS)
    if len(bout) < n_win:
        raise SystemExit(f"Longest bout is only {len(bout) / FS:.0f} s. Use a smaller --seconds.")
    # Take the window from the MIDDLE of the bout, away from the start/stop.
    start = (len(bout) - n_win) // 2
    win = bout.iloc[start:start + n_win]
    t0 = float(win["t"].iloc[0])
    out = pd.DataFrame({
        "t": np.round(win["t"].to_numpy() - t0, 3),
        "ax": win[xcol].to_numpy(),
        "ay": win[ycol].to_numpy(),
    })
    sbj = re.sub(r"\D", "", os.path.basename(args.csv)) or "X"
    name = f"{safe_name(args.activity)}_sbj{sbj}_{int(t0)}s.csv"
    path = os.path.join("data", "selected", name)
    out.to_csv(path, index=False)
    print(f"\nSaved window: {path}  ({args.seconds:.0f} s from t = {t0:.1f} s in the file)")

    # Plot the raw window so we can see it and use it on the midterm slides.
    fig, ax = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
    ax[0].plot(out.t, out.ax); ax[0].set_ylabel("x (g)")
    ax[1].plot(out.t, out.ay, color="tab:orange"); ax[1].set_ylabel("y (g)")
    ax[1].set_xlabel("time (s)")
    ax[0].set_title(f"{args.activity}, subject {sbj}, {args.arm}, from {t0:.0f} s")
    fig.tight_layout()
    png = os.path.join("results", f"window_{safe_name(args.activity)}.png")
    fig.savefig(png, dpi=120)
    print(f"Saved plot:   {png}")


if __name__ == "__main__":
    main()
