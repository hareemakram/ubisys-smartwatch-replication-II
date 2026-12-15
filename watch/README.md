# Watch recording (Bangle.js 1)

During the replays the Bangle.js 1 was taped flat on the printer's print head and connected to the
[Espruino Web IDE](https://www.espruino.com/ide/) over Bluetooth. A listener on `Bangle.on('accel', ...)`
printed the time and the x, y, z acceleration (in g) to the IDE console while the printer ran.
After each run the console log was copied into a CSV with columns `time, x, y, z`
(`time` in Unix seconds). The recordings are in [`data/replay/`](../data/replay/).

Notes from lab day 2 (14 December 2026):
- Start the stream before starting the G-code, so the three sync moves are recorded.
- The watch sampled at 12.5 Hz, even with `Bangle.setOptions({powerSave:false})` and `Bangle.setPollInterval(20)`.
- Axis mapping on the print head: printer X = watch +x, printer Y = watch −y.
