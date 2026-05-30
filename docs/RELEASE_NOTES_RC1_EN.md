# Release Notes — GitHub-ready staging baseline

## Summary

This staging baseline packages RigExpert Fobos SDR GNU Radio/Radioconda integration around the core SoapySDR support path.

## Included components

- Dual-backend `SoapyFobosSDR` module.
- GNU Radio Companion block wrappers.
- Baseline RF spectrum GRC example.
- LNA/VGA RF spectrum GRC example.
- Fobos Pro Console WFM receiver showcase.
- Python smoke-test and gain-sweep tools.
- English documentation and troubleshooting.
- Optional bundled source snapshots for local Windows/Radioconda builds.

## Validated features

- Regular backend operation.
- Agile backend operation.
- GNU Radio Companion block visibility and execution.
- Hardware LNA/VGA control.
- WFM reception with Low-IF anti-DC offset.
- Fobos Pro Console UI preview accepted for the current stage.
- Experimental RDS display.

## Known limitations

- RDS decoding is experimental and best-effort.
- RDS text may be incomplete, delayed, or unavailable depending on station quality.
- This is a source/build staging repository, not a one-click binary installer.
