cmake_minimum_required(VERSION 3.24)
project(FreeIDEMaterialIconPlugin VERSION 1.0.0 LANGUAGES CXX)

option(MATERIAL_ICON_BUILD_PLUGIN "Build the native icon theme module" ON)
option(MATERIAL_ICON_BUILD_TESTS "Build standalone icon matching tests" OFF)
if (MATERIAL_ICON_BUILD_TESTS)
    enable_testing()
    add_executable(material_icon_tests tests/icon_map.cpp icon_map.cpp)
    target_compile_features(material_icon_tests PRIVATE cxx_std_20)
    target_include_directories(material_icon_tests PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}")
    add_test(NAME material_icon.map COMMAND material_icon_tests "${CMAKE_CURRENT_SOURCE_DIR}/resources/raw/icon-theme.map")
endif ()
if (NOT MATERIAL_ICON_BUILD_PLUGIN)
    return()
endif ()

set(HUXERUI_HOME "$ENV{HUXERUI_HOME}" CACHE PATH "HuxerUI SDK directory")
if (ANDROID)
    find_package(HuxerUI CONFIG REQUIRED PATHS "${HUXERUI_HOME}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
elseif ((WIN32 AND MSVC AND CMAKE_CXX_COMPILER_ARCHITECTURE_ID STREQUAL "x64")
        OR CMAKE_SYSTEM_NAME STREQUAL "Darwin"
        OR (CMAKE_SYSTEM_NAME STREQUAL "Linux" AND CMAKE_SYSTEM_PROCESSOR MATCHES "^(aarch64|arm64|x86_64|amd64)$"))
    find_package(HuxerUI CONFIG REQUIRED COMPONENTS shared HINTS "${HUXERUI_HOME}")
else ()
    message(FATAL_ERROR "This FreeIDE plugin package requires Android, macOS, Linux arm64/x86_64 (glibc), or Windows x64 with the MSVC ABI")
endif ()

set(FREEIDE_PLUGIN_SDK "" CACHE PATH "FreeIDE plugin SDK directory for the selected build configuration")
if (NOT EXISTS "${FREEIDE_PLUGIN_SDK}/PluginKit.cmake"
        OR NOT EXISTS "${FREEIDE_PLUGIN_SDK}/PluginKitHostTool.cmake"
        OR NOT EXISTS "${FREEIDE_PLUGIN_SDK}/freeide_icon_theme.h"
        OR NOT EXISTS "${FREEIDE_PLUGIN_SDK}/cpp-abi.txt")
    message(FATAL_ERROR "Set FREEIDE_PLUGIN_SDK to the output of FreeIDE-plugin-sdk with freeide_icon_theme.h")
endif ()
include("${FREEIDE_PLUGIN_SDK}/PluginKit.cmake")

# Keep originals in the source tree. Bundle PNG bytes into one raw resource to avoid
# thousands of file opens during package inspection, installation, and activation.
find_package(Python3 REQUIRED COMPONENTS Interpreter)
file(GLOB icon_inputs CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/resources/raw/icons/*.png")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    ${icon_inputs} resources/raw/icon-theme.map resources/raw/upstream.json
    resources/raw/LICENSE resources/raw/LICENSE-Lib-PluginKit.txt pack_icons.py)
set(packed_resources "${CMAKE_CURRENT_BINARY_DIR}/packed-resources")
execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/pack_icons.py"
    "${CMAKE_CURRENT_SOURCE_DIR}/resources/raw" "${packed_resources}/raw"
    COMMAND_ERROR_IS_FATAL ANY)

add_library(freeide-material-icon MODULE material_icon.cpp icon_map.cpp)
hpk_add_plugin(freeide-material-icon MANIFEST plugin.json.in
    RESOURCE_ROOT "${packed_resources}" RESOURCE_NAMESPACE freeide_material_icon)
file(READ "${FREEIDE_PLUGIN_SDK}/cpp-abi.txt" freeide_plugin_abi)
if (CMAKE_SYSTEM_NAME STREQUAL "Linux")
    string(FIND "${freeide_plugin_abi}" "-${HuxerUI_VERSION}:" version_offset)
    if (version_offset LESS 0)
        message(FATAL_ERROR "FreeIDE SDK ABI ${freeide_plugin_abi} does not match HuxerUI ${HuxerUI_VERSION}")
    endif ()
    # Resolve the framework already loaded by FreeIDE. Never ship build-machine paths.
    set_target_properties(freeide-material-icon PROPERTIES SKIP_BUILD_RPATH ON)
endif ()
target_compile_definitions(freeide-material-icon PRIVATE "FREEIDE_EXPECTED_PLUGIN_ABI=\"${freeide_plugin_abi}\"")
