"""
make_gcode.py  -  Steps 2 and 3 of the project: turn the saved x,y window
(acceleration in g) into a printer path (millimetres) and write a G-code file.

The printer is used ONLY as a motion stage: this file contains no heating
commands and never moves the Z axis (the bed), so nothing can heat up and the
bed cannot rise into the watch.

How to run (from the project folder, with the virtual environment active):

  First, safe test (small and 4x slower):
    python replicator/make_gcode.py data/selected/<your_window>.csv --size 30 --slow 4

  Later, bigger and faster (only after the slow one ran fine):
    python replicator/make_gcode.py data/selected/<your_window>.csv --size 60 --slow 2

Options:
  --size  largest distance (mm) the head may move away from the bed centre
  --slow  time stretch k: 1 = real speed, 4 = four times slower
  --hz    moves per second in the file (50 = every sample, 25 = every 2nd)

What you get:
  gcode/<window>_size<S>_slow<K>.gcode   copy this to the printer's SD card
  results/path_<window>.png              plot of the planned path
"""

import argparse
import os

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt

FS = 50.0                      # samples per second in the window file
LOW_HZ, HIGH_HZ = 0.3, 5.0     # same filter as in pick_activity.py
G_TO_MM_S2 = 9810.0            # 1 g = 9810 mm/s^2

# --- Ultimaker 2 safety numbers (CONFIRM IN THE LAB, see the guide) ---
CENTRE_X, CENTRE_Y = 110.0, 110.0   # middle of the 223 x 223 mm bed
BED_MIN, BED_MAX = 20.0, 200.0      # never go outside this square
MAX_SPEED = 150.0                   # mm/s we allow (printer can do more)
MAX_ACCEL = 3000.0                  # mm/s^2 we allow


def band_pass(signal, lo=LOW_HZ, hi=HIGH_HZ, fs=FS):
    """Remove gravity / slow drift (below lo) and jitter (above hi)."""
    b, a = butter(4, [lo, hi], btype="band", fs=fs)
    return filtfilt(b, a, signal)


def acc_to_pos(acc, lo=LOW_HZ, hi=HIGH_HZ, fs=FS):
    """Acceleration (mm/s^2) -> position (mm), done in the frequency domain.

    Integrating twice in time makes the position drift away. In the frequency
    domain, integrating twice is just dividing each frequency by -(2*pi*f)^2,
    and we drop every frequency outside lo..hi, so there is no drift.
    """
    n = len(acc)
    f = np.fft.rfftfreq(n, 1 / fs)
    A = np.fft.rfft(acc)
    P = np.zeros_like(A)
    keep = (f >= lo) & (f <= hi)
    P[keep] = -A[keep] / (2 * np.pi * f[keep]) ** 2
    return np.fft.irfft(P, n)


def fade(n, fs=FS, seconds=1.0):
    """1 = full motion, ramps from 0 at start/end so the head starts and stops at rest."""
    w = np.ones(n)
    m = int(seconds * fs)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, m))
    w[:m], w[-m:] = ramp, ramp[::-1]
    return w


