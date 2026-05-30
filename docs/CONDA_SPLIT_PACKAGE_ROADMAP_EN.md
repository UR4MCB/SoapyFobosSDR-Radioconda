# Future split-package roadmap

The current recipe builds a practical monolithic Windows/Radioconda package. That is useful for validation, but a future public channel recipe should probably be split into smaller packages.

## Recommended final package layout

### 1. `libfobos-regular`

Contains the Regular/classic Fobos API runtime:

- `fobos.dll`
- `fobos.lib`
- `fobos.h`
- optional command-line utilities if approved for distribution

### 2. `libfobos-sdr-agile`

Contains the Agile Fobos API runtime:

- `fobos_sdr.dll`
- `fobos_sdr.lib`
- `fobos_sdr.h`
- optional command-line utilities if approved for distribution

### 3. `soapysdr-module-fobos`

Contains only the SoapySDR hardware module:

- `FobosSDRSupport.dll`
- dependencies on Regular and Agile runtime packages
- no mandatory GNU Radio, PyQt or NumPy dependency

### 4. `rigexpert-fobos-gnuradio-assets`

Contains user-facing GNU Radio assets:

- GRC block YAML files
- GRC flowgraphs
- documentation focused on GNU Radio/Radioconda usage

This package depends on GNU Radio and `soapysdr-module-fobos`.

### 5. `rigexpert-fobos-tools`

Contains optional diagnostics and showcase applications:

- Python smoke-test
- gain sweep tool
- Fobos Pro Console / WFM receiver demo

This package can depend on Python, NumPy, PyQt/PyQtGraph and GNU Radio only when needed.

## Why not split immediately?

The current stage is still validation-oriented. A monolithic local package is easier for testers and avoids debugging package inter-dependencies before the functional baseline is fully frozen.

## Readiness criteria for splitting

Split the package after these checks are stable:

- Regular backend validation on firmware 2.x
- Agile backend validation on firmware 3.x
- `backend=auto` default confirmed in GRC examples
- SoapySDR module discovery works after clean install
- no unwanted dependency on local developer paths
- package can be installed into a fresh Radioconda environment
