# Conda / Radioconda recipe draft

This directory contains the local Windows/Radioconda conda-build recipe for the RigExpert Fobos SDR SoapySDR integration package.

## Build

Open a Visual Studio Developer Command Prompt or the normal Radioconda console, then run:

```cmd
call "%USERPROFILE%\radioconda\condabin\conda.bat" activate "%USERPROFILE%\radioconda"
cd /d C:\dev\SoapyFobosSDR-Radioconda-conda-draft3\SoapyFobosSDR_Radioconda_conda_recipe_draft3_20260530
conda build packaging\conda -c conda-forge
```

The recipe includes `conda_build_config.yaml` so local builds stay on the validated Python 3.12 Windows/Radioconda variant instead of accidentally selecting a future Python variant.

## Install local package

```cmd
conda install -y --use-local soapysdr-module-fobos
```

## Verify core SoapySDR module

```cmd
SoapySDRUtil --info
SoapySDRUtil --find="driver=fobos"
SoapySDRUtil --probe="driver=fobos,backend=auto"
```

Expected `SoapySDRUtil --info` lines:

```text
Module found: .../FobosSDRSupport.dll (1.4.6)
Available factories... fobos
```

## Verify GNU Radio example

```cmd
gnuradio-companion "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_fm_spectrum.grc"
```

## Verify optional Fobos Pro Console

```cmd
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_wfm_receiver_demo.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga 10 --volume 0.35 --channel-bw 100e3 --if-offset 250e3
```

## Package structure

This is still a practical validation bundle, not the final split recipe:

```text
soapysdr-module-fobos
  Regular libfobos runtime
  Agile libfobos_sdr runtime
  SoapySDR module
  GNU Radio Companion block definitions
  GNU Radio examples
  Python diagnostic tools
  optional Fobos Pro Console showcase
```

Draft3 adds CMake install switches and package metadata so a future branch can split these assets into smaller packages without another source layout rewrite.
