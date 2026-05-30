########################################################################
# - Try to find libfobos_sdr (Agile Fobos SDR API)
# Once done this will define:
#  LIBFOBOS_SDR_AGILE_FOUND
#  LIBFOBOS_SDR_AGILE_INCLUDE_DIRS
#  LIBFOBOS_SDR_AGILE_LIBRARIES
#  LIBFOBOS_SDR_AGILE_LIB_DIRS
########################################################################
find_package(PkgConfig)
if(PKG_CONFIG_FOUND)
    pkg_check_modules(FOBOS_SDR_PKG QUIET libfobos_sdr)
endif()

find_path(LIBFOBOS_SDR_AGILE_INCLUDE_DIRS
    NAMES fobos_sdr.h
    HINTS
        ${FOBOS_SDR_PKG_INCLUDE_DIRS}
        $ENV{FOBOS_SDR_DIR}/include
        $ENV{FOBOS_DIR}/include
        $ENV{CONDA_PREFIX}/include
    PATHS
        /usr/local/include /usr/include /opt/include /opt/local/include)

find_library(LIBFOBOS_SDR_AGILE_LIBRARIES
    NAMES fobos_sdr libfobos_sdr
    HINTS
        ${FOBOS_SDR_PKG_LIBRARY_DIRS}
        $ENV{FOBOS_SDR_DIR}/lib
        $ENV{FOBOS_SDR_DIR}/x64
        $ENV{FOBOS_SDR_DIR}/x86
        $ENV{FOBOS_DIR}/lib
        $ENV{CONDA_PREFIX}/lib
        $ENV{CONDA_PREFIX}/Library/lib
    PATHS
        /usr/local/lib /usr/lib /opt/lib /opt/local/lib)

include(FindPackageHandleStandardArgs)
find_package_handle_standard_args(LIBFOBOS_SDR_AGILE DEFAULT_MSG
    LIBFOBOS_SDR_AGILE_LIBRARIES LIBFOBOS_SDR_AGILE_INCLUDE_DIRS)

if(LIBFOBOS_SDR_AGILE_LIBRARIES)
    get_filename_component(LIBFOBOS_SDR_AGILE_LIB_DIRS "${LIBFOBOS_SDR_AGILE_LIBRARIES}" DIRECTORY)
endif()

mark_as_advanced(LIBFOBOS_SDR_AGILE_INCLUDE_DIRS LIBFOBOS_SDR_AGILE_LIBRARIES LIBFOBOS_SDR_AGILE_LIB_DIRS)
message(STATUS "LIBFOBOS_SDR_AGILE_INCLUDE_DIRS: ${LIBFOBOS_SDR_AGILE_INCLUDE_DIRS}")
message(STATUS "LIBFOBOS_SDR_AGILE_LIBRARIES:    ${LIBFOBOS_SDR_AGILE_LIBRARIES}")
message(STATUS "LIBFOBOS_SDR_AGILE_LIB_DIRS:     ${LIBFOBOS_SDR_AGILE_LIB_DIRS}")
