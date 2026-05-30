# Conda / Radioconda packaging polish notes

This draft keeps the validated Fobos SDR runtime behavior unchanged and improves the package structure for a future Radioconda/conda packaging branch.

## What changed in draft3

- Added `packaging/conda/conda_build_config.yaml` to keep local builds on the validated Windows/Radioconda Python 3.12 variant.
- Added CMake install switches for optional assets:
  - `FOBOS_INSTALL_GRC_BLOCKS`
  - `FOBOS_INSTALL_EXAMPLES`
  - `FOBOS_INSTALL_TOOLS`
  - `FOBOS_INSTALL_DOCS`
- Added install components for GRC blocks, examples, tools and docs. The current bundle still installs all of them, but the source tree is now ready for a later split-package recipe.
- Added installed package metadata file: `share/SoapyFobosSDR/docs/SoapyFobosSDRPackageVersion.txt`.
- Kept GNU Radio, NumPy and PyQt out of mandatory runtime dependencies. They are optional/runtime-environment dependencies for the examples and Fobos Pro Console.
- Added stronger conda-build tests that verify `FobosSDRSupport.dll` is visible to SoapySDR and that the `fobos` factory is registered.

## Current package philosophy

The current package is still intentionally a practical Windows/Radioconda bundle:

```text
soapysdr-module-fobos
  Regular libfobos DLL
  Agile libfobos_sdr DLL
  SoapySDR hardware module
  GRC block definitions
  GRC examples
  Python diagnostics
  Fobos Pro Console showcase
```

This is the right shape for the current validation phase because it lets a user install one local package and immediately test Fobos SDR in GNU Radio/Radioconda.

## Future split-package direction

A future channel-ready packaging branch can split the current bundle into smaller outputs:

```text
libfobos-regular
libfobos-sdr-agile
soapysdr-module-fobos
rigexpert-fobos-gnuradio-assets
rigexpert-fobos-tools
```

The draft3 CMake install switches were added specifically to make this split easier without moving source files again.

## Expected validation

After `conda build packaging/conda -c conda-forge`, the test phase should show:

```text
Module found: .../FobosSDRSupport.dll (1.4.6)
Available factories... fobos
```

After local installation, validate with:

```cmd
SoapySDRUtil --info
SoapySDRUtil --find="driver=fobos"
SoapySDRUtil --probe="driver=fobos,backend=auto"
```

Then run the included GRC example and optional Fobos Pro Console from an activated Radioconda environment.
