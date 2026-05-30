########################################################################
#
# Fobos SDR project
# V.T.
# LGPL
#
########################################################################
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

########################################################################
# Project setup
########################################################################
cmake_minimum_required(VERSION 3.7.2)

if(${CMAKE_VERSION} VERSION_LESS "3.12.0")
    project(fobos)
else()
    project(fobos C)
endif()

include(GNUInstallDirs)
message(>>> "CMAKE_INSTALL_LIBDIR: " ${CMAKE_INSTALL_LIBDIR})
set(CMAKE_C_FLAGS, "${CMAKE_C_FLAGS} -std=c99")
########################################################################

########################################################################
# Select the release build type by default to get optimization flags
########################################################################
if(NOT CMAKE_BUILD_TYPE)
   set(CMAKE_BUILD_TYPE "Release")
   message(STATUS "Build type not specified: defaulting to release.")
endif(NOT CMAKE_BUILD_TYPE)
########################################################################

########################################################################
# Compiler specific setup
########################################################################
if(CMAKE_COMPILER_IS_GNUCC AND NOT WIN32)
    ADD_DEFINITIONS(-Wall)
    ADD_DEFINITIONS(-Wextra)
    ADD_DEFINITIONS(-Wno-unused-parameter)
    ADD_DEFINITIONS(-Wno-unused)
    ADD_DEFINITIONS(-Wsign-compare)
    ADD_DEFINITIONS(-ansi)
elseif(MSVC14 OR MSVC14)
    ADD_DEFINITIONS(-D_CRT_SECURE_NO_WARNINGS)
    ADD_DEFINITIONS(-D_TIMESPEC_DEFINED)
endif()
########################################################################

########################################################################
# Find build dependencies
########################################################################
find_package(PkgConfig QUIET)
if(PkgConfig_FOUND)
    pkg_check_modules(LIBUSB_PKG QUIET libusb-1.0)
endif()

find_path(LIBUSB_INCLUDE_DIR
    NAMES libusb-1.0/libusb.h
    HINTS
        ${LIBUSB_INCLUDE_DIRS}
        ${LIBUSB_PKG_INCLUDE_DIRS}
        $ENV{CONDA_PREFIX}/Library/include
        $ENV{INSTALL_PREFIX}/include
        ${CMAKE_PREFIX_PATH}/include
)

find_library(LIBUSB_LIBRARY
    NAMES libusb-1.0 usb-1.0 libusb
    HINTS
        ${LIBUSB_LIBRARIES}
        ${LIBUSB_PKG_LIBRARY_DIRS}
        $ENV{CONDA_PREFIX}/Library/lib
        $ENV{INSTALL_PREFIX}/lib
        ${CMAKE_PREFIX_PATH}/lib
)

find_file(LIBUSB_DLL
    NAMES libusb-1.0.dll
    HINTS
        $ENV{CONDA_PREFIX}/Library/bin
        $ENV{INSTALL_PREFIX}/bin
        ${CMAKE_PREFIX_PATH}/bin
)

if(NOT LIBUSB_INCLUDE_DIR OR NOT LIBUSB_LIBRARY)
    message(FATAL_ERROR "LibUSB 1.0 required. Set CMAKE_PREFIX_PATH to the Radioconda/conda Library prefix or pass LIBUSB_INCLUDE_DIR/LIBUSB_LIBRARY.")
endif()

set(LIBUSB_INCLUDE_DIRS ${LIBUSB_INCLUDE_DIR})
set(LIBUSB_LIBRARIES ${LIBUSB_LIBRARY})
########################################################################

########################################################################
# Install udev rules
########################################################################
install(
    FILES fobos-sdr.rules
    DESTINATION "/etc/udev/rules.d"
    COMPONENT "udev"
    )
########################################################################

########################################################################
# Print Summary
########################################################################
message(>>> "Build: " ${CMAKE_BUILD_TYPE})
message(>>> "OS: " ${CMAKE_SYSTEM_NAME})
message(>>> "VS Platform: " ${CMAKE_VS_PLATFORM_NAME})
message(>>> "LIBUSB_LIBRARIES: " ${LIBUSB_LIBRARIES})
message(>>> "LIBUSB_INCLUDE_DIRS: " ${LIBUSB_INCLUDE_DIRS})
message(>>> "PROJECT_BINARY_DIR: " ${PROJECT_BINARY_DIR})

########################################################################
# Fobos SDR library
########################################################################
add_library(libfobos SHARED fobos/fobos.c)

target_compile_options(libfobos PUBLIC -std=c99)

target_link_libraries(libfobos PRIVATE ${LIBUSB_LIBRARIES})

