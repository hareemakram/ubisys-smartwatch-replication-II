# ubisys-smartwatch-replication-II
GitHub repository for the Smartwatch Replication II project in the UbiSys Lab course at the University of Siegen (Winter Semester 2026/27).

## About the project
The [WEAR dataset](https://ubi29.informatik.uni-siegen.de/wear_dataset/) contains wrist accelerometer recordings made with Bangle.js watches.
This project takes the x and y signals of one activity (**jogging**, subject 22, right wrist), turns them into a 2D path,
and converts that path into G-Code so a 3D printer (Ultimaker 2+) moves a Bangle.js 1 watch mounted on its print head the same way.
The printer is used only as a motion stage: nothing is heated or printed. The watch records the replayed motion, and the
recording is compared with the original data.

**Read the plan:** [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md)

## Key dates
| Milestone | Date |
|---|---|
| Midterm presentation | Week of 21 December 2026 |
| Final presentation | Week of 1 February 2027 |

## Results so far
On lab day 2 (14 December 2026) the jogging window was replayed three times with the watch on the print head.

| Run | Settings | Strength vs original | Watch x vs printer X | Watch y vs printer −Y |
|---|---|---|---|---|
| REPLAY1 | size 30 mm, 4x slower | 1/267 | r ≈ 0 (too weak to detect) | r ≈ 0 |
| REPLAY2 | size 50 mm, 2x slower | 1/40 | r = 0.47 | r = 0.30 |
| REPLAY3 | size 25 mm, real speed | 1/20 | **r = 0.70** | **r = 0.59** |

At real speed (REPLAY3) the watch on the printer reproduced the jogging motion on both axes and showed the arm-swing (1.24 Hz)
and step (2.48 Hz) rhythms of the original recording. Full write-up: [docs/lab_day_2_results.md](docs/lab_day_2_results.md).

![Original jogging vs watch on the printer, REPLAY3](results/original_vs_watch_replay3.png)

## Videos
**REPLAY1** (size 30 mm, 4x slower)

https://github.com/user-attachments/assets/031dbc19-3149-47db-a8d4-322acd0f7c06

**REPLAY2** (size 50 mm, 2x slower)

https://github.com/user-attachments/assets/0c45f79a-acbb-423c-a988-82804ba20b3d

**REPLAY3** (size 25 mm, real speed)

https://github.com/user-attachments/assets/c77a8480-9c22-4e7c-aff4-97f6c3f494ab

## How to run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python replicator/pick_activity.py data/raw/sbj_22.csv --activity "jogging"   # Step 1 (needs the WEAR file in data/raw/)
python replicator/make_gcode.py data/selected/jogging_sbj22_1025s.csv --size 25 --slow 1   # Steps 2 and 3: path and G-code
python replicator/compare_replays.py   # Step 5: compare the watch recordings with the planned path
```
Run every command from the repository folder. `make_gcode.py` names its output after the settings; the files used in the lab were renamed to
`REPLAY1` to `REPLAY3` and are in `gcode/` together with `TEST1.gcode` (small test square). They were sent to the printer from the laptop
over USB with Pronterface, while the watch streamed its data to the Espruino Web IDE (see [watch/](watch/README.md)).

## Repository structure
| Folder | Contents |
|---|---|
| `data/` | Chosen WEAR data window (`data/selected/`) and watch recordings from replays (`data/replay/`); raw WEAR files are not committed |
| `replicator/` | Python scripts: activity choice (`pick_activity.py`), path and G-Code (`make_gcode.py`), comparison and plots (`compare_replay.py`, `compare_replays.py`, `original_vs_watch.py`) |
| `gcode/` | G-Code used in the lab: `TEST1` and `REPLAY1` to `REPLAY3` |
| `results/` | Plots and comparison results |
| `watch/` | How the Bangle.js recording was done (streamed to the Espruino Web IDE) |
| `docs/` | Plan, data choice, lab day 2 results |

## Team
This is a two-person project. Both members present the midterm and final presentations.

| Member | Roles |
|---|---|
| Hareem Akram ([@hareemakram](https://github.com/hareemakram)) | Data and preprocessing, G-Code generation, printer and hardware, watch recording, testing and comparison, documentation |
| Joel Zoleko ([@Joel-Zoleko](https://github.com/Joel-Zoleko)) | Research and background (WEAR dataset, related work, why the replay works); testing and future runs (repeat runs, improvements before the final such as a faster sampling rate or another activity) |
