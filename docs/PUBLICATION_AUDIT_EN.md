# Publication Audit — GitHub-ready Step 4

This repository layout was cleaned up for a personal GitHub staging repository while keeping the core GNU Radio/Radioconda support path unchanged.

## Confirmed scope

Core support is provided by the dual-backend SoapySDR module:

```text
RigExpert Fobos SDR hardware
→ libfobos / libfobos_sdr
→ SoapyFobosSDR
→ SoapySDR
→ GNU Radio / Radioconda
```

Fobos Pro Console is an optional showcase/demo application built on top of the same support path.

## Step 4 cleanup

- Removed hard-coded tested serial number from public-facing documentation.
- Removed bulky bundled upstream screenshot folders from `third_party` snapshots.
- Updated Windows/Radioconda instructions for the GitHub-ready repository layout instead of the older RC ZIP layout.
- Updated example launch commands to use `backend=auto` as the default.
- Added publication-oriented third-party notes.
- Added a stricter `.gitignore` for build outputs, logs, local IQ captures, archives, and IDE files.

## Not changed

- SoapyFobosSDR backend logic.
- Regular backend behavior.
- Agile backend behavior.
- GNU Radio block logic.
- Fobos Pro Console DSP/Low-IF/RDS behavior.

## Remaining before public release

- Final owner/license review by RigExpert.
- Decide whether `third_party` source snapshots should stay in the public staging repository or be replaced with external dependency instructions.
- Optional Linux build verification.
- Optional Conda/Radioconda recipe preparation.
