@echo off
setlocal EnableExtensions

REM Full Windows/Radioconda build and install helper for the staging repository.
REM Run from the repository root or from this script's folder.

call "%USERPROFILE%\radioconda\condabin\conda.bat" activate "%USERPROFILE%\radioconda"
if errorlevel 1 goto :error

REM Resolve repository root from script path: repo\packaging\radioconda\this.bat
pushd "%~dp0\..\.."
set "REPO_ROOT=%CD%"

set "INSTALL_PREFIX=%CONDA_PREFIX%\Library"
set "FOBOS_DIR=%INSTALL_PREFIX%"
set "FOBOS_SDR_DIR=%INSTALL_PREFIX%"
set "CMAKE_PREFIX_PATH=%INSTALL_PREFIX%;%CONDA_PREFIX%"
set "PKG_CONFIG_PATH=%INSTALL_PREFIX%\lib\pkgconfig;%CONDA_PREFIX%\Library\lib\pkgconfig"
set "PATH=%INSTALL_PREFIX%\bin;%PATH%"

echo === Repository root: %REPO_ROOT%
echo === Install prefix:   %INSTALL_PREFIX%

REM Build and install Regular libfobos from optional bundled snapshot.
if exist "%REPO_ROOT%\third_party\libfobos-regular\CMakeLists.txt" (
  echo.
  echo === Building Regular libfobos ===
  rmdir /S /Q "%REPO_ROOT%\build-libfobos" 2>nul
  cmake -S "%REPO_ROOT%\third_party\libfobos-regular" -B "%REPO_ROOT%\build-libfobos" -G Ninja ^
    -DCMAKE_BUILD_TYPE=Release ^
    -DCMAKE_INSTALL_PREFIX="%INSTALL_PREFIX%" ^
    -DCMAKE_PREFIX_PATH="%CMAKE_PREFIX_PATH%"
  if errorlevel 1 goto :error
  cmake --build "%REPO_ROOT%\build-libfobos"
  if errorlevel 1 goto :error
  cmake --install "%REPO_ROOT%\build-libfobos" --component Unspecified
  if errorlevel 1 goto :error
) else (
  echo === Regular libfobos bundled source not found; assuming it is already installed ===
)

REM Build and install Agile libfobos_sdr from optional bundled snapshot.
if exist "%REPO_ROOT%\third_party\libfobos-sdr-agile\CMakeLists.txt" (
  echo.
  echo === Building Agile libfobos_sdr ===
  rmdir /S /Q "%REPO_ROOT%\build-agile" 2>nul
  cmake -S "%REPO_ROOT%\third_party\libfobos-sdr-agile" -B "%REPO_ROOT%\build-agile" -G Ninja ^
    -DCMAKE_BUILD_TYPE=Release ^
    -DCMAKE_INSTALL_PREFIX="%INSTALL_PREFIX%" ^
    -DCMAKE_PREFIX_PATH="%CMAKE_PREFIX_PATH%"
  if errorlevel 1 goto :error
  cmake --build "%REPO_ROOT%\build-agile"
  if errorlevel 1 goto :error
  cmake --install "%REPO_ROOT%\build-agile" --component Unspecified
  if errorlevel 1 goto :error
) else (
  echo === Agile libfobos_sdr bundled source not found; assuming it is already installed ===
)

REM Build and install SoapyFobosSDR.
echo.
echo === Building SoapyFobosSDR ===
rmdir /S /Q "%REPO_ROOT%\build-soapy" 2>nul
cmake -S "%REPO_ROOT%" -B "%REPO_ROOT%\build-soapy" -G Ninja ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DCMAKE_INSTALL_PREFIX="%INSTALL_PREFIX%" ^
  -DCMAKE_PREFIX_PATH="%CMAKE_PREFIX_PATH%" ^
  -DLIBFOBOS_INCLUDE_DIRS="%INSTALL_PREFIX%\include" ^
  -DLIBFOBOS_LIBRARIES="%INSTALL_PREFIX%\lib\fobos.lib" ^
  -DLIBFOBOS_SDR_AGILE_INCLUDE_DIRS="%INSTALL_PREFIX%\include" ^
  -DLIBFOBOS_SDR_AGILE_LIBRARIES="%INSTALL_PREFIX%\lib\fobos_sdr.lib"
if errorlevel 1 goto :error
cmake --build "%REPO_ROOT%\build-soapy"
if errorlevel 1 goto :error
cmake --install "%REPO_ROOT%\build-soapy"
if errorlevel 1 goto :error

echo.
echo === Basic SoapySDR check ===
SoapySDRUtil --info
SoapySDRUtil --find="driver=fobos"

echo.
echo === Done ===
echo To run Fobos Pro Console:
echo python "%%CONDA_PREFIX%%\Library\share\SoapyFobosSDR\examples\fobos_wfm_receiver_demo.py" --backend auto --freq 100e6 --rate 8e6 --lna 0 --vga 10 --volume 0.35 --channel-bw 100e3 --if-offset 250e3
popd
pause
exit /b 0

:error
echo.
echo ERROR: Build or install failed.
popd
pause
exit /b 1
