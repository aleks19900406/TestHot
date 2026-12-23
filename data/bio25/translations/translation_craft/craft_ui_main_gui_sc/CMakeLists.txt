#cmake_minimum_required(VERSION 3.15)
cmake_minimum_required(VERSION 3.20)

message(NOTE " CMakeList: SCSolution")

file(GLOB_RECURSE SCSOLUTION_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/Solution/**/*
    ${CMAKE_CURRENT_SOURCE_DIR}/.Translator/**/*
    ${CMAKE_CURRENT_SOURCE_DIR}/CraftV1.scs
)

set(SCSOLUTION_ASSET_OUTPUT_DIR "${CMAKE_CURRENT_BINARY_DIR}/Output")
set(SCSOLUTION_ASSET_NAME "CanderaGui")
set(SCSOLUTION_ASSET_DIR "${SCSOLUTION_ASSET_OUTPUT_DIR}/Assets")
set(SCSOLUTION_ASSET_BIN_FILE "${SCSOLUTION_ASSET_DIR}/${SCSOLUTION_ASSET_NAME}.bin")
set(SCSOLUTION_ASSET_HEADER_FILE "${SCSOLUTION_ASSET_DIR}/${SCSOLUTION_ASSET_NAME}.h")

if (WIN32)
    set(SCSOLUTION_DIR_WIN ${CMAKE_CURRENT_SOURCE_DIR})
    set(SCSOLUTION_ASSET_BIN_FILE_WIN ${SCSOLUTION_ASSET_BIN_FILE})
#elseif(UNIX)
#elseif(
else()
#    execute_process(COMMAND wslpath -am ${CMAKE_CURRENT_SOURCE_DIR}
#        OUTPUT_VARIABLE SCSOLUTION_DIR_WIN
#        OUTPUT_STRIP_TRAILING_WHITESPACE
#    )
#    file(MAKE_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR})
#    execute_process(COMMAND wslpath -am ${CMAKE_CURRENT_BINARY_DIR}
#        OUTPUT_VARIABLE SCSOLUTION_BINARY_DIR_WIN
#        OUTPUT_STRIP_TRAILING_WHITESPACE
#    )
#    set(SCSOLUTION_ASSET_BIN_FILE_WIN "${SCSOLUTION_BINARY_DIR_WIN}/Output/Assets/${SCSOLUTION_ASSET_NAME}.bin")
	set(SCSOLUTION_DIR_WIN ${CMAKE_CURRENT_SOURCE_DIR})
    set(SCSOLUTION_ASSET_BIN_FILE_WIN ${SCSOLUTION_ASSET_BIN_FILE})
#else()
#    message(FATAL_ERROR "Platform not supported")
endif()

message(" SCSOLUTION_ASSET_BIN_FILE = ${SCSOLUTION_ASSET_BIN_FILE}") # = C:/gorenje/projekti/bio24/craft/main_app/craft_ui_main_app/build/craft_ui_main_app_application/SCSolutino/Output/Assets/CanderaGui.bin
message(" SCSOLUTION_ASSET_HEADER_FILE = ${SCSOLUTION_ASSET_HEADER_FILE}") # = C:/gorenje/projekti/bio24/craft/main_app/craft_ui_main_app/build/craft_ui_main_app_application/SCSolutino/Output/Assets/CanderaGui.h
message(" SCSOLUTION_DIR_WIN = ${SCSOLUTION_DIR_WIN}") # = null
message(" SCSOLUTION_ASSET_BIN_FILE_WIN = ${SCSOLUTION_ASSET_BIN_FILE_WIN}") # = /Output/Assets/CanderaGui.bin


# Ensure version files
set(version_files_path  "${CMAKE_CURRENT_SOURCE_DIR}/Solution/Resources/Versions")
list(APPEND version_files Assets CGI CGIA SCHost)
foreach(version_file ${version_files})
    set(input_file "${CMAKE_CURRENT_SOURCE_DIR}/Scripts/resources/dummy_versions/RawResource_${version_file}_version.bin")
    set(output_file "${version_files_path}/RawResource_${version_file}_version.bin")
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
#add_custom_command(
#    OUTPUT
#        "${version_files_path}/fake.bin"  # Fake - always run
#        "${version_files_path}/RawResource_Assets_version.bin"
#        "${version_files_path}/RawResource_CGI_version.bin"
#        "${version_files_path}/RawResource_CGIA_version.bin"
#        "${version_files_path}/RawResource_SCHost_version.bin"
#    COMMAND
#        ${Python3_EXECUTABLE}
#        "${SCSOLUTION_DIR_WIN}/Scripts/version_generator.py"
#    COMMENT "Generate versions assets."
#    VERBATIM
#)

# Solution generation target
add_custom_target(SCSolution-Generate DEPENDS
    ${SCSOLUTION_ASSET_BIN_FILE}
    ${SCSOLUTION_ASSET_HEADER_FILE}
)

if (WIN32)
    add_custom_command(
        OUTPUT
        ${SCSOLUTION_ASSET_BIN_FILE}
        ${SCSOLUTION_ASSET_HEADER_FILE}
        COMMAND
        "${CMAKE_CURRENT_SOURCE_DIR}/../CgiStudio/bin/SceneComposer/FTCCmd.exe"
        Generate "${SCSOLUTION_DIR_WIN}/CraftV1.scs"
        /ShaderCompiler Simulation
        /Asset "${SCSOLUTION_ASSET_BIN_FILE_WIN}"
        #/SCHost "$<TARGET_FILE:SCHostDll>"					# wrong path
		/SCHost "${SCSOLUTION_DIR_WIN}/Output/SCHost.dll" 	# correct path
        DEPENDS
        ${SCSOLUTION_SOURCES}
        COMMAND
        ${CMAKE_COMMAND} -E copy_if_different
        ${SCSOLUTION_ASSET_BIN_FILE}
        ${CMAKE_BINARY_DIR}/CraftV1_sim.bin
    )
#elseif(UNIX)
else()
    add_custom_command(
        OUTPUT
        ${SCSOLUTION_ASSET_BIN_FILE}
        ${SCSOLUTION_ASSET_HEADER_FILE}
        COMMAND
        "${CMAKE_CURRENT_SOURCE_DIR}/../CgiStudio/bin/SceneComposer/FTCCmd.exe"
        Generate "${SCSOLUTION_DIR_WIN}/CraftV1.scs"
        /ShaderCompiler Target
        /Asset "${SCSOLUTION_ASSET_BIN_FILE_WIN}"
        #/SCHost "${SCSOLUTION_DIR_WIN}/../../Asset/SCHost.dll"
		/SCHost "${SCSOLUTION_DIR_WIN}/Output/SCHost.dll"
        DEPENDS
        ${SCSOLUTION_SOURCES}
    )
endif()

# Solution library target
add_library(SCSolutionLib INTERFACE)
#if (UNIX)
#    add_dependencies(SCSolutionLib SCSolution-Generate)
#else()
if (WIN32)
    add_dependencies(SCSolutionLib 
        $<$<CONFIG:Debug>:>
        $<$<CONFIG:Release>:SCSolution-Generate>
        $<$<CONFIG:RelWithDebInfo>:SCSolution-Generate>
        $<$<CONFIG:MinSizeRel>:SCSolution-Generate>
    )
else ()
	add_dependencies(SCSolutionLib SCSolution-Generate)
endif()
target_include_directories(SCSolutionLib INTERFACE ${SCSOLUTION_ASSET_OUTPUT_DIR})
