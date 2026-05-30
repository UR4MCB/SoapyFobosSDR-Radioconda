# Regular and Agile Backend Test Plan

This package supports two Fobos API families:

- `backend=regular` for classic/Regular firmware and `libfobos`;
- `backend=agile` for Agile firmware and `libfobos_sdr`.

## Regular firmware validation

```bat
SoapySDRUtil --probe="driver=fobos,backend=regular"
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_soapy_smoketest.py" --backend regular --freq 100e6 --rate 8e6 --lna 0 --vga 10
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_wfm_receiver_demo.py" --backend regular --freq 100e6 --rate 8e6 --lna 0 --vga 10 --volume 0.35 --channel-bw 100e3 --if-offset 250e3
```

## Agile firmware validation

```bat
SoapySDRUtil --probe="driver=fobos,backend=agile"
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_soapy_smoketest.py" --backend agile --freq 100e6 --rate 8e6 --lna 0 --vga 10
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_wfm_receiver_demo.py" --backend agile --freq 100e6 --rate 8e6 --lna 0 --vga 10 --volume 0.35 --channel-bw 100e3 --if-offset 250e3
```

## Notes

If the receiver is currently flashed with Regular firmware, Agile backend may not find it. If the receiver is currently flashed with Agile firmware, Regular backend may not find it. This is expected.
