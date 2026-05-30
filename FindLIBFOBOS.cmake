########################################################################
# - Try to find libfobos (regular/classic Fobos SDR API)
# Once done this will define:
#  LIBFOBOS_FOUND
#  LIBFOBOS_INCLUDE_DIRS
#  LIBFOBOS_LIBRARIES
#  LIBFOBOS_LIB_DIRS
########################################################################
find_package(PkgConfig)
if(PKG_CONFIG_FOUND)
    pkg_check_modules(FOBOS_PKG QUIET libfobos)
endif()

find_path(LIBFOBOS_INCLUDE_DIRS
    NAMES fobos.h
    HINTS
        ${FOBOS_PKG_INCLUDE_DIRS}
        $ENV{FOBOS_DIR}/include
        $ENV{CONDA_PREFIX}/include
    PATHS
        /usr/local/include /usr/include /opt/include /opt/local/include)

find_library(LIBFOBOS_LIBRARIES
    NAMES fobos libfobos
    HINTS
        ${FOBOS_PKG_LIBRARY_DIRS}
        $ENV{FOBOS_DIR}/lib
        $ENV{FOBOS_DIR}/x64
        $ENV{FOBOS_DIR}/x86
        $ENV{CONDA_PREFIX}/lib
        $ENV{CONDA_PREFIX}/Library/lib
    PATHS
        /usr/local/lib /usr/lib /opt/lib /opt/local/lib)

include(FindPackageHandleStandardArgs)
find_package_handle_standard_args(LIBFOBOS DEFAULT_MSG
    LIBFOBOS_LIBRARIES LIBFOBOS_INCLUDE_DIRS)

if(LIBFOBOS_LIBRARIES)
    get_filename_component(LIBFOBOS_LIB_DIRS "${LIBFOBOS_LIBRARIES}" DIRECTORY)
endif()

mark_as_advanced(LIBFOBOS_INCLUDE_DIRS LIBFOBOS_LIBRARIES LIBFOBOS_LIB_DIRS)
message(STATUS "LIBFOBOS_INCLUDE_DIRS: ${LIBFOBOS_INCLUDE_DIRS}")
message(STATUS "LIBFOBOS_LIBRARIES:    ${LIBFOBOS_LIBRARIES}")
message(STATUS "LIBFOBOS_LIB_DIRS:     ${LIBFOBOS_LIB_DIRS}")