def main():
    p = argparse.ArgumentParser()
    p.add_argument("window", help="CSV from pick_activity.py (columns t, ax, ay in g)")
    p.add_argument("--size", type=float, default=30.0, help="max mm from centre (default 30)")
    p.add_argument("--slow", type=float, default=4.0, help="time stretch k (default 4)")
    p.add_argument("--hz", type=float, default=50.0, help="moves per second, 50 or 25")
    args = p.parse_args()

    if args.size > (BED_MAX - CENTRE_X):
        raise SystemExit(f"--size must be at most {BED_MAX - CENTRE_X:.0f} mm")

    # ---------- 1. Acceleration -> position ----------
    win = pd.read_csv(args.window)
    ax = win["ax"].to_numpy() * G_TO_MM_S2
    ay = win["ay"].to_numpy() * G_TO_MM_S2
    # Band-pass removes gravity (a constant ~ 0 Hz part) and sensor jitter.
    x = acc_to_pos(band_pass(ax))
    y = acc_to_pos(band_pass(ay))
    w = fade(len(x))
    x, y = x * w, y * w

    # ---------- 2. Scale to the printer ----------
    # s = amplitude scale: shrink so the biggest swing equals --size mm.
    s = args.size / max(np.abs(x).max(), np.abs(y).max())
    k = args.slow
    X, Y = CENTRE_X + s * x, CENTRE_Y + s * y

    # Keep every N-th sample if fewer moves per second were asked for.
    step = max(1, int(round(FS / args.hz)))
    X, Y = X[::step], Y[::step]
    dt = step / FS * k                 # real seconds per move on the printer

    # ---------- 3. Safety checks (simulation) ----------
    vx, vy = np.gradient(X, dt), np.gradient(Y, dt)
    speed = np.hypot(vx, vy)
    acc = np.hypot(np.gradient(vx, dt), np.gradient(vy, dt))
    print(f"Amplitude scale s = {s:.4f}   time stretch k = {k}")
    print(f"Replay acceleration = s / k^2 = {s / k**2:.5f} x original")
    print(f"Duration of the path on the printer: {len(X) * dt:.1f} s")
    print(f"Peak speed {speed.max():.1f} mm/s (limit {MAX_SPEED}),"
          f" peak acceleration {acc.max():.0f} mm/s^2 (limit {MAX_ACCEL})")
    problems = []
    if X.min() < BED_MIN or X.max() > BED_MAX or Y.min() < BED_MIN or Y.max() > BED_MAX:
        problems.append("path leaves the safe bed area")
    if speed.max() > MAX_SPEED:
        problems.append("too fast")
    if acc.max() > MAX_ACCEL:
        problems.append("acceleration too high")
    if problems:
        raise SystemExit("NOT SAFE: " + ", ".join(problems) +
                         ". Use a smaller --size or a bigger --slow. No file written.")
    print("Safety checks passed.")

    # ---------- 4. Write the G-code ----------
    os.makedirs("gcode", exist_ok=True)
    os.makedirs("results", exist_ok=True)
    base = os.path.splitext(os.path.basename(args.window))[0]
    out = os.path.join("gcode", f"{base}_size{args.size:g}_slow{k:g}.gcode")

    L = []
    L.append(f"; replay of {base}  s={s:.4f} k={k} size={args.size}mm hz={FS / step:g}")
    L.append("; MOTION ONLY: no heating, no extrusion, no Z moves")
    L.append("G21            ; millimetres")
    L.append("G90            ; absolute positions")
    L.append("G28 X0 Y0      ; home X and Y only (the bed / Z is not touched)")
    L.append(f"M201 X{MAX_ACCEL:.0f} Y{MAX_ACCEL:.0f} ; max acceleration")
    L.append(f"M204 S{MAX_ACCEL:.0f}      ; default acceleration")
    L.append(f"G1 X{CENTRE_X:.2f} Y{CENTRE_Y:.2f} F3000 ; go to bed centre")
    L.append("M400           ; wait until there")
    L.append("G4 P2000       ; pause 2 s")
    L.append("; sync marker: three short sharp X moves, 1 s apart")
    for _ in range(3):
        L.append(f"G1 X{CENTRE_X + 10:.2f} F6000")
        L.append(f"G1 X{CENTRE_X:.2f} F6000")
        L.append("G4 P1000")
    L.append("; path: one move per sample, feed rate sets the timing")
    prev_x, prev_y = CENTRE_X, CENTRE_Y
    for xi, yi in zip(X, Y):
        xi, yi = round(xi, 2), round(yi, 2)
        dist = np.hypot(xi - prev_x, yi - prev_y)
        if dist < 0.01:
            # no real movement: wait for the same time instead, so the timing stays right
            L.append(f"G4 P{dt * 1000:.0f}")
            continue
        feed = max(60.0, dist / dt * 60.0)      # mm/min = mm per second x 60
        L.append(f"G1 X{xi:.2f} Y{yi:.2f} F{feed:.0f}")
        prev_x, prev_y = xi, yi
    L.append("M400")
    L.append("G4 P1000")
    L.append(f"G1 X{CENTRE_X:.2f} Y{CENTRE_Y:.2f} F3000 ; back to centre")
    L.append("M400")
    L.append("M84            ; motors off")
    with open(out, "w") as fh:
        fh.write("\n".join(L) + "\n")
    print(f"Wrote {out}  ({len(L)} lines)")

    # ---------- 5. Plot the planned path ----------
    t = np.arange(len(X)) * dt
    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    axs[0].plot(X, Y, lw=0.8); axs[0].set_aspect("equal")
    axs[0].set_xlabel("X (mm)"); axs[0].set_ylabel("Y (mm)"); axs[0].set_title("Path seen from above")
    axs[1].plot(t, X - CENTRE_X, label="X"); axs[1].plot(t, Y - CENTRE_Y, label="Y")
    axs[1].set_xlabel("printer time (s)"); axs[1].set_ylabel("mm from centre"); axs[1].legend()
    axs[1].set_title(f"s={s:.3f}, k={k:g}")
    fig.tight_layout()
    png = os.path.join("results", "path_" + os.path.splitext(os.path.basename(out))[0] + ".png")
    fig.savefig(png, dpi=120)
    print(f"Saved plot {png}")


if __name__ == "__main__":
    main()
