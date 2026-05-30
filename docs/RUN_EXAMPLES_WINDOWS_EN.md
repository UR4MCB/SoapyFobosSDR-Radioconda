# Running examples on Windows/Radioconda

Activate Radioconda first:

```bat
call "%USERPROFILE%\radioconda\condabin\conda.bat" activate "%USERPROFILE%\radioconda"
```

## Baseline spectrum example

```bat
gnuradio-companion "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_fm_spectrum.grc"
```

## LNA/VGA spectrum example

```bat
gnuradio-companion "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_fm_spectrum_lvga.grc"
```

The GRC examples use `backend=auto` by default.

## Fobos Pro Console — Auto backend

```bat
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_wfm_receiver_demo.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga 10 --volume 0.35 --channel-bw 100e3 --if-offset 250e3
```

## Diagnostic tools

```bat
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_soapy_smoketest.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga 10
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_gain_sweep_rms.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga-list 0,10,20,30
```
