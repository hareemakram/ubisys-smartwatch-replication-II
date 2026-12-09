Smartwatch motion replay on a 3D printer
Dec 6, 2026 · @reem
## Summary
The project is now a two-person job for Hareem Akram and Joel Zoleko: take one activity's wrist accelerometer recording from the WEAR dataset, turn its x and y signals into a 2D path, and make a 3D printer move a watch along that path so the watch measures the same motion again. Hareem leads the data and code side and Joel the printer and watch side (see Who does what). The midterm is the week of 21 December 2026 and the final the week of 1 February 2027.
What changed from the original three-person plan ([PROJECT_PLAN.md](https://github.com/Joel-Zoleko/ubisys-smartwatch-replication-II/edit/main/docs/PROJECT_PLAN.md)):
- **No own recordings.** The input is an existing CSV from the [WEAR Dataset](https://ubi29.informatik.uni-siegen.de/wear_dataset/), not data recorded with our watch app.
- **One activity, x and y only.** The professor asked for one set of x,y series for one activity. The z axis and multi-activity support are out of scope.
- **No printing.** The printer is only a motion stage. The nozzle and bed stay cold.
- **Watch on the print head.** The watch is strapped to the print head, which moves in X and Y.
- **Position-based method.** The old plan's main method was a rhythm-only approximation. The new task asks to reproduce the series itself, so the main method is now acceleration to position (with drift correction), which the old plan had as its stretch goal.
- **Noise is optional.** User-defined noise was in the original brief but not in the professor's new instruction. It moves to nice-to-have until confirmed.
## Hardware decisions
The professor confirmed the watch, the printer and that the holder is ours to make; where the program runs is left open.
| Item	| Decision	| What it means for the plan |
|---|---|---|
| Watch	| Bangle.js 1	| Same watch family as the WEAR recordings, so axes and units (g) line up closely |
| Printer	| Ultimaker 2	| 223 × 223 × 205 mm build volume, travel up to 350 mm/s, runs files stand-alone from an SD card ([user manual](https://um-support-files.ultimaker.com/manuals/user-manual/UM2/Ultimaker%202%20-%20User%20manual%20EN%20v2.1.pdf)) |
| Watch holder	| We 3D print it	| Design and print it in week 2, before the first watch tests |
| Where the program runs	| Not decided	| Recommendation below: laptop plus SD card

**Laptop or microcontroller.** Run the Python pipeline on the laptop and play the finished G-code from the printer's SD card. The processing happens once, offline, and the Ultimaker 2 already has its own controller that executes the moves, so a microcontroller would add work without making the replay better. If the course expects a microcontroller part (the slides stress microcontroller work for self-proposed projects), the add-on with the least risk is a Raspberry Pi that streams the file to the printer over USB as a plug-and-go box, built only after the main result works.

**Watch holder.** Measure the Bangle.js 1 body and the Ultimaker 2 print head. Model a cradle that holds the watch flat with its edges parallel to X and Y, fastens to the head with screws or zip ties, and keeps the nozzle and fans clear. OpenSCAD, Tinkercad or Fusion all work. Print it in PLA on the same Ultimaker 2 as a normal print, separate from the cold replay runs. Keep it light, because extra mass on the head makes fast moves less accurate, and plan for two print iterations.
## Who does what
The split follows the original roles: Hareem owns the data and Python pipeline, Joel owns the printer, holder and watch. Both work on testing, results and slides, and both should commit regularly because the GitHub page is graded.
| Area	| Owner	| Main outputs |
|---|---|---|
| Activity choice and preprocessing (Steps 1 and 2)	| Hareem	| Ranking notebook, `data_choice.md`, `preprocess.py` |
| G-code generator (Step 3)	| Hareem	| `to_gcode.py`, files in `gcode/` |
| Printer setup, limits, dry runs	| Joel	| Printer limits noted in docs, dry-run videos |
| Watch holder	| Joel	| Holder model file and printed holder |
| Bangle.js 1 logger app	| Joel	| `watch/` app, recordings in `data/replay/` |
| Comparison and metrics (Step 4)	| Hareem	| `compare.py`, plots and metrics in `results/` |
| Questions to the professor, README, slides, demo video	| Both    | Midterm and final presentations |

The lab meetup is every Tuesday, so all printer and watch work is planned for Tuesdays: 8 December (measure the print head and watch, check the printer's SD card and limits, ask the professor the open questions in person) and 15 December (first cold dry run, the last lab day before the midterm). Code and analysis happen between lab days, so each Tuesday starts with a G-code file ready to run.
## How the system works
The whole project is one pipeline of five steps, all in Python except the printer run and the watch logger.
[embedded content: pipeline · 5 steps, 1 tuning loop]
Steps 1 to 3 run on a laptop and can be finished before any lab time. Steps 4 and 5 need the printer and a watch, and the comparison feeds back into the scaling and filter settings of Step 2.
## Step 1: Pick the activity and file
Pick by measurement, not by name: the right activity is the one whose wrist motion fits on the printer bed at a speed the printer can follow. Do this in a notebook in the first two days.
**What the dataset holds.** [The 50 Hz folder](https://ubi29.informatik.uni-siegen.de/wear_dataset/raw/inertial/50hz/) has one CSV per subject, `sbj_0.csv` to `sbj_23.csv`, 22 to 46 MB each. According to the [WEAR paper](https://arxiv.org/html/2304.05088v4), four Bangle.js watches sat on both wrists and both ankles in a fixed orientation, sampling 3-axis acceleration at 50 Hz with a ±8 g range. Each participant did 18 workout activities (running, stretching and strength exercises) for about 90 seconds each, and gaps between activities carry a NULL label. Read the CSV header before writing any code; expect one column per limb and axis (such as `right_arm_acc_x`) plus a `label` column.
**How to choose.**
1. Load one subject file (start with a small one, such as `sbj_22.csv`, 22 MB) and list the labels and how many seconds each has.
2. Use one wrist only (right arm unless that column looks noisy) and only its x and y columns.
3. For each activity, band-pass x and y (0.3 to 5 Hz), then compute the dominant frequency f and the RMS acceleration a.
4. Estimate the motion size a sinusoid would need: displacement ≈ a / (2πf)². Rank activities by how well that fits half the bed width and the printer's acceleration limit.
5. Prefer slow, mostly in-plane, repetitive arm motion. Stretching activities (shoulder or triceps stretches) are good first candidates. Jogging is a good second candidate because it is strongly periodic, but it has high accelerations and will need scaling.
6. Cut a clean 20 to 30 second window from the middle of one activity bout, away from the NULL boundaries. Save it as `data/selected/<activity>_sbj<N>_<start>s.csv` with columns `t, ax, ay` (in g) and write down the subject, activity, start time and reason in `docs/data_choice.md`.
The exact activity is a choice worth confirming with the professor once the ranking is done (see Open questions).
## Step 2: Preprocess acceleration into a printable path
The output of this step is a list of (t, X, Y) points in millimetres that stays inside the bed and the printer's speed and acceleration limits. Each stage below is one function in `replicator/preprocess.py`, with a plot saved after each one.
1. **Convert units.** Multiply by 9810 to go from g to mm/s². Check that the time column is evenly spaced at 20 ms; resample if not.
2. **Remove gravity.** A wrist watch sees gravity spread over x, y and z depending on arm angle. Estimate it as a slow-moving component (a 4th-order Butterworth low-pass at about 0.3 Hz, run forward and backward with `filtfilt`) and subtract it. Without a gyroscope this cannot be separated perfectly; slow arm rotations will be lost with it, which is acceptable and worth stating in the report.
3. **Filter.** Band-pass the result at about 0.3 to 5 Hz. The upper limit removes sensor noise and motion the printer cannot follow. Tune both edges after looking at the spectrum of the chosen activity.
4. **Integrate to position, with drift correction.** Double integration turns any small offset into a growing drift. Use frequency-domain integration: take the FFT of each band-passed axis, divide by −(2πf)², zero everything outside the pass band, and transform back. This gives a zero-mean position that does not drift. As a cross-check, also integrate in the time domain (cumulative trapezoid, high-pass after each integration) and confirm both paths look alike.
5. **Taper the ends.** Apply a short fade-in and fade-out (about 1 s) so the path starts and ends at rest at the bed centre.
6. **Scale to the printer.** Two scale factors set the trade-off. An amplitude factor s shrinks the path to fit the bed; a time factor k slows playback down. Replay acceleration is then s / k² times the original. Pick s first so the path fits the bed with a margin, keep k = 1 if the printer's acceleration and speed limits allow it, and raise k only when they do not. Save s and k with the G-code: the validation divides by them.
7. **Check limits in simulation.** Differentiate the final path twice and assert that peak speed and peak acceleration stay under the configured limits and that every point is inside the bed with a 10 mm margin. Plot original versus recomputed acceleration; they should match up to the s / k² factor.

$$
a_{\text{replay}}(t) = \frac{s}{k^{2}} \; a_{\text{orig}}\!\left(\frac{t}{k}\right)
$$

## Step 3: Generate G-code with timed moves
G-code has no timestamps, so timing comes from feed rates: each 20 ms sample becomes one short `G1` move whose speed makes it last exactly 20 ms. `replicator/to_gcode.py` writes the file.
- **Header.** Home (`G28`), absolute positioning (`G90`), millimetre units (`G21`), set the motion limits the path was planned for (`M201` max acceleration, `M204` default acceleration, `M203` max feed rate), then move to the bed centre at a safe Z height and wait (`M400`). No temperature commands at all, so nothing heats.
- **Sync marker.** Before the path, make three short, sharp X moves with 1 s pauses (`G4 P1000`). These show up as clear spikes in the watch recording and are used to line up the replay with the original in Step 4.
- **Path.** One line per sample: `G1 X.. Y.. F..` where F = segment length / 0.02 s × 60 (mm/min), times 1/k if slowed down. Clamp F to a small minimum so near-zero segments do not stall. Round to 0.01 mm.
- **Footer.** Pause, return to centre, `M400`, `M84` to release the motors.
- **Planner effects.** Firmware smooths corners (jerk or junction deviation) and looks ahead a limited number of moves, so real timing will differ slightly. If 50 moves per second stutter, downsample the path to 25 Hz and test again. Run the file from the printer's own storage (USB stick or SD) rather than streaming over USB to avoid buffer gaps.
- **Dry runs first.** Open the file in a G-code viewer to check the path shape and estimated duration. Then run it on the printer with no watch, first with k = 4 (four times slower) and an amplitude of half, then at the target settings.
On the Ultimaker 2, copy the file to the SD card and start it from the printer's menu. Its firmware is a Marlin variant, so the `M201` and `M204` lines should apply, but read back the active limits over USB (for example with Pronterface and `M503`) before trusting them. Keep the path inside about X and Y 20 to 200 mm. Leave out the `;FLAVOR:UltiGCode` header that Cura adds for this printer, because in that mode the printer runs its own heat-up sequence; write plain Marlin-style G-code and watch the first run to confirm nothing heats.
```gcode
; replay: <activity>, sbj<N>, window <start>s, s=0.40, k=1.0
G21
G90
G28
M201 X3000 Y3000
M204 S3000
G1 Z20 F600
G1 X110 Y110 F6000
M400
; sync marker
G1 X130 F12000
G1 X110 F12000
G4 P1000
; ... two more
; path: one line per 20 ms sample
G1 X110.00 Y110.00 F60
G1 X110.42 Y109.87 F1314
; ...
M400
M84
```
## Step 4: Validate with the watch on the print head
The replay counts as a success when the watch's recorded x and y acceleration, after the same filtering and the s / k² correction, matches the original window in shape and rhythm.
- **Mounting.** Fit the watch into the printed holder on the Ultimaker 2 print head, screen up, so its x and y axes line up with the printer's X and Y. Keep cables and the strap clear of the frame and of the end stops. Since the head only translates, gravity stays on the watch's z axis and x and y see only the motion.
- **Axis check.** Run a calibration file: 5 slow X moves, pause, 5 slow Y moves. Confirm which watch axis responds to which printer axis and with which sign, and fix the mapping in code before any real run.
- **Recording.** Use a small Espruino app on the Bangle.js 1 that logs `t, x, y, z` from `Bangle.on('accel', ...)` at 50 Hz (`Bangle.setPollInterval(20)`) to a file in Storage, started by a button press before the G-code starts. Download the file through the Espruino Web IDE into `data/replay/`. If the watch's sample rate drifts (the WEAR authors saw about 48 Hz), resample by timestamp to exactly 50 Hz.
- **Comparison** (`replicator/compare.py`):
1. Apply the same gravity removal and band-pass as in Step 2.
2. Divide by s / k² and stretch time by 1/k.
3. Find the sync spikes, then fine-align with cross-correlation.
4. Compute per axis: Pearson correlation, normalised RMSE, dominant-frequency error, and peak-amplitude ratio. Also integrate the recording back to position and overlay it on the planned path.
5. Save overlay plots for x and y, a spectrum plot, and a one-row metrics table in `results/`.

| Metric | Target | Why |
|---|---|---|
| Dominant frequency error | Under 5% | Rhythm is the most visible property of the motion |
| Pearson r, x and y | Above 0.8 | Shape matches after alignment |
| Normalised RMSE | Under 0.5 | Overall size of the error |
| Peak amplitude ratio | 0.8 to 1.2 | Strength matches after scaling |

These targets are starting points to propose to the professor, not fixed requirements. Run each configuration three times and report the spread.
## Milestones
The midterm goal is a filmed printer replay of the chosen window, even if it is slowed down and not yet validated with the watch. Watch validation and tuning follow in January.
[embedded content: milestones · Dec 7 2026 to Feb 1 2027]
| Milestone    | Done when |
|---|---|
| Pick activity	| Activity ranking plot and `docs/data_choice.md` committed |
| Preprocess to path	| Planned path passes the bed, speed and acceleration checks in simulation | 
| G-code, dry runs	| Printer runs the file cold without the watch; video recorded; first holder printed |
| Midterm	| Slides show data choice, pipeline, path plots and the replay video |
| First watch replay	| Watch recording of a replay downloaded and aligned with the original |
| Tune and measure	| Metrics table for at least two settings of s and k, three runs each |
| Polish, video, slides	| README explains how to run everything; final video and slides ready |

The slide deck lists the final presentation as the week of 01.02.2026; this plan reads that as February 2027, the end of the winter semester.
## Getting started: first week (7 to 13 December)
By the end of the first week there should be a chosen data window, a working path from CSV to a checked G-code file, and one cold dry run on the printer. Everything goes into the repo in small commits, because the GitHub page is graded at the midterm and the final.

**Set up (day 1)**
```bash
git clone https://github.com/Joel-Zoleko/ubisys-smartwatch-replication-II.git
cd ubisys-smartwatch-replication-II
python -m venv .venv && source .venv/bin/activate
pip install numpy pandas scipy matplotlib jupyter
mkdir -p data/raw data/selected data/replay notebooks
echo "data/raw/" >> .gitignore
curl -o data/raw/sbj_22.csv https://ubi29.informatik.uni-siegen.de/wear_dataset/raw/inertial/50hz/sbj_22.csv
```
Checklist
- [ ] Update the repo README and `docs/PROJECT_PLAN.md` for the solo scope (one person, WEAR data, x and y only, no printing)
- [ ] Ask the professor the remaining open questions below, and measure the print head and the Bangle.js 1 for the holder
- [ ] Book time on the Ultimaker 2, check it has an SD card, and read its motion limits over USB
- [ ] Download one or two subject files into `data/raw/` (kept out of git)
- [ ] Notebook `01_explore.ipynb`: header, labels, seconds per activity, plots of right-wrist x and y
- [ ] Rank activities by frequency and needed displacement (Step 1) and pick one window
- [ ] Save the window to `data/selected/` and write `docs/data_choice.md`
- [ ] `preprocess.py`: gravity removal, band-pass, frequency-domain integration, scaling, limit check
- [ ] `to_gcode.py`: header, sync marker, timed path, footer; check the file in a G-code viewer
- [ ] First cold dry run on the printer without the watch, slowed down (k = 4), filmed on a phone
- [ ] Open GitHub Issues for each milestone and close them as work lands

**Starter code for the core of Step 2**
```python
import numpy as np, pandas as pd
from scipy.signal import butter, filtfilt

FS = 50.0

def band_pass(a, lo=0.3, hi=5.0, fs=FS):
    b, c = butter(4, [lo, hi], btype="band", fs=fs)
    return filtfilt(b, c, a)

def acc_to_pos(a_mm_s2, lo=0.3, hi=5.0, fs=FS):
    n = len(a_mm_s2)
    f = np.fft.rfftfreq(n, 1 / fs)
    A = np.fft.rfft(a_mm_s2)
    P = np.zeros_like(A)
    keep = (f >= lo) & (f <= hi)
    P[keep] = -A[keep] / (2 * np.pi * f[keep]) ** 2
    return np.fft.irfft(P, n)

win = pd.read_csv("data/selected/window.csv")  # t, ax, ay in g
x = acc_to_pos(band_pass(win.ax.values * 9810))
y = acc_to_pos(band_pass(win.ay.values * 9810))
```
## Risks
| Risk    | Mitigation |
| --- | --- |
| Human wrist accelerations exceed what the printer can do	| Pick a slow activity; scale amplitude (s) and, if needed, time (k); report the factors honestly |
| The printer firmware ignores acceleration settings or smooths the path	| Measure the real limits with test moves; downsample to 25 Hz; compare planned and recorded motion |
| The printed holder loosens or tilts the watch    | Thick PLA walls plus zip ties; run the axis calibration file at the start of every session |
| Gravity removal also removes slow real motion	| Keep the cut-off low (about 0.3 Hz); state the limit in the results |
| Watch comes loose or the head hits the frame	| Firm mount, bed limits checked in code, slow first runs, hand on the power switch |
| Two people, little slack before the midterm	| Week 1 and 2 aim only at one working, filmed replay; everything else is optional |
## Open questions for the professor
Answered: Bangle.js 1 for the watch, Ultimaker 2 for the printer, and the holder is ours to 3D print. Still open:
1. Laptop or microcontroller: is a laptop plus SD card acceptable, or does grading expect a microcontroller part?
2. Is any activity preferred, or is the choice free if it is justified?
3. Is slowing the replay down (time scaling) acceptable, or must it play at real speed with smaller amplitude only?
4. Is user-defined noise still part of the task?
5. Which success measure matters most: rhythm, shape, or a numeric error?
## Repository layout
```text
data/raw/          WEAR subject CSVs (git-ignored, too large)
data/selected/     the chosen x,y window, small enough to commit
data/replay/       watch recordings from replays
notebooks/         exploration and activity ranking
replicator/        preprocess.py, to_gcode.py, compare.py
gcode/             generated files, one per configuration
results/           plots and metrics tables
watch/             Espruino logging app
docs/              plan, data choice, meeting notes, slides
```
## Sources
- [WEAR raw inertial data, 50 Hz](https://ubi29.informatik.uni-siegen.de/wear_dataset/raw/inertial/50hz/) (file list and sizes)
- [WEAR project page](https://mariusbock.github.io/wear/) (Bangle.js watches on wrists and ankles, 50 Hz, ±8 g)
- [WEAR paper, arXiv 2304.05088](https://arxiv.org/html/2304.05088v4) (90 s per activity, NULL label, resampling)
- [Project repository](https://github.com/Joel-Zoleko/ubisys-smartwatch-replication-II) and the earlier PROJECT_PLAN.md
- Course slides, Ubiquitous Systems Lab weeks 1a and 1b (dates, grading, project brief)
