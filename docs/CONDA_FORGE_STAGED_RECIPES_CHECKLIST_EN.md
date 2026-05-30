# Conda-forge / staged-recipes readiness checklist

This checklist is for the future step where the project is prepared for a real conda-forge `staged-recipes` PR or a Radioconda-maintained feedstock-style package.

## Source and versioning

- Create a clean public Git tag for the package source.
- Use a downloadable source archive and `sha256`, not a local path.
- Confirm whether the package version should remain `1.4.6` or be reset to a public semantic version such as `0.1.0` for the packaging project.
- Confirm whether `libfobos-regular` and `libfobos-sdr-agile` should expose their own upstream library versions or share the Soapy module package version.

## Licensing

- Re-check top-level license expression.
- Re-check bundled Regular and Agile license files.
- Resolve the current ambiguity between `LGPL-2.1-or-later` package metadata and GPL wording in bundled CMake headers.
- Keep `docs/THIRD_PARTY_NOTICES_EN.md` accurate.

## Dependencies

- Keep `soapysdr-module-fobos` runtime minimal: SoapySDR, Fobos runtime libraries, libusb, MSVC runtime.
- Keep GNU Radio, PyQt and NumPy out of the core runtime package.
- Put GNU Radio assets and GUI/demo tools into optional outputs.
- Avoid manual pins unless they are truly needed; prefer conda-forge migration/pinning machinery where possible.

## CI tests

- CI tests must pass without Fobos hardware attached.
- Hardware tests should remain documented as manual validation commands.
- Test file presence for split outputs.
- Test SoapySDR module discovery with `SoapySDRUtil --info`.
- Do not run `SoapySDRUtil --probe` in CI because it requires USB hardware.

## Platform scope

- Windows/Radioconda is validated first.
- Linux and macOS should remain disabled until install paths, udev handling, dynamic library search paths, and SoapySDR module discovery are validated.

## Submission shape

A future staged-recipes submission should place the final recipe under:

```text
staged-recipes/recipes/soapysdr-module-fobos/
  meta.yaml
  bld.bat
  build.sh
```

The local `packaging/conda-forge/` directory is a development copy, not the final staged-recipes location.
