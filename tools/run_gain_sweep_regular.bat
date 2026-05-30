@echo off
setlocal EnableExtensions
call "%USERPROFILE%\radioconda\condabin\conda.bat" activate "%USERPROFILE%\radioconda"
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_gain_sweep_rms.py" --backend regular --freq 100e6 --rate 8e6 --lna 0 --vga-list 0,10,20,30
pause
