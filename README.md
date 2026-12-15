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

## Repository structure
| Folder | Contents |
|---|---|
| `data/` | Chosen WEAR data window (`data/selected/`) and watch recordings from replays (`data/replay/`); raw WEAR files are not committed |
| `replicator/` | Python scripts: preprocessing, CSV to G-Code, comparison and plots |
| `gcode/` | Generated G-Code files |
| `results/` | Plots and comparison results |
| `watch/` | Espruino (JavaScript) code for logging on the Bangle.js |
| `docs/` | Plan, data choice, meeting notes, slides |

## Team
This is a two-person project. Both members present the midterm and final presentations.

| Member | Roles |
|---|---|
| Hareem Akram ([@hareemakram](https://github.com/hareemakram)) | Data and preprocessing, G-Code generation, printer and hardware, watch recording, testing and comparison, documentation |
| Joel Zoleko ([@Joel-Zoleko](https://github.com/Joel-Zoleko)) | Research and background (WEAR dataset, related work, why the replay works); testing and future runs (repeat runs, improvements before the final such as a faster sampling rate or another activity) |
