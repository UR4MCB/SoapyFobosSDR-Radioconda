@echo off
call "%USERPROFILE%\radioconda\condabin\conda.bat" activate "%USERPROFILE%\radioconda"
python "%CONDA_PREFIX%\Library\share\SoapyFobosSDR\examples\fobos_wfm_receiver_demo.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga 10 --volume 0.35 --channel-bw 100e3 --if-offset 250e3
pause
