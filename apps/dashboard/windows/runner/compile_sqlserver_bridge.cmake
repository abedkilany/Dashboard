# Run the compiler outside Visual Studio's relative-path rewriting.
# CMAKE_CURRENT_LIST_DIR is the actual source directory of this script.
set(BRIDGE_SOURCE "${CMAKE_CURRENT_LIST_DIR}/sqlserver_bridge.cs")
foreach(input IN ITEMS BRIDGE_SOURCE BRIDGE_CSC BRIDGE_JSON_ASSEMBLY)
  if(NOT EXISTS "${${input}}")
    message(FATAL_ERROR "SQL bridge input not found: ${input} = ${${input}}")
  endif()
endforeach()
if(NOT IS_ABSOLUTE "${BRIDGE_OUTPUT}")
  message(FATAL_ERROR "SQL bridge output must be absolute")
endif()
get_filename_component(OUTPUT_DIR "${BRIDGE_OUTPUT}" DIRECTORY)
file(MAKE_DIRECTORY "${OUTPUT_DIR}")
file(TO_NATIVE_PATH "${BRIDGE_SOURCE}" SOURCE_NATIVE)
file(TO_NATIVE_PATH "${BRIDGE_JSON_ASSEMBLY}" JSON_NATIVE)
file(TO_NATIVE_PATH "${BRIDGE_OUTPUT}" OUTPUT_NATIVE)
execute_process(
  COMMAND "${BRIDGE_CSC}" /nologo /target:winexe /platform:x64 /optimize+
    "/reference:${JSON_NATIVE}" /reference:System.Data.dll
    "/out:${OUTPUT_NATIVE}" "${SOURCE_NATIVE}"
  WORKING_DIRECTORY "${CMAKE_CURRENT_LIST_DIR}"
  RESULT_VARIABLE COMPILER_RESULT)
if(NOT "${COMPILER_RESULT}" STREQUAL "0")
  message(FATAL_ERROR "SQL bridge compiler failed: ${COMPILER_RESULT}")
endif()
if(NOT EXISTS "${BRIDGE_OUTPUT}")
  message(FATAL_ERROR "SQL bridge executable was not generated")
endif()
