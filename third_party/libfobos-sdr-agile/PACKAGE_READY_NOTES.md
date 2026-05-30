# libfobos_sdr Agile package-ready CMake draft

This draft makes minimal CMake install changes needed for packaging.

## Changes

- Install library target with `RUNTIME`, `LIBRARY`, and `ARCHIVE` destinations.
- Install public header to `${CMAKE_INSTALL_INCLUDEDIR}`.
- Install command line utilities to `${CMAKE_INSTALL_BINDIR}`:
  - `fobos_sdr_devinfo`
  - `fobos_sdr_recorder`
  - `fobos_sdr_scanner`
  - `fobos_sdr_fwloader`
- Replace the installed include interface with `${CMAKE_INSTALL_INCLUDEDIR}` rather than the source directory.

This does not change the Agile Fobos API logic.

Note: the supplied Agile source archive appears newer than the 3.1.0 binary release. Before public packaging, use a matching source tag/release for the chosen Agile binary/API version.

## v2 quiet update

- Suppressed unconditional async-cancel console messages during normal stream shutdown.
- Kept real error diagnostics such as failed USB transfer cancellation messages.
- Intended to remove `FOBOS_CANCELING` / `~00000000` console spam seen when GNU Radio/Soapy stops a stream.
