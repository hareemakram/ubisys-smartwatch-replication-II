# Lab day 2 (14 December 2026): first replays with the watch

Three G-code files were replayed on the Ultimaker 2+ with a Bangle.js 1 taped flat on the print head.
The G-code was sent from a laptop over USB with Pronterface. The watch streamed its x, y, z acceleration
through the Espruino Web IDE, and the logs were saved as `data/replay/watch_replay1.csv` to `watch_replay3.csv`.

All three runs replay the same 25 s jogging window (WEAR subject 22, right wrist, from 1025.7 s; see
[data_choice.md](data_choice.md)). They differ in path size (s) and slowdown (k). The acceleration on the
printer is the original acceleration times s / k².

## Overall result
| Run | Settings | Strength vs original | Watch x vs printer X | Watch y vs printer −Y |
|---|---|---|---|---|
| REPLAY1 | size 30, 4x slower | 1/267 | r ≈ 0 (not visible) | r ≈ 0 |
| REPLAY2 | size 50, 2x slower | 1/40 | r = 0.47 | r = 0.30 |
| REPLAY3 | size 25, real speed | 1/20 | **r = 0.70** | **r = 0.59** |

**Short version:** REPLAY1 was too weak for the watch to detect. REPLAY2 worked on the X axis.
REPLAY3 worked on both axes, gave the best match, and showed the jogging rhythm (arm swing at 1.24 Hz, steps at 2.48 Hz).

![Original jogging vs watch on the printer, REPLAY3](../results/original_vs_watch_replay3.png)

## REPLAY1 (size 30, 4x slower): too weak to detect
Figure: [replay1_comparison.png](../results/replay1_comparison.png), made by `replicator/compare_replay.py`.

- The printer ran the whole path, and the watch shows the motion stopping at the same moment Pronterface reported the end of the print.
- At s / k² = 0.06 / 16 = 1/267, the jogging became about 0.005 g on the printer. That is as small as the watch's own noise at rest,
  and 5x smaller than the printer's own vibration during the run (0.025 g).
- Watch and plan do not match (r between −0.13 and +0.09 for every axis pair). The planned peaks at 0.31 and 0.62 Hz are hidden in the vibration.
- The watch logger was started about 20 s after the print, so it missed the start of the run and the 3 sync moves.

## REPLAY2 (size 50, 2x slower): X axis works
Figure: [replay2_comparison.png](../results/replay2_comparison.png), made by `replicator/compare_replays.py`.

- The whole run was recorded: homing, the 3 sync moves, and the 50 s path, which starts at 46.3 s on the watch clock. The printer ran about 1% slower than planned.
- Watch x follows planned X: r = 0.47 (0.54 in the 0.4 to 1.6 Hz band), at the right size (ratio 1.08).
- The watch's x spectrum has a peak at 0.62 Hz, the arm swing (1.24 Hz ÷ 2).
- Watch y matches planned Y with the sign flipped (r = −0.30). The printer's vibration is strongest on y and z, so the Y match is weaker.

## REPLAY3 (size 25, real speed): best run
Figure: [replay3_comparison.png](../results/replay3_comparison.png), made by `replicator/compare_replays.py`.

- Homing at about 22 s, the 3 sync moves at 28.1, 29.4 and 30.7 s, then the 25 s path from 32.0 to 57.3 s. Again the path took 1% longer than planned.
- Watch x vs printer X: **r = 0.70**. Watch y vs printer Y (sign flipped): **r = 0.59**. The curves rise and fall together almost swing for swing.
- The watch's waves are a bit smaller than planned (about 2/3 on X, under half on Y). A likely cause is that the printer rounds off the fastest moves and the watch samples slowly; this has not been checked yet.
- Both jogging peaks show up in the watch at the real frequencies: arm swing **1.24 Hz** on x and steps **2.48 Hz** on y.

## Setup findings
- **Axis mapping:** printer X = watch +x, printer Y = watch −y.
- **Watch tilt:** the watch lay almost flat, tilted about 19° (gravity x −0.01, y −0.31, z −0.95 g). Its resting tilt shifted slightly during homing in REPLAY3, so it should be fixed more firmly.
- **Sample rate:** the watch logged at 12.5 Hz instead of 50 Hz, even with `powerSave:false`. This is enough for the jogging rhythm (below 6.25 Hz) but not for fine detail.
- **Timing:** the printer ran each path about 1% slower than the G-code planned.

## Next steps
1. Start the watch logger before pressing Print.
2. Get the watch to sample at 50 Hz.
3. Repeat REPLAY3 several times to measure the spread of r.
4. Test an amplitude between REPLAY2 and REPLAY3, and check why the watch's waves come out smaller than planned.

## How to reproduce the figures
```bash
pip install -r requirements.txt
python replicator/compare_replay.py      # REPLAY1 -> results/replay1_comparison.png
python replicator/compare_replays.py     # REPLAY2, REPLAY3 -> results/replay2/3_comparison.png
python replicator/original_vs_watch.py   # results/original_vs_watch_replay3.png
```
