# Fobos Pro Console

Fobos Pro Console is a polished WFM receiver demonstration for RigExpert Fobos SDR running through SoapySDR and GNU Radio/Radioconda.

It is designed as a professional product-style demo, not a low-level debug tool.

## Features

- Wide FM audio reception.
- RF spectrum display.
- Waterfall display.
- Hardware LNA/VGA control.
- Channel bandwidth selector.
- Low-IF anti-DC tuning.
- Signal display.
- Experimental RDS display.

## Recommended default command

Regular backend:

```bat
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_wfm_receiver_demo.py" --backend regular --freq 100e6 --rate 8e6 --lna 0 --vga 10 --volume 0.35 --channel-bw 100e3 --if-offset 250e3
```

Agile backend:

```bat
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_wfm_receiver_demo.py" --backend agile --freq 100e6 --rate 8e6 --lna 0 --vga 10 --volume 0.35 --channel-bw 100e3 --if-offset 250e3
```


## Recommended auto backend

Use `--backend auto` for normal operation. It allows the console to run with either Regular or Agile firmware without editing the command line.

```cmd
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_wfm_receiver_demo.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga 10 --volume 0.35 --channel-bw 100e3 --if-offset 250e3
```
