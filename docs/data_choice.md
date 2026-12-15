# Data choice

- Dataset: WEAR, raw inertial 50 Hz, subject 22 (`sbj_22.csv`)
- Sensor: right wrist (`right_arm_acc_x`, `right_arm_acc_y`), unit g
- Activity: **jogging**
- Window: 25 s starting at t = 1025.7 s in the file (middle of the longest jogging bout)
- Saved as: `data/selected/jogging_sbj22_1025s.csv` (columns t, ax, ay)

## Why jogging
The stretching activities rank best for size, but their arm signals are small
(about 0.02 to 0.18 g) and barely repeat (autocorrelation 0.2 to 0.46), so a
replay would be a tiny wobble that is hard to see or measure.
Jogging repeats very clearly (autocorrelation 0.81 at a period of 0.82 s,
about 1.2 arm swings per second), which makes it easy to see in a demo and to
compare later. Its downside is strength (peak about 19,000 mm/s^2), so it must
be scaled down: s = 0.06 at k = 4, s = 0.10 at k = 2, s = 0.05 at k = 1.

Full ranking: `results/activity_ranking.csv`.
