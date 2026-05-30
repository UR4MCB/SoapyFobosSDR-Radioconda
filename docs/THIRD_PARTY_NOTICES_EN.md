# Third-party and bundled source notes

This staging repository includes optional bundled source snapshots under `third_party/` to make Windows/Radioconda local builds reproducible during development.

Bundled snapshots keep their own license files and notices:

- `third_party/libfobos-regular/LICENSE`
- `third_party/libfobos-sdr-agile/LICENSE`

For a cleaner public upstream repository, these dependencies may later be replaced by external dependency instructions, package-manager dependencies, Git submodules, or official RigExpert source package references.

No firmware images, binary DLL bundles, raw IQ captures, private logs, or local test archives are intended to be committed to this repository.
