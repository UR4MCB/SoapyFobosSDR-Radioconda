# Conda-forge style polish notes

The validated draft3 package is intentionally monolithic because it was optimized for fast Windows/Radioconda hardware validation. The next maintenance-friendly step is to keep that known-good recipe untouched and add a split-output recipe that models how a future feedstock could be organized.

## Why split the package?

The core SoapySDR module should not force every user to install GNU Radio GUI dependencies, PyQt, NumPy, examples, and showcase applications. A split package layout makes the runtime smaller, makes CI tests more targeted, and gives maintainers a clearer dependency graph.

## Proposed output boundaries

```text
libfobos-regular
  Regular/classic Fobos API runtime files

libfobos-sdr-agile
  Agile Fobos API runtime files

soapysdr-module-fobos
  minimal SoapySDR module that depends on both Fobos runtime libraries

rigexpert-fobos-gnuradio-assets
  GRC block YAML files, flowgraphs, user documentation

rigexpert-fobos-tools
  diagnostics, gain sweep helper, Fobos Pro Console / WFM receiver demo
```

## What changed in this polish pass

- Added `packaging/conda-forge/` as an experimental split-output recipe.
- Preserved the working `packaging/conda/` monolithic recipe unchanged.
- Moved optional GNU Radio assets and tools into separate conda outputs.
- Kept the `soapysdr-module-fobos` output focused on the SoapySDR runtime module.
- Added local Windows/Radioconda validation commands for the split outputs.
- Added a staged-recipes readiness checklist.

## Important current limitation

The new recipe is still a local validation recipe, not a final staged-recipes PR. It uses `source: path: ../..`. For conda-forge submission, replace that with a tagged GitHub release/archive URL plus `sha256`, and remove local-only comments/variant assumptions.

## Release-readiness criteria

Treat the split recipe as ready only after these checks pass:

- `conda build packaging\conda-forge -c conda-forge` completes.
- All five output packages are produced.
- A clean Radioconda environment can install all five outputs using `--use-local`.
- `SoapySDRUtil --info` lists `FobosSDRSupport.dll` and the `fobos` factory.
- `SoapySDRUtil --probe="driver=fobos,backend=auto"` works on Regular firmware and Agile firmware in separate tests.
- Both GRC examples load and run.
- The Fobos Pro Console still launches with `--backend auto`.
