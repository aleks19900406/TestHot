cmake_minimum_required(VERSION 3.15)

file(GLOB_RECURSE SCSOLUTION_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/Solution/**/*
    ${CMAKE_CURRENT_SOURCE_DIR}/.Translator/**/*
    ${CMAKE_CURRENT_SOURCE_DIR}/elements.scs
)

set(SCSOLUTION_ASSET_OUTPUT_DIR "${CMAKE_CURRENT_BINARY_DIR}/Output")
set(SCSOLUTION_ASSET_NAME "ElementsGui")
set(SCSOLUTION_ASSET_DIR
    "${SCSOLUTION_ASSET_OUTPUT_DIR}/Assets")
set(SCSOLUTION_ASSET_BIN_FILE
    "${SCSOLUTION_ASSET_DIR}/${SCSOLUTION_ASSET_NAME}.bin")
set(SCSOLUTION_ASSET_HEADER_FILE
    "${SCSOLUTION_ASSET_DIR}/${SCSOLUTION_ASSET_NAME}.h")
set(SCSOLUTION_COLORS_HEADER_FILE
    "${SCSOLUTION_ASSET_DIR}/Colors.h")

if (WIN32)
    set(SCSOLUTION_DIR_WIN ${CMAKE_CURRENT_SOURCE_DIR})
    set(SCSOLUTION_ASSET_BIN_FILE_WIN ${SCSOLUTION_ASSET_BIN_FILE})
elseif(UNIX)
    execute_process(COMMAND wslpath -am ${CMAKE_CURRENT_SOURCE_DIR}
        OUTPUT_VARIABLE SCSOLUTION_DIR_WIN
        OUTPUT_STRIP_TRAILING_WHITESPACE
    )
    file(MAKE_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR})
    execute_process(COMMAND wslpath -am ${CMAKE_CURRENT_BINARY_DIR}
        OUTPUT_VARIABLE SCSOLUTION_BINARY_DIR_WIN
        OUTPUT_STRIP_TRAILING_WHITESPACE
    )
    set(SCSOLUTION_ASSET_BIN_FILE_WIN "${SCSOLUTION_BINARY_DIR_WIN}/Output/Assets/${SCSOLUTION_ASSET_NAME}.bin")
else()
    message(FATAL_ERROR "Platform not supported")
endif()

# Ensure version files
set(version_files_path  "${CMAKE_CURRENT_SOURCE_DIR}/Solution/Resources/Versions")
list(APPEND sc_version_files "_Assets_" "_CGI_" "_CGIA_" "_SCHost_" "_")
foreach(version_file ${sc_version_files})
    set(input_file "${CMAKE_CURRENT_SOURCE_DIR}/Scripts/resources/dummy_versions/RawResource${version_file}version.bin")
    set(output_file "${version_files_path}/RawResource${version_file}version.bin")
    if(NOT EXISTS "${output_file}")
        configure_file("${input_file}" "${output_file}" COPYONLY)
    endif()
endforeach()

file(MAKE_DIRECTORY "${SCSOLUTION_ASSET_DIR}")
configure_file(
    "${CMAKE_CURRENT_SOURCE_DIR}/Scripts/resources/CgiVersion.h"
    "${SCSOLUTION_ASSET_DIR}/"
    COPYONLY
)

configure_file(
    "${CMAKE_CURRENT_SOURCE_DIR}/Scripts/resources/ScSolutionVersion.h"
    "${SCSOLUTION_ASSET_DIR}"
    COPYONLY
)

# Version target
add_custom_command(
    OUTPUT
        "${version_files_path}/fake.bin"  # Fake - always run
        "${version_files_path}/RawResource_Assets_version.bin"
        "${version_files_path}/RawResource_CGI_version.bin"
        "${version_files_path}/RawResource_CGIA_version.bin"
        "${version_files_path}/RawResource_SCHost_version.bin"
        "${version_files_path}/RawResource_version.bin"
    COMMAND
        ${Python3_EXECUTABLE}
        "${SCSOLUTION_DIR_WIN}/Scripts/version_generator.py"
    COMMENT "Generate versions assets."
    VERBATIM
)

# Solution generation target
add_custom_target(SCSolution-Generate DEPENDS
    ${SCSOLUTION_ASSET_BIN_FILE}
    ${SCSOLUTION_ASSET_HEADER_FILE}
    ${SCSOLUTION_COLORS_HEADER_FILE}
)

if (WIN32)
    add_custom_command(
        OUTPUT
        ${SCSOLUTION_ASSET_BIN_FILE}
        ${SCSOLUTION_ASSET_HEADER_FILE}
        COMMAND
        "${CMAKE_CURRENT_SOURCE_DIR}/../CgiStudio/bin/SceneComposer/FTCCmd.exe"
        Generate "${SCSOLUTION_DIR_WIN}/elements.scs"
        /ShaderCompiler Simulation
        /Asset "${SCSOLUTION_ASSET_BIN_FILE_WIN}"
        /SCHost "$<TARGET_FILE:SCHostDll>"
        /Config ${SCSOLUTION_DIR_WIN}/Configuration.sccfg
        DEPENDS
        ${SCSOLUTION_SOURCES}
    )
elseif(UNIX)
    add_custom_command(
        OUTPUT
        ${SCSOLUTION_ASSET_BIN_FILE}
        ${SCSOLUTION_ASSET_HEADER_FILE}
        COMMAND
        "${CMAKE_CURRENT_SOURCE_DIR}/../CgiStudio/bin/SceneComposer/FTCCmd.exe"
        Generate "${SCSOLUTION_DIR_WIN}/elements.scs"
        /ShaderCompiler Target
        /Asset "${SCSOLUTION_ASSET_BIN_FILE_WIN}"
        /SCHost "${SCSOLUTION_DIR_WIN}/../../Asset/SCHost.dll"
        /Config ${SCSOLUTION_DIR_WIN}/Configuration.sccfg
        DEPENDS
        ${SCSOLUTION_SOURCES}
    )
endif()

add_custom_command(
    OUTPUT
        ${SCSOLUTION_COLORS_HEADER_FILE}
    MAIN_DEPENDENCY
        ${CMAKE_CURRENT_SOURCE_DIR}/elements.scs
    COMMAND
        ${Python3_EXECUTABLE}
        "-m"
        "tools.defines_exporter"
        "--solution-dir"
        "${CMAKE_CURRENT_SOURCE_DIR}"
        "--output-dir"
        "${SCSOLUTION_ASSET_DIR}"
    WORKING_DIRECTORY
        "${CMAKE_CURRENT_SOURCE_DIR}/../../tools"
)

# Solution library target
add_library(SCSolutionLib INTERFACE)
if (UNIX)
    add_dependencies(SCSolutionLib SCSolution-Generate)
else()
    add_dependencies(SCSolutionLib 
        $<$<CONFIG:Debug>:>
        $<$<CONFIG:Release>:SCSolution-Generate>
        $<$<CONFIG:RelWithDebInfo>:SCSolution-Generate>
        $<$<CONFIG:MinSizeRel>:SCSolution-Generate>
    )
endif()
target_include_directories(SCSolutionLib INTERFACE ${SCSOLUTION_ASSET_OUTPUT_DIR})
