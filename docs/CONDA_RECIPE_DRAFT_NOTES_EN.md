# Conda/Radioconda recipe draft notes

This branch contains the cleaned second local Conda/Radioconda recipe draft under:

```text
packaging/conda/
```

The recipe is intentionally Windows/Radioconda-first because that is the validated
platform for the current project state.

## Draft package name

```text
soapysdr-module-fobos
```

This follows the common naming style of other SoapySDR hardware support modules.

## Draft2 strategy

The recipe is still monolithic and builds, in order:

1. Regular/classic `libfobos` from `third_party/libfobos-regular`.
2. Agile `libfobos_sdr` from `third_party/libfobos-sdr-agile`.
3. The `SoapyFobosSDR` support module from the repository root.

Draft2 keeps the proven build order but cleans up packaging hygiene:

- no accidental `__pycache__` / `*.pyc` artifacts;
- no GCC-only `-std=c99` flag is passed to MSVC;
- CMake deprecation noise from the bundled Fobos libraries is removed;
- known legacy MSVC warnings are contained inside bundled vendor C targets;
- Python is pinned to the Radioconda-validated 3.12 family;
- `ucrt` is an explicit runtime dependency;
- GNU Radio/PyQt/NumPy are no longer core runtime dependencies.

## Why not split into separate packages immediately?

A split recipe is the likely final upstream direction, but it is a second step.
For the first packaging branch, preserving the working build order reduces risk.
After a local `.conda` package is successfully built and installed, the split can
be done with much more confidence.

## Validation target

After installing the locally built package, the expected user-facing checks are:

```cmd
SoapySDRUtil --info
SoapySDRUtil --find="driver=fobos"
SoapySDRUtil --probe="driver=fobos,backend=auto"
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_soapy_smoketest.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga 10
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_gain_sweep_rms.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga-list 0,10,20,30
```

When GNU Radio is installed:

```cmd
gnuradio-companion "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_fm_spectrum.grc"
```

## Future cleanup before upstream submission

- Decide whether `libfobos` and `libfobos_sdr` should be separate feedstocks.
- Decide whether the Fobos Pro Console belongs in the same package or an optional
  examples/demo package.
- Verify Linux package behavior separately, especially udev rules and runtime
  library paths.
- Replace bundled snapshots with official source archives/tags when possible.
- Keep `backend=auto` as the default user-facing behavior.
