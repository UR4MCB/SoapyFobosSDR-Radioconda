# Repository layout

This repository is organized around the core integration first:

1. **Core SoapySDR module** at repository root.
2. **GNU Radio Companion blocks** in `gnuradio/blocks`.
3. **GNU Radio flowgraph examples** in `gnuradio/examples`.
4. **Diagnostic tools** in `tools`.
5. **Fobos Pro Console showcase** in `examples/fobos_pro_console`.
6. **Windows/Radioconda packaging helpers** in `packaging/radioconda`.
7. **Optional dependency snapshots** in `third_party`.

The official support story is not "a standalone FM receiver". The support story is:

```text
RigExpert Fobos SDR is available to GNU Radio through SoapySDR as driver=fobos.
```

Fobos Pro Console is an optional showcase built on top of that core path.
