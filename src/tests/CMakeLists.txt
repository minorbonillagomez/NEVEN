add_executable(rj2xcl_tests 
    common_tests.cc
    raii_xloper_tests.cc
    callback_dispatcher_tests.cc
    discovery_tests.cc
    engine_matrix_tests.cc
    security_tests.cc
    sandbox_tests.cc
    python_sandbox_pbt.cc
    config_service_tests.cc
    type_conversion_tests.cc
    callback_behavior_tests.cc
    basic_functions_tests.cc
    com_object_map_tests.cc
    language_service_tests.cc
    respawn_loop_tests.cc
    log_rotation_tests.cc
    integration_tests.cc
    reliability_tests.cc
    reliability_pbt.cc
    webview2_pbt.cc
    e2e_tests.cc
    new_functions_tests.cc
    viewer_professional_tests.cc
    build_verification_tests.cc
    repo_hygiene_tests.cc
    input_sanitizer_pbt.cc
    input_sanitizer_tests.cc
    sandbox_path_pbt.cc
    sandbox_blocklist_pbt.cc
    protobuf_ipc_pbt.cc
    pipe_lifecycle_tests.cc
    r_library_tests.cc
    env_lookup_pbt.cc
    python_reactivation_exploration_pbt.cc
    python_reactivation_preservation_pbt.cc
    studio_endpoint_tests.cc
    julia_resolve_tests.cc
    julia_env_tests.cc
    r_named_args_tests.cc
    r_rownames_tests.cc
    excel_visibility_tests.cc
    excel_registration_tests.cc
)

target_link_libraries(rj2xcl_tests 
    PRIVATE 
        GTest::gtest_main 
        $<TARGET_OBJECTS:NEVEN_Core_Objects>
        Common
        PB
        libprotobuf
        gmock
        rapidcheck
        "${WEBVIEW2_LOADER_DIR}/WebView2LoaderStatic.lib"
        winhttp
)

# Compilar Mock Engine Backend
add_executable(mock_engine_backend mock_engine_backend.cc)
target_link_libraries(mock_engine_backend PRIVATE Common PB libprotobuf)

# Asegurar que mock_engine_backend se copia junto a los tests
add_custom_command(TARGET rj2xcl_tests POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy $<TARGET_FILE:mock_engine_backend> $<TARGET_FILE_DIR:rj2xcl_tests>
)

target_include_directories(rj2xcl_tests PRIVATE 
    ${CMAKE_SOURCE_DIR}/Common
    ${CMAKE_SOURCE_DIR}/ControlJulia/include
    ${CMAKE_SOURCE_DIR}/ControlR/include
    ${CMAKE_SOURCE_DIR}/Common/IPC
    ${CMAKE_SOURCE_DIR}/Common/Security
    ${CMAKE_SOURCE_DIR}/PB
    ${CMAKE_SOURCE_DIR}/include
    ${CMAKE_SOURCE_DIR}/Core/include
    ${CMAKE_SOURCE_DIR}/RJ2XCL/ExcelLib
    ${rapidcheck_SOURCE_DIR}/include
    ${rapidcheck_SOURCE_DIR}/extras/gtest/include
)

# Pass CMAKE_SOURCE_DIR as a compile definition for build verification tests
target_compile_definitions(rj2xcl_tests PRIVATE
    CMAKE_SOURCE_DIR="${CMAKE_SOURCE_DIR}"
)
# A-06: path of the built XLL so build_verification_tests can read its PE header
add_dependencies(rj2xcl_tests NEVEN_Core)
target_compile_definitions(rj2xcl_tests PRIVATE NEVEN_XLL_PATH="$<TARGET_FILE:NEVEN_Core>")

include(GoogleTest)
gtest_discover_tests(rj2xcl_tests)

# ControlPython conversion tests: embed CPython and exercise PyObjectToVariable.
if(NEVEN_PYTHON_HOME AND EXISTS "${NEVEN_PYTHON_HOME}/libs/python3.lib")
    add_executable(controlpython_convert_tests
        controlpython_convert_tests.cc
        ${CMAKE_SOURCE_DIR}/ControlPython/src/python_convert.cc
    )
    target_include_directories(controlpython_convert_tests BEFORE PRIVATE "${NEVEN_PYTHON_HOME}/include")
    target_include_directories(controlpython_convert_tests PRIVATE
        ${CMAKE_SOURCE_DIR}/ControlPython/include
        ${CMAKE_SOURCE_DIR}/PB
    )
    target_link_directories(controlpython_convert_tests PRIVATE "${NEVEN_PYTHON_HOME}/libs")
    target_link_libraries(controlpython_convert_tests PRIVATE GTest::gtest_main PB libprotobuf python3)
    file(TO_CMAKE_PATH "${NEVEN_PYTHON_HOME}" _NEVEN_PYHOME_FWD)
    file(GLOB _NEVEN_PYLIBS "${NEVEN_PYTHON_HOME}/libs/python3??.lib")
    foreach(_lib ${_NEVEN_PYLIBS})
        get_filename_component(_libname "${_lib}" NAME_WE)
        target_link_options(controlpython_convert_tests PRIVATE "/NODEFAULTLIB:${_libname}.lib")
        set(_NEVEN_PYDLL "${NEVEN_PYTHON_HOME}/${_libname}.dll")
    endforeach()
    target_compile_definitions(controlpython_convert_tests PRIVATE
        NEVEN_TEST_PYTHON_HOME="${_NEVEN_PYHOME_FWD}"
        _CRT_SECURE_NO_WARNINGS
    )
    add_custom_command(TARGET controlpython_convert_tests POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different "${NEVEN_PYTHON_HOME}/python3.dll" $<TARGET_FILE_DIR:controlpython_convert_tests>
        COMMAND ${CMAKE_COMMAND} -E copy_if_different "${_NEVEN_PYDLL}" $<TARGET_FILE_DIR:controlpython_convert_tests>
    )
    gtest_discover_tests(controlpython_convert_tests DISCOVERY_TIMEOUT 60)
endif()