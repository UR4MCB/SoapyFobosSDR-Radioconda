# RigExpert Fobos SDR support for GNU Radio / Radioconda

This staging repository contains GNU Radio / Radioconda support work for **RigExpert Fobos SDR** through a dual-backend **SoapySDR** module.

The core purpose of this repository is to make Fobos SDR available to GNU Radio as a standard SoapySDR source:

```text
Fobos SDR hardware
→ libfobos / libfobos_sdr
→ SoapyFobosSDR
→ SoapySDR
→ GNU Radio / Radioconda
→ GRC blocks, examples, and Python tools
```

## Current validation status

Validated by live hardware testing on Windows / Radioconda:

- Fobos SDR HW 3.0.0 test device
- Regular firmware 2.2.0 with `backend=regular`
- Agile firmware 3.1.0 with `backend=agile`
- GNU Radio Companion examples
- Python smoke-test and gain-sweep diagnostics
- Fobos Pro Console showcase WFM receiver

## Repository structure

```text
.
├── Registration.cpp / Settings.cpp / Streaming.cpp / SoapyFobosSDR.hpp
├── CMakeLists.txt
├── FindLIBFOBOS.cmake
├── FindLIBFOBOS_SDR_AGILE.cmake
├── gnuradio/
│   ├── blocks/       GNU Radio Companion block definitions
│   └── examples/     GRC flowgraph examples
├── examples/
│   └── fobos_pro_console/   Showcase WFM receiver demo
├── tools/            Smoke-test and gain-sweep diagnostics
├── docs/             Build, usage, validation and troubleshooting notes
├── packaging/
│   └── radioconda/   Windows/Radioconda helper scripts
└── third_party/      Optional bundled source snapshots for one-shot local builds
```


## Backend selection

For normal GNU Radio examples and end-user testing, `backend=auto` is the recommended default. It lets `SoapyFobosSDR` open whichever Fobos backend is available for the currently flashed firmware. Use `backend=regular` or `backend=agile` only when an explicit backend test is required.

## Important positioning

Core GNU Radio support is provided by the SoapySDR module and GRC blocks.  
**Fobos Pro Console** is an optional showcase application built on top of the same integration path. It is not the core driver.

## License

The SoapyFobosSDR code is distributed under LGPL-2.1+ as in the upstream RigExpert SoapyFobosSDR project. Bundled third-party/source snapshots keep their original license files and notices.

## Fobos Pro Console showcase

![Fobos Pro Console](docs/images/fobos_pro_console_screenshot.png)

Fobos Pro Console is an optional WFM receiver showcase built on top of the core SoapyFobosSDR GNU Radio/Radioconda integration. It demonstrates live RF spectrum, waterfall display, hardware LNA/VGA gain control, Low-IF anti-DC tuning, FM audio reception, and experimental RDS display.

## Windows / Radioconda quick start

See:

- `docs/FULL_BUILD_INSTALL_TEST_WINDOWS_EN.md`
- `docs/RUN_EXAMPLES_WINDOWS_EN.md`
- `docs/TROUBLESHOOTING_EN.md`
- `docs/VALIDATION_STATUS_EN.md`

For a one-shot local Windows/Radioconda build using the bundled dependency snapshots, use:

```cmd
packaging\radioconda\install_windows_radioconda_full.bat
```

## Known limitations

- Windows/Radioconda validation is strong; Linux notes still need final verification.
- RDS support in Fobos Pro Console is experimental and best-effort.
- This repository is a staging/development layout and should be reviewed before official publication. See `docs/PUBLICATION_AUDIT_EN.md` and `docs/THIRD_PARTY_NOTICES_EN.md`.

## Conda-forge style packaging polish

The validated monolithic Windows/Radioconda recipe remains in `packaging/conda`. An experimental split-output recipe for conda-forge-style architecture is available in `packaging/conda-forge`. See `packaging/conda-forge/README_CONDA_FORGE_STYLE_EN.md` and `docs/CONDA_FORGE_STYLE_POLISH_EN.md` before using it.
