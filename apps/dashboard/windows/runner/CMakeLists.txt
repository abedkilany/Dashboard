cmake_minimum_required(VERSION 3.14)
project(runner LANGUAGES CXX)

add_executable(${BINARY_NAME} WIN32
  "main.cpp"
  "runner.exe.manifest"
  "${FLUTTER_MANAGED_DIR}/generated_plugin_registrant.cc")
apply_standard_settings(${BINARY_NAME})
target_link_libraries(${BINARY_NAME} PRIVATE flutter flutter_wrapper_app "dwmapi.lib" "ole32.lib" "crypt32.lib")
target_include_directories(${BINARY_NAME} PRIVATE "${CMAKE_SOURCE_DIR}")
target_link_options(${BINARY_NAME} PRIVATE
  "/MANIFEST:EMBED"
  "/MANIFESTINPUT:${CMAKE_CURRENT_SOURCE_DIR}/runner.exe.manifest")
add_dependencies(${BINARY_NAME} flutter_assemble)

# Compile the private SQL bridge against the Windows in-box .NET Framework.
set(SQL_BRIDGE_CSC "$ENV{WINDIR}/Microsoft.NET/Framework64/v4.0.30319/csc.exe")
find_file(SQL_BRIDGE_JSON_ASSEMBLY System.Web.Extensions.dll
  PATHS "C:/Program Files (x86)/Reference Assemblies/Microsoft/Framework/.NETFramework/v4.8"
        "$ENV{WINDIR}/Microsoft.NET/Framework64/v4.0.30319"
  NO_DEFAULT_PATH)
if(NOT EXISTS "${SQL_BRIDGE_CSC}" OR NOT SQL_BRIDGE_JSON_ASSEMBLY)
  message(FATAL_ERROR "Windows .NET Framework compiler/reference assembly unavailable")
endif()
set(SQL_BRIDGE_OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/dashboard_sqlserver_bridge.exe")
add_custom_command(OUTPUT "${SQL_BRIDGE_OUTPUT}"
  COMMAND "${CMAKE_COMMAND}"
    "-DBRIDGE_CSC=${SQL_BRIDGE_CSC}"
    "-DBRIDGE_JSON_ASSEMBLY=${SQL_BRIDGE_JSON_ASSEMBLY}"
    "-DBRIDGE_OUTPUT=${SQL_BRIDGE_OUTPUT}"
    -P "${CMAKE_CURRENT_SOURCE_DIR}/compile_sqlserver_bridge.cmake"
  WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
  DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/sqlserver_bridge.cs"
          "${CMAKE_CURRENT_SOURCE_DIR}/compile_sqlserver_bridge.cmake"
  VERBATIM)
add_custom_target(dashboard_sqlserver_bridge ALL DEPENDS "${SQL_BRIDGE_OUTPUT}")
add_dependencies(${BINARY_NAME} dashboard_sqlserver_bridge)
