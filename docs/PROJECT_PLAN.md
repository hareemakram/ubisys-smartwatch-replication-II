# Smartwatch motion replay on a 3D printer

Hareem Akram ([@hareemakram](https://github.com/hareemakram)) and Joel Zoleko ([@Joel-Zoleko](https://github.com/Joel-Zoleko)) · Ubiquitous Systems Lab, University of Siegen, Winter Semester 2026/27 · last updated 15 Dec 2026

## Summary
This is a two-person project by Hareem Akram and Joel Zoleko: take one activity's wrist accelerometer recording from the WEAR dataset, turn its x and y signals into a 2D path, and make a 3D printer move a Bangle.js watch along that path so the watch measures the same motion again. The chosen activity is **jogging** (subject 22, right wrist; see [data_choice.md](data_choice.md)). The midterm is the week of 21 December 2026 and the final the week of 1 February 2027.

**Status (15 December 2026):** the activity is chosen, the pipeline from WEAR data to G-code works, and three replays were run on the printer with the watch on the print head (lab day 2, 14 December). The best run (REPLAY3, real speed) matched the planned motion with r = 0.70 on X and r = 0.59 on Y, and showed the jogging rhythm at 1.24 Hz and 2.48 Hz. See [lab_day_2_results.md](lab_day_2_results.md).

What changed from the original plan ([earlier PROJECT_PLAN.md](https://github.com/hareemakram/ubisys-smartwatch-replication-II/blob/1f8644a/docs/PROJECT_PLAN.md)):
- **No own recordings as input.** The input is an existing CSV from the [WEAR Dataset](https://ubi29.informatik.uni-siegen.de/wear_dataset/). The watch is only used to measure the replay.
- **One activity, x and y only.** The professor asked for one set of x,y series for one activity. The z axis and multi-activity support are out of scope.
- **No printing.** The printer is only a motion stage. No heating, no extrusion and no Z moves.
- **Watch on the print head.** The watch is taped flat on the print head, which moves in X and Y. No separate holder is needed.
- **Position-based method.** The path comes from turning acceleration into position (with drift-free integration), not from a rhythm-only approximation.
- **Noise is optional.** User-defined noise was in the original brief but not in the professor's new instruction. It stays a nice-to-have until confirmed.

## Hardware and setup
| Item	| Decision	| Notes |
|---|---|---|
| Watch	| Bangle.js 1	| Same watch family as the WEAR recordings, so axes and units (g) line up closely |
| Printer	| Ultimaker 2+	| 223 × 223 mm bed; used only as a motion stage |
| Watch mounting	| Taped flat on the print head, no holder	| Measured tilt about 19°; axis mapping printer X = watch +x, printer Y = watch −y |
| Where the program runs	| Laptop	| The Python scripts run on the laptop. The G-code is sent to the printer over USB with Pronterface (no SD card was available) |
| Watch recording	| Espruino Web IDE	| The watch streamed its x, y, z acceleration to the IDE console over Bluetooth; the log was saved as CSV (see [`watch/`](../watch/README.md)) |

## Team roles
Hareem Akram ([@hareemakram](https://github.com/hareemakram)) leads the data, code, printer and watch work. Joel Zoleko ([@Joel-Zoleko](https://github.com/Joel-Zoleko)) covers research and background, and repeat testing and future runs. Both present the midterm and final presentations.
| Role	| Responsible for	| Main outputs	| Member |
|---|---|---|---|
| Data and preprocessing (Steps 1 and 2)	| Activity choice, WEAR data, path planning	| `replicator/pick_activity.py`, `docs/data_choice.md`	| Hareem Akram |
| G-code generation (Step 3)	| Window to path to G-code, safety limits	| `replicator/make_gcode.py`, files in `gcode/`	| Hareem Akram |
| Printer and hardware	| Printer setup, mounting the watch, sending G-code, safety	| Replay runs and videos	| Hareem Akram |
| Watch and recording	| Bangle.js 1 streaming during replays	| Recordings in `data/replay/`	| Hareem Akram |
| Testing and comparison (Step 4)	| Planned vs measured motion, metrics, plots	| `replicator/compare_replay.py`, `compare_replays.py`, `original_vs_watch.py`, plots in `results/`	| Hareem Akram |
| Research and background	| WEAR dataset, related work, why the replay works (scaling, filtering, printer limits)	| Background slides, notes in `docs/`	| Joel Zoleko |
| Testing and future runs	| Repeat runs, improvements before the final (such as a faster sampling rate or another activity)	| Repeat-run results in `results/`, list of improvements	| Joel Zoleko |
| Documentation	| README, plan, slides, videos	| Repository docs and slide deck	| Hareem Akram |
| Presentation	| Midterm and final presentations	| Both presentations	| Hareem Akram and Joel Zoleko |

## How the system works
The project is one pipeline of five steps.
1. Pick the activity and data window (`replicator/pick_activity.py`)
2. Turn acceleration into a printable path (`replicator/make_gcode.py`)
3. Write G-code with timed moves (`replicator/make_gcode.py`)
4. Replay on the printer with the watch on the print head
5. Compare the watch recording with the planned motion and the original (`replicator/compare_replays.py`)

Steps 1 to 3 run on the laptop before lab time. Steps 4 and 5 need the printer and the watch, and the comparison feeds back into the size and speed settings for the next run.

## Step 1: Pick the activity and window
**The data.** [The 50 Hz folder](https://ubi29.informatik.uni-siegen.de/wear_dataset/raw/inertial/50hz/) has one CSV per subject, `sbj_0.csv` to `sbj_23.csv`. According to the [WEAR paper](https://arxiv.org/html/2304.05088v4), four Bangle.js watches sat on both wrists and both ankles, sampling 3-axis acceleration at 50 Hz with a ±8 g range. The columns are `sbj_id`, `{right_arm,right_leg,left_leg,left_arm}_acc_{x,y,z}` and `label`; there is no time column, so time = row number / 50.

**What `pick_activity.py` does.** It loads one subject file (subject 22 was used), band-passes the right-wrist x and y signals at 0.3 to 5 Hz, and for every activity computes the main rhythm, the peak acceleration and the motion size the printer would need. It saves the table to `results/activity_ranking.csv`. With `--activity` it cuts a 25 s window from the middle of the longest bout of that activity and saves it to `data/selected/` with columns `t, ax, ay` (in g).

**Choice.** The stretching activities ranked best for size, but their arm signals are small and barely repeat. **Jogging** repeats very clearly (arm swing at 1.24 Hz, steps at 2.48 Hz), so it was chosen. The window starts at 1025.7 s in `sbj_22.csv`. Reasons and numbers: [data_choice.md](data_choice.md). Comparison plots of all activities: `results/fig1_all_activities.png`, `fig2_raw_comparison.png`, `fig3_pipeline.png`.

## Step 2: Turn acceleration into a printable path
`make_gcode.py` does this in a few stages:
1. **Convert units:** multiply by 9810 to go from g to mm/s².
2. **Remove gravity and jitter:** a 4th-order Butterworth band-pass at 0.3 to 5 Hz (run forward and backward with `filtfilt`). Gravity and slow drift sit below 0.3 Hz, so they are removed; slow arm rotations are lost with them.
3. **Integrate to position without drift:** in the frequency domain, divide each frequency by −(2πf)² and drop everything outside 0.3 to 5 Hz. This gives a zero-mean position that does not drift.
4. **Fade the ends:** a 1 s fade-in and fade-out so the head starts and stops at rest at the bed centre.
5. **Scale to the printer:** the amplitude factor s is chosen so the largest swing equals `--size` mm; the time factor k (`--slow`) slows the replay down. The replay acceleration is then s / k² times the original.
6. **Check limits:** the script computes peak speed and acceleration and refuses to write a file if the path leaves the safe area (X and Y 20 to 200 mm), goes faster than 150 mm/s or accelerates more than 3000 mm/s².

$$
a_{\text{replay}}(t) = \frac{s}{k^{2}} \; a_{\text{orig}}\!\left(\frac{t}{k}\right)
$$

## Step 3: Write G-code with timed moves
G-code has no timestamps, so timing comes from feed rates: each 20 ms sample (times k) becomes one `G1` move whose speed makes it last exactly that long.
- **Header:** `G21`, `G90`, home X and Y only (`G28 X0 Y0`; Z is never touched), set acceleration limits (`M201`, `M204`), move to the bed centre (110, 110) and pause. No temperature commands, so nothing heats.
- **Sync marker:** three sharp 10 mm X moves, 1 s apart. They show up clearly in the watch recording and are used to line up the run.
- **Path:** one `G1 X.. Y.. F..` per sample, rounded to 0.01 mm. If a sample does not move, a `G4` pause of the same length keeps the timing.
- **Footer:** pause, back to centre, `M400`, `M84` (motors off).

Files in `gcode/`:
| File | What it does |
|---|---|
| `TEST1.gcode` | Slow 40 mm square, twice: a first safety test of the motion |
| `REPLAY1.gcode` | Jogging, size 30 mm, 4x slower (s = 0.06, k = 4, strength 1/267) |
| `REPLAY2.gcode` | Jogging, size 50 mm, 2x slower (s = 0.10, k = 2, strength 1/40) |
| `REPLAY3.gcode` | Jogging, size 25 mm, real speed (s = 0.05, k = 1, strength 1/20) |

The files were sent from the laptop over USB with Pronterface (COM3, 250000 baud). Each path ran about 1% slower than planned.

## Step 4: Replay with the watch on the print head
- **Mounting:** the watch was taped flat on the print head, screen up. Its tilt was about 19°. Axis mapping found from the data: printer X = watch +x, printer Y = watch −y.
- **Recording:** the watch streamed `time, x, y, z` from `Bangle.on('accel', ...)` to the Espruino Web IDE console. The log was copied into a CSV in `data/replay/`. The watch sampled at 12.5 Hz instead of 50 Hz, even with `Bangle.setOptions({powerSave:false})` and `Bangle.setPollInterval(20)`.
- **Order:** start the watch stream first, then start the G-code, so the sync moves are recorded.

## Step 5: Compare
`compare_replay.py` (REPLAY1) and `compare_replays.py` (REPLAY2 and REPLAY3) put the watch recording on an even time grid, find the path start from the sync moves, band-pass both signals, and compute the correlation r between watch x and planned X, and between watch y and planned −Y, plus the spectra. `original_vs_watch.py` scales the REPLAY3 recording back up by 1/s and plots it over the original jogging data.

| Run | Settings | Strength vs original | Watch x vs printer X | Watch y vs printer −Y |
|---|---|---|---|---|
| REPLAY1 | size 30, 4x slower | 1/267 | r ≈ 0 (too weak to detect) | r ≈ 0 |
| REPLAY2 | size 50, 2x slower | 1/40 | r = 0.47 | r = 0.30 |
| REPLAY3 | size 25, real speed | 1/20 | **r = 0.70** | **r = 0.59** |

Full write-up: [lab_day_2_results.md](lab_day_2_results.md).

**Targets for the final** (to propose to the professor):
| Metric | Target | Now (REPLAY3) |
|---|---|---|
| Dominant frequency error | Under 5% | Both peaks (1.24 and 2.48 Hz) found at the right frequency |
| Pearson r, x and y | Above 0.8 | 0.70 and 0.59 |
| Peak amplitude ratio | 0.8 to 1.2 | About 0.67 on X, under 0.5 on Y |
| Repeatability | Three runs per setting | One run per setting so far |

## Milestones
| Milestone | Done when | Status |
|---|---|---|
| Pick activity	| Activity ranking and `docs/data_choice.md` committed | Done |
| Path and G-code	| Path passes the bed, speed and acceleration checks | Done |
| First replays	| Printer runs the files with the watch on the print head | Done (14 Dec) |
| First watch comparison	| Watch recording aligned with the planned motion | Done (14 Dec) |
| Midterm	| Slides show data choice, pipeline, path plots, replay videos and results | Week of 21 Dec |
| Repeat and improve	| 50 Hz sampling, repeat runs, metrics for at least two settings, three runs each | January |
| Final	| README explains how to run everything; final video and slides ready | Week of 1 Feb |

The slide deck lists the final presentation as the week of 01.02.2026; this plan reads that as February 2027, the end of the winter semester.

## Checklist
- [x] Update the repo README and `docs/PROJECT_PLAN.md` for the current scope (WEAR data, x and y only, no printing)
- [x] Ask the professor which watch and printer to use, and whether a holder is needed
- [x] Download subject 22 from the WEAR dataset into `data/raw/` (kept out of git)
- [x] Rank activities by rhythm and needed motion size, and pick one window (`pick_activity.py`)
- [x] Save the window to `data/selected/` and write `docs/data_choice.md`
- [x] Turn acceleration into a path: band-pass, frequency-domain integration, fade, scaling, limit checks (`make_gcode.py`)
- [x] Write G-code: header, sync marker, timed path, footer (`make_gcode.py`)
- [x] Run the replays on the printer with the watch on the print head (REPLAY1 to 3) and film them
- [x] Compare the watch recordings with the planned motion (`compare_replay.py`, `compare_replays.py`)
- [ ] Ask the professor the remaining open questions below
- [ ] Get the watch to sample at 50 Hz
- [ ] Repeat REPLAY3 several times and report the spread
- [ ] Find out why the measured waves are smaller than planned
- [ ] Prepare the midterm slides

## Risks
| Risk    | Mitigation |
| --- | --- |
| Human wrist accelerations exceed what the printer can do	| Scale amplitude (s) and, if needed, time (k); report the factors honestly |
| A replay too weak for the watch to see (REPLAY1)	| Keep s / k² at about 1/40 or stronger; real speed works best |
| The watch samples slower than planned (12.5 Hz)	| Enough for the jogging rhythm; fix before looking at fine detail |
| The printer rounds off fast moves	| Compare planned and measured size; try 25 moves per second |
| The watch loosens or tilts on the print head	| Tape it firmly and flat; check the axis mapping at the start of every session |
| Gravity removal also removes slow real motion	| Keep the cut-off low (0.3 Hz); state the limit in the results |
| The head hits the frame	| Bed limits checked in code, slow first runs, hand on the power switch |

## Open questions for the professor
Answered: Bangle.js 1 for the watch, Ultimaker 2+ for the printer, and no holder is needed (the watch stays on the print head). Still open:
1. Laptop or microcontroller: is running the scripts on a laptop and sending the G-code over USB acceptable, or does grading expect a microcontroller part?
2. Is the choice of jogging fine?
3. Is slowing the replay down (time scaling) acceptable, or must it play at real speed with smaller amplitude only?
4. Is user-defined noise still part of the task?
5. Which success measure matters most: rhythm, shape, or a numeric error?

## Repository layout
```text
data/raw/          WEAR subject CSVs (git-ignored, too large)
data/selected/     the chosen jogging window (t, ax, ay in g)
data/replay/       watch recordings from REPLAY1 to 3
replicator/        pick_activity.py, make_gcode.py, compare_replay.py, compare_replays.py, original_vs_watch.py
gcode/             TEST1 and REPLAY1 to 3
results/           ranking tables and plots
watch/             how the watch recording was done
docs/              plan, data choice, lab day 2 results
```

## Sources
- [WEAR raw inertial data, 50 Hz](https://ubi29.informatik.uni-siegen.de/wear_dataset/raw/inertial/50hz/) (file list and sizes)
- [WEAR project page](https://mariusbock.github.io/wear/) (Bangle.js watches on wrists and ankles, 50 Hz, ±8 g)
- [WEAR paper, arXiv 2304.05088](https://arxiv.org/html/2304.05088v4) (90 s per activity, NULL label, resampling)
- [Project repository](https://github.com/hareemakram/ubisys-smartwatch-replication-II) and the earlier PROJECT_PLAN.md
- Course slides, Ubiquitous Systems Lab weeks 1a and 1b (dates, grading, project brief)
