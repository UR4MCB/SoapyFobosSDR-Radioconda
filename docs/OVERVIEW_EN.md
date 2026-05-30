# RigExpert Fobos SDR GNU Radio/Radioconda support

This repository is a GitHub-ready staging layout for using RigExpert Fobos SDR from GNU Radio through SoapySDR.

It contains:

- dual-backend `SoapyFobosSDR` module;
- GNU Radio Companion block wrappers;
- spectrum GRC examples;
- Fobos Pro Console WFM receiver showcase;
- Python diagnostic tools;
- Windows/Radioconda build, install, run, and troubleshooting documentation;
- optional bundled source snapshots for local Windows/Radioconda builds.

## Validated status

Validated by live hardware testing on Windows/Radioconda with a Fobos SDR HW 3.0.0 device:

- Regular firmware/backend: OK.
- Agile firmware/backend: OK.
- SoapySDR factory `fobos`: OK.
- GNU Radio Companion blocks: OK.
- Baseline spectrum example: OK.
- LNA/VGA example: OK.
- Python smoke-test: OK.
- Python gain sweep: OK.
- Fobos Pro Console WFM receiver: OK.
- Low-IF anti-DC WFM tuning: OK.
- RDS display: experimental, best-effort only.

## Main support path

```text
RigExpert Fobos SDR hardware
→ libfobos / libfobos_sdr
→ SoapyFobosSDR
→ SoapySDR
→ GNU Radio / Radioconda
```

## Backend default policy

For normal GNU Radio examples, `backend=auto` is recommended so the same flowgraph works with either Regular or Agile firmware. Explicit `backend=regular` and `backend=agile` remain available for validation and troubleshooting.
