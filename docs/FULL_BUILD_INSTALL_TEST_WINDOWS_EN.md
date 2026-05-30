# Full Windows/Radioconda Build, Install, and Test Instructions

These instructions assume the repository was cloned or unpacked to:

```bat
C:\dev\SoapyFobosSDR-Radioconda
```

## 1. Prepare the working folder

Open `cmd.exe` or Visual Studio Developer Command Prompt and run:

```bat
call "%USERPROFILE%\radioconda\condabin\conda.bat" activate "%USERPROFILE%\radioconda"

cd /d C:\dev\SoapyFobosSDR-Radioconda
```

## 2. Build and install everything

```bat
packaging\radioconda\install_windows_radioconda_full.bat
```

The script builds and installs:

1. optional bundled Regular `libfobos` snapshot;
2. optional bundled Agile `libfobos_sdr` snapshot;
3. `SoapyFobosSDR`;
4. GNU Radio Companion block files;
5. examples and diagnostic tools.

## 3. Check installed SoapySDR module

```bat
SoapySDRUtil --info
```

Expected: `FobosSDRSupport.dll` is listed and `fobos` appears in available factories.

## 4. Hardware checks

Recommended automatic discovery:

```bat
SoapySDRUtil --find="driver=fobos"
SoapySDRUtil --probe="driver=fobos"
```

Explicit Regular firmware check:

```bat
SoapySDRUtil --probe="driver=fobos,backend=regular"
```

Explicit Agile firmware check:

```bat
SoapySDRUtil --probe="driver=fobos,backend=agile"
```

It is normal that only one explicit backend sees the receiver, depending on the firmware currently flashed into the receiver.

## 5. Run Fobos Pro Console

Recommended auto-backend command:

```bat
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_wfm_receiver_demo.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga 10 --volume 0.35 --channel-bw 100e3 --if-offset 250e3
```

## 6. Run diagnostic tools

Smoke-test:

```bat
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_soapy_smoketest.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga 10
```

Gain sweep:

```bat
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_gain_sweep_rms.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga-list 0,10,20,30
```
