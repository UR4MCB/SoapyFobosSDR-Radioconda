########################################################################
# Soapy SDR support module for RigExpert Fobos SDR devices
# GNU Radio / Radioconda staging repository layout
# License: LGPL-2.1+
########################################################################
cmake_minimum_required(VERSION 3.16)
project(SoapyFobosSDR VERSION 1.4.6 LANGUAGES CXX)

include(GNUInstallDirs)

# Packaging/install switches. Keep defaults ON for the validated Radioconda bundle,
# but make future split packages possible without changing source layout.
option(FOBOS_INSTALL_GRC_BLOCKS "Install GNU Radio Companion block definitions" ON)
option(FOBOS_INSTALL_EXAMPLES "Install GNU Radio examples and Fobos Pro Console showcase" ON)
option(FOBOS_INSTALL_TOOLS "Install Python diagnostics and helper launchers" ON)
option(FOBOS_INSTALL_DOCS "Install project documentation" ON)

set(FOBOS_SHARE_DIR "${CMAKE_INSTALL_DATADIR}/SoapyFobosSDR" CACHE STRING
    "Relative install path for SoapyFobosSDR examples, tools and documentation")
set(FOBOS_PACKAGE_BUILD_ID "local" CACHE STRING
    "Human-readable package build identifier installed with package metadata")

set(SOAPY_SDR_MODULE_VERSION "${PROJECT_VERSION}" CACHE STRING "SoapySDR module version" FORCE)
list(APPEND CMAKE_MODULE_PATH ${CMAKE_CURRENT_SOURCE_DIR})

set(CMAKE_CXX_STANDARD 11)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(SoapySDR "0.4.0" NO_MODULE REQUIRED)
find_package(LIBFOBOS REQUIRED)
find_package(LIBFOBOS_SDR_AGILE REQUIRED)

SOAPY_SDR_MODULE_UTIL(
    TARGET FobosSDRSupport
    SOURCES
        SoapyFobosSDR.hpp
        Registration.cpp
        Settings.cpp
        Streaming.cpp
    LIBRARIES
        ${LIBFOBOS_LIBRARIES}
        ${LIBFOBOS_SDR_AGILE_LIBRARIES}
)

target_include_directories(FobosSDRSupport PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}
    ${LIBFOBOS_INCLUDE_DIRS}
    ${LIBFOBOS_SDR_AGILE_INCLUDE_DIRS}
)

target_link_libraries(FobosSDRSupport PRIVATE
    ${LIBFOBOS_LIBRARIES}
    ${LIBFOBOS_SDR_AGILE_LIBRARIES}
)

if(MSVC)
    target_compile_definitions(FobosSDRSupport PRIVATE _CRT_SECURE_NO_WARNINGS)
endif()

set_target_properties(FobosSDRSupport PROPERTIES VERSION ${PROJECT_VERSION})

########################################################################
# GNU Radio Companion blocks, examples, showcase app and diagnostics
########################################################################
set(GR_FOBOS_BLOCKS_DIR "${CMAKE_INSTALL_DATADIR}/gnuradio/grc/blocks" CACHE STRING
    "Relative install path for GNU Radio Companion block definitions")

file(GLOB GR_FOBOS_BLOCK_DEFS CONFIGURE_DEPENDS
    ${CMAKE_CURRENT_SOURCE_DIR}/gnuradio/blocks/*.block.yml)
file(GLOB GR_FOBOS_FLOWGRAPHS CONFIGURE_DEPENDS
    ${CMAKE_CURRENT_SOURCE_DIR}/gnuradio/examples/*.grc)
file(GLOB GR_FOBOS_CONSOLE_APPS CONFIGURE_DEPENDS
    ${CMAKE_CURRENT_SOURCE_DIR}/examples/fobos_pro_console/*.py
    ${CMAKE_CURRENT_SOURCE_DIR}/examples/fobos_pro_console/*.bat)

if(FOBOS_INSTALL_GRC_BLOCKS)
    install(FILES ${GR_FOBOS_BLOCK_DEFS}
        DESTINATION ${GR_FOBOS_BLOCKS_DIR}
        COMPONENT fobos_grc)
endif()

if(FOBOS_INSTALL_EXAMPLES)
    install(FILES ${GR_FOBOS_FLOWGRAPHS}
        DESTINATION ${FOBOS_SHARE_DIR}/examples
        COMPONENT fobos_examples)
    install(FILES ${GR_FOBOS_CONSOLE_APPS}
        DESTINATION ${FOBOS_SHARE_DIR}/examples
        COMPONENT fobos_examples)
endif()

if(FOBOS_INSTALL_TOOLS AND EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/tools")
    install(DIRECTORY tools/
        DESTINATION ${FOBOS_SHARE_DIR}/tools
        COMPONENT fobos_tools
        FILES_MATCHING
            PATTERN "*.py"
            PATTERN "*.bat"
            PATTERN "*.md")
endif()

if(FOBOS_INSTALL_DOCS AND EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/docs")
    install(DIRECTORY docs/
        DESTINATION ${FOBOS_SHARE_DIR}/docs
        COMPONENT fobos_docs
        FILES_MATCHING
            PATTERN "*.md"
            PATTERN "*.png")
endif()

configure_file(
    "${CMAKE_CURRENT_SOURCE_DIR}/cmake/SoapyFobosSDRPackageVersion.txt.in"
    "${CMAKE_CURRENT_BINARY_DIR}/SoapyFobosSDRPackageVersion.txt"
    @ONLY)

if(FOBOS_INSTALL_DOCS)
    install(FILES "${CMAKE_CURRENT_BINARY_DIR}/SoapyFobosSDRPackageVersion.txt"
        DESTINATION ${FOBOS_SHARE_DIR}/docs
        COMPONENT fobos_docs)
endif()

configure_file(
    "${CMAKE_CURRENT_SOURCE_DIR}/cmake/cmake_uninstall.cmake.in"
    "${CMAKE_CURRENT_BINARY_DIR}/cmake_uninstall.cmake"
    IMMEDIATE @ONLY)

add_custom_target(uninstall
    "${CMAKE_COMMAND}" -P "${CMAKE_CURRENT_BINARY_DIR}/cmake_uninstall.cmake")
