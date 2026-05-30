# Fobos SDR Diagnostic Tools

## Smoke test

```cmd
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_soapy_smoketest.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga 10
```

## VGA gain sweep

```cmd
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_gain_sweep_rms.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga-list 0,10,20,30
```
