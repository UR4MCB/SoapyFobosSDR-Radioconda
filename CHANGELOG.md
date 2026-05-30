# Changelog

## 1.4.6-rc1 / GitHub-ready staging layout

- Reorganized the working RC package into a clean staging repository layout.
- Kept the validated dual-backend SoapyFobosSDR core.
- Added GNU Radio Companion blocks and examples in dedicated `gnuradio/` folders.
- Kept Fobos Pro Console as an optional showcase example.
- Added Python diagnostic tools.
- Added English documentation and validation notes.
- Preserved LGPL-2.1+ license for SoapyFobosSDR and original license files for bundled dependency snapshots.

## Step 3 — GRC backend default cleanup

- Changed GNU Radio Companion block defaults from `regular` to `auto`.
- Changed bundled GRC examples to open with `backend=auto` by default.
- Added auto-backend launchers for Fobos Pro Console and Python diagnostics.
- Updated documentation to recommend `backend=auto` for normal use and explicit `regular` / `agile` only for validation.
- No backend, DSP, streaming, or hardware-control logic was changed.
