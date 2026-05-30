# Troubleshooting

## `No devices found! driver=fobos`

Check that the receiver is connected and that the correct backend is selected.

Regular firmware:

```bat
SoapySDRUtil --probe="driver=fobos,backend=regular"
```

Agile firmware:

```bat
SoapySDRUtil --probe="driver=fobos,backend=agile"
```

Only one backend may see the receiver, depending on the currently flashed firmware.

## GNU Radio Companion does not show the RigExpert block

Check that the block files were installed:

```bat
dir "%CONDA_PREFIX%\Library\share\gnuradio\grc\blocks\rigexpert_fobos_source.block.yml"
dir "%CONDA_PREFIX%\Library\share\gnuradio\grc\blocks\rigexpert_fobos_source_lvga.block.yml"
```

Restart GNU Radio Companion after installation.

## Fobos Pro Console has distorted FM audio at exact station frequency

Use the default Low-IF offset:

```bat
--if-offset 250e3
```

This moves the wanted WFM channel away from DC/zero-IF artifacts before DSP channel selection.

## RDS text is missing or stale

RDS is experimental. It is best-effort and may not decode all fields reliably.

## VOLK warning

If you see:

```text
SoapyVOLKConverters: no VOLK config file found
```

Run once:

```bat
volk_profile
```


## Try auto backend first

For normal use, try `driver=fobos` or `backend=auto` first. This lets the module select the available Regular or Agile backend according to the currently flashed firmware. Use explicit backend probes only when diagnosing a firmware/backend mismatch.
