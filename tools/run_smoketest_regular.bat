@echo off
setlocal EnableExtensions
call "%USERPROFILE%\radioconda\condabin\conda.bat" activate "%USERPROFILE%\radioconda"
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\tools\fobos_soapy_smoketest.py" --backend regular --freq 100e6 --rate 8e6 --lna 0 --vga 10
pause
