# FrameMend

Recover an interrupted Blender animation one PNG at a time. Scan a sequence for gaps, truncated files and checksum failures, then ask Blender to render only the affected frames. No pip packages required.

## Quick start

Download the repository ZIP, extract it and open a terminal in the extracted directory. Use Python 3.10+ and a folder containing frames named `0001.png`, `0002.png` and so on. Both endpoints are included.

```sh
python framemend.py ./frames 1 120
```

Example scan output

```text
0017.png missing
0092.png damaged
2 of 120 frames need attention
```

Check that the folder, scene and frame range match. Back up the sequence and stop any other writers before repair.

```sh
python framemend.py ./frames 1 120 --repair ./shot.blend
```

If Blender is outside your PATH, append `--blender "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"` or the path to your executable. On macOS and Linux use python3 if needed.

## Recovery behavior

- The default scan is read-only. It streams PNG chunks and checks their CRCs, signature and basic structure. It cannot detect a wrong scene, visual glitches or every decoding error.
- Each queued frame starts a separate Blender process with factory settings and script auto-execution disabled. Only open trusted scenes. Scene dependencies, compositor file outputs and simulation caches can affect other files. Scenes requiring drivers or custom add-ons may render differently.
- Output is checked in a temporary folder before installation. A damaged original is moved to a unique .bak file next to its replacement. Keep those backups until visual review. To restore one, move the replacement aside and rename the backup to its original frame name.
- Use a local filesystem supporting hard links, such as NTFS. Use one writer per folder. Single-view, four-digit minimum numbering, no filename prefix. No EXR or video support.
- On failure, resolve the reported problem and rerun the same command. Exit status 0 means the scan found no outstanding issues. A nonzero status means gaps, damage or a processing error.

## Testing and contributing

Run `python -m unittest -v` for the four dependency-free tests. Windows smoke tests with Blender 5.1.1 and 5.3.1 recovered one missing and one damaged frame from a 32 x 32 Cycles scene on each version.

To report a bug, include the OS, Blender version, anonymized filenames, command and expected result. Please keep client scenes and private paths out of reports. Useful contributions include prefixed frame names, additional format validators and cross-platform tests. Include a regression test with fixes.

MIT licensed.
