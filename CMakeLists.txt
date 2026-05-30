########################################################################
# Soapy SDR support module for RigExpert Fobos SDR devices
# GNU Radio / Radioconda staging repository layout
# License: LGPL-2.1+
########################################################################
cmake_minimum_required(VERSION 3.16)
project(SoapyFobosSDR VERSION 1.4.6 LANGUAGES CXX)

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
set(GR_FOBOS_BLOCKS_DIR "share/gnuradio/grc/blocks" CACHE STRING
    "Relative install path for GNU Radio Companion block definitions")

file(GLOB GR_FOBOS_BLOCK_DEFS CONFIGURE_DEPENDS
    ${CMAKE_CURRENT_SOURCE_DIR}/gnuradio/blocks/*.block.yml)
file(GLOB GR_FOBOS_FLOWGRAPHS CONFIGURE_DEPENDS
    ${CMAKE_CURRENT_SOURCE_DIR}/gnuradio/examples/*.grc)
file(GLOB GR_FOBOS_CONSOLE_APPS CONFIGURE_DEPENDS
    ${CMAKE_CURRENT_SOURCE_DIR}/examples/fobos_pro_console/*.py
    ${CMAKE_CURRENT_SOURCE_DIR}/examples/fobos_pro_console/*.bat)

install(FILES ${GR_FOBOS_BLOCK_DEFS}
    DESTINATION ${GR_FOBOS_BLOCKS_DIR})
install(FILES ${GR_FOBOS_FLOWGRAPHS}
    DESTINATION share/SoapyFobosSDR/examples)
install(FILES ${GR_FOBOS_CONSOLE_APPS}
    DESTINATION share/SoapyFobosSDR/examples)

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/tools")
    install(DIRECTORY tools/
        DESTINATION share/SoapyFobosSDR/tools
        FILES_MATCHING
            PATTERN "*.py"
            PATTERN "*.bat"
            PATTERN "*.md")
endif()

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/docs")
    install(DIRECTORY docs/
        DESTINATION share/SoapyFobosSDR/docs
        FILES_MATCHING PATTERN "*.md")
endif()

configure_file(
    "${CMAKE_CURRENT_SOURCE_DIR}/cmake/cmake_uninstall.cmake.in"
    "${CMAKE_CURRENT_BINARY_DIR}/cmake_uninstall.cmake"
    IMMEDIATE @ONLY)

add_custom_target(uninstall
    "${CMAKE_COMMAND}" -P "${CMAKE_CURRENT_BINARY_DIR}/cmake_uninstall.cmake")
