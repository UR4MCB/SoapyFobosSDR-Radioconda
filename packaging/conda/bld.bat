@echo on
setlocal EnableExtensions EnableDelayedExpansion

REM Conda/Radioconda Windows recipe build script for soapysdr-module-fobos.
REM This script is executed by conda-build from a copied source tree.

set "REPO_ROOT=%SRC_DIR%"
set "INSTALL_PREFIX=%LIBRARY_PREFIX%"
if "%INSTALL_PREFIX%"=="" set "INSTALL_PREFIX=%PREFIX%\Library"

set "CONDA_PREFIX=%PREFIX%"
set "CMAKE_PREFIX_PATH=%INSTALL_PREFIX%;%PREFIX%"
set "PKG_CONFIG_PATH=%INSTALL_PREFIX%\lib\pkgconfig;%PREFIX%\Library\lib\pkgconfig;%PKG_CONFIG_PATH%"
set "PATH=%INSTALL_PREFIX%\bin;%PREFIX%\Scripts;%PREFIX%\Library\bin;%PATH%"
set "FOBOS_DIR=%INSTALL_PREFIX%"
set "FOBOS_SDR_DIR=%INSTALL_PREFIX%"

cd /d "%REPO_ROOT%"
if errorlevel 1 exit /b 1

echo === Repository root: %REPO_ROOT%
echo === Conda prefix:    %PREFIX%
echo === Library prefix:  %INSTALL_PREFIX%
echo === CMAKE_PREFIX_PATH: %CMAKE_PREFIX_PATH%

REM ---------------------------------------------------------------------------
REM Build and install Regular/classic libfobos from the bundled validated source.
REM Use component Unspecified to avoid installing Linux udev rules into /etc.
REM ---------------------------------------------------------------------------
if not exist "%REPO_ROOT%\third_party\libfobos-regular\CMakeLists.txt" (
  echo ERROR: bundled Regular libfobos source snapshot is missing.
  exit /b 1
)

rmdir /S /Q "%REPO_ROOT%\build-conda-libfobos" 2>nul
cmake -S "%REPO_ROOT%\third_party\libfobos-regular" -B "%REPO_ROOT%\build-conda-libfobos" -G Ninja ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DCMAKE_INSTALL_PREFIX="%INSTALL_PREFIX%" ^
  -DCMAKE_PREFIX_PATH="%CMAKE_PREFIX_PATH%"
if errorlevel 1 exit /b 1

cmake --build "%REPO_ROOT%\build-conda-libfobos" --config Release
if errorlevel 1 exit /b 1

cmake --install "%REPO_ROOT%\build-conda-libfobos" --component Unspecified
if errorlevel 1 exit /b 1

REM ---------------------------------------------------------------------------
REM Build and install Agile libfobos_sdr from the bundled validated source.
REM ---------------------------------------------------------------------------
if not exist "%REPO_ROOT%\third_party\libfobos-sdr-agile\CMakeLists.txt" (
  echo ERROR: bundled Agile libfobos_sdr source snapshot is missing.
  exit /b 1
)

rmdir /S /Q "%REPO_ROOT%\build-conda-agile" 2>nul
cmake -S "%REPO_ROOT%\third_party\libfobos-sdr-agile" -B "%REPO_ROOT%\build-conda-agile" -G Ninja ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DCMAKE_INSTALL_PREFIX="%INSTALL_PREFIX%" ^
  -DCMAKE_PREFIX_PATH="%CMAKE_PREFIX_PATH%"
if errorlevel 1 exit /b 1

cmake --build "%REPO_ROOT%\build-conda-agile" --config Release
if errorlevel 1 exit /b 1

cmake --install "%REPO_ROOT%\build-conda-agile" --component Unspecified
if errorlevel 1 exit /b 1

REM ---------------------------------------------------------------------------
REM Build and install the SoapySDR support module plus GRC blocks/examples/tools.
REM Explicit library paths keep this robust inside conda-build's isolated prefix.
REM ---------------------------------------------------------------------------
rmdir /S /Q "%REPO_ROOT%\build-conda-soapy" 2>nul
cmake -S "%REPO_ROOT%" -B "%REPO_ROOT%\build-conda-soapy" -G Ninja ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DCMAKE_INSTALL_PREFIX="%INSTALL_PREFIX%" ^
  -DCMAKE_PREFIX_PATH="%CMAKE_PREFIX_PATH%" ^
  -DFOBOS_INSTALL_GRC_BLOCKS=ON ^
  -DFOBOS_INSTALL_EXAMPLES=ON ^
  -DFOBOS_INSTALL_TOOLS=ON ^
  -DFOBOS_INSTALL_DOCS=ON ^
  -DFOBOS_PACKAGE_BUILD_ID="conda-recipe-draft3-win-radioconda" ^
  -DLIBFOBOS_INCLUDE_DIRS="%INSTALL_PREFIX%\include" ^
  -DLIBFOBOS_LIBRARIES="%INSTALL_PREFIX%\lib\fobos.lib" ^
  -DLIBFOBOS_SDR_AGILE_INCLUDE_DIRS="%INSTALL_PREFIX%\include" ^
  -DLIBFOBOS_SDR_AGILE_LIBRARIES="%INSTALL_PREFIX%\lib\fobos_sdr.lib"
if errorlevel 1 exit /b 1

cmake --build "%REPO_ROOT%\build-conda-soapy" --config Release
if errorlevel 1 exit /b 1

cmake --install "%REPO_ROOT%\build-conda-soapy"
if errorlevel 1 exit /b 1

REM Clean accidental Python bytecode if the source archive contained it.
if exist "%INSTALL_PREFIX%\share\SoapyFobosSDR\tools\__pycache__" rmdir /S /Q "%INSTALL_PREFIX%\share\SoapyFobosSDR\tools\__pycache__"
if exist "%INSTALL_PREFIX%\share\SoapyFobosSDR\examples\__pycache__" rmdir /S /Q "%INSTALL_PREFIX%\share\SoapyFobosSDR\examples\__pycache__"

echo === Installed Fobos package files ===
dir "%INSTALL_PREFIX%\bin\fobos*.dll"
dir "%INSTALL_PREFIX%\lib\fobos*.lib"
dir "%INSTALL_PREFIX%\share\SoapyFobosSDR" /S /B

exit /b 0
