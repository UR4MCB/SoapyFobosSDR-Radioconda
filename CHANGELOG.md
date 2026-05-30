# Changelog

## 1.4.6-rc1 / GitHub-ready staging layout

- Reorganized the working RC package into a clean staging repository layout.
- Kept the validated dual-backend SoapyFobosSDR core.
- Added GNU Radio Companion blocks and examples in dedicated `gnuradio/` folders.
- Kept Fobos Pro Console as an optional showcase example.
- Added Python diagnostic tools.
- Added English documentation and validation notes.
- Preserved LGPL-2.1+ license for SoapyFobosSDR and original license files for bundled dependency snapshots.

## Conda recipe draft2 — packaging hygiene cleanup

- Removed accidental Python bytecode/cache artifacts from the package source tree.
- Made bundled Regular/Agile Fobos CMake files MSVC-aware.
- Stopped passing GCC-only `-std=c99` to Microsoft `cl.exe`.
- Raised bundled Fobos CMake minimum version to remove CMake 4.x deprecation noise.
- Contained known legacy MSVC conversion/enum warnings inside bundled vendor C targets.
- Fixed low-risk warnings in bundled utility code: machine-width `printf`, one Agile scanner pointer assignment and one Regular LO-divider shift.
- Added explicit `ucrt` runtime dependency.
- Pinned the conda recipe to the Radioconda-validated Python 3.12 family.
- Kept the core runtime lightweight by removing GNU Radio, NumPy and PyQt from mandatory runtime dependencies.

## Step 3 — GRC backend default cleanup

- Changed GNU Radio Companion block defaults from `regular` to `auto`.
- Changed bundled GRC examples to open with `backend=auto` by default.
- Added auto-backend launchers for Fobos Pro Console and Python diagnostics.
- Updated documentation to recommend `backend=auto` for normal use and explicit `regular` / `agile` only for validation.
- No backend, DSP, streaming, or hardware-control logic was changed.

## Conda recipe draft3 — packaging polish

- Added `packaging/conda/conda_build_config.yaml` to keep local conda-build variants aligned with the validated Windows/Radioconda Python 3.12 baseline.
- Added CMake install switches for optional package assets: GRC blocks, examples, tools and documentation.
- Added install components for future split-package recipes.
- Added installed package metadata file `SoapyFobosSDRPackageVersion.txt`.
- Strengthened conda-build tests to verify that `FobosSDRSupport.dll` is visible to SoapySDR and that the `fobos` factory is registered.
- Kept the current package monolithic for validation, but documented the future split-package roadmap.
- No hardware backend, streaming, DSP, GRC block default or Fobos Pro Console runtime logic was changed.