target_include_directories(libfobos PUBLIC
  $<BUILD_INTERFACE:${CMAKE_SOURCE_DIR}>
  $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
  $<BUILD_INTERFACE:${CMAKE_SOURCE_DIR}>/fobos
  ${LIBUSB_INCLUDE_DIRS}
  )
  
set_target_properties(libfobos PROPERTIES DEFINE_SYMBOL "FOBOS_EXPORTS")
set_target_properties(libfobos PROPERTIES OUTPUT_NAME fobos)
########################################################################

########################################################################
# Install public header files
########################################################################
INSTALL(
    FILES fobos/fobos.h
    DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}
)
########################################################################

########################################################################
# Install built library files & utilities
########################################################################
INSTALL(
    TARGETS libfobos
    RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
    LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
    ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR}
) 
########################################################################

########################################################################
# Create Pkg Config File
########################################################################
FOREACH(inc ${LIBUSB_INCLUDEDIR})
    LIST(APPEND LIBFOBOS_PC_CFLAGS "-I${inc}")
ENDFOREACH(inc)

FOREACH(lib ${LIBUSB_LIBRARY_DIRS})
    LIST(APPEND LIBFOBOS_PC_LIBS "-L${lib}")
ENDFOREACH(lib)

# use space-separation format for the pc file
STRING(REPLACE ";" " " LIBFOBOS_PC_CFLAGS "${LIBFOBOS_PC_CFLAGS}")
STRING(REPLACE ";" " " LIBFOBOS_PC_LIBS "${LIBFOBOS_PC_LIBS}")

set(prefix "${CMAKE_INSTALL_PREFIX}")
set(exec_prefix \${prefix})
set(includedir \${prefix}/include)
set(libdir \${exec_prefix}/lib)

CONFIGURE_FILE(
    ${CMAKE_CURRENT_SOURCE_DIR}/libfobos.pc.in
    ${CMAKE_CURRENT_BINARY_DIR}/libfobos.pc
@ONLY)

INSTALL(
    FILES ${CMAKE_CURRENT_BINARY_DIR}/libfobos.pc
    DESTINATION ${CMAKE_INSTALL_LIBDIR}/pkgconfig
)
########################################################################

########################################################################
# Create uninstall target
########################################################################
configure_file(
    ${CMAKE_SOURCE_DIR}/cmake/cmake_uninstall.cmake.in
    ${CMAKE_CURRENT_BINARY_DIR}/cmake_uninstall.cmake
@ONLY)

add_custom_target(uninstall
    ${CMAKE_COMMAND} -P ${CMAKE_CURRENT_BINARY_DIR}/cmake_uninstall.cmake
)
########################################################################

########################################################################
# Create executable fobos_devinfo
########################################################################
add_executable(fobos_devinfo
    eval/fobos_devinfo_main.c)

target_compile_options(fobos_devinfo PUBLIC -std=c99)

target_link_libraries(fobos_devinfo PRIVATE libfobos)

target_link_libraries(fobos_devinfo PRIVATE ${LIBUSB_LIBRARIES})

target_include_directories(fobos_devinfo PRIVATE ${CMAKE_SOURCE_DIR})

target_include_directories(fobos_devinfo PRIVATE ${CMAKE_SOURCE_DIR}/fobos)
########################################################################

########################################################################
# Create executable fobos_recorder
########################################################################
add_executable(fobos_recorder 
    eval/fobos_recorder_main.c 
    wav/wav_file.c)

target_compile_options(fobos_recorder PUBLIC -std=c99)

target_link_libraries(fobos_recorder PRIVATE libfobos)

target_link_libraries(fobos_recorder PRIVATE ${LIBUSB_LIBRARIES})

target_include_directories(fobos_recorder PRIVATE ${CMAKE_SOURCE_DIR})

target_include_directories(fobos_recorder PRIVATE ${CMAKE_SOURCE_DIR}/fobos)
########################################################################

########################################################################
# Create executable fobos_fwloader
########################################################################
add_executable(fobos_fwloader
    eval/fobos_fwloader_main.c)

target_compile_options(fobos_fwloader PUBLIC -std=c99)

target_link_libraries(fobos_fwloader PRIVATE libfobos)

target_link_libraries(fobos_fwloader PRIVATE ${LIBUSB_LIBRARIES})

target_include_directories(fobos_fwloader PRIVATE ${CMAKE_SOURCE_DIR})

target_include_directories(fobos_fwloader PRIVATE ${CMAKE_SOURCE_DIR}/fobos)
########################################################################


########################################################################
# Install command line utilities
########################################################################
INSTALL(
    TARGETS fobos_devinfo fobos_recorder fobos_fwloader
    RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
)
########################################################################

########################################################################
# Directories
########################################################################
set(CMAKE_ARCHIVE_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/lib)
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/lib)
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/bin)
########################################################################
