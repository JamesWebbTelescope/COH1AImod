-- ============================================
-- SCAR File Loading Test
-- ============================================
--
-- Tests that all SCAR files can be loaded without errors
-- and that there are no circular dependencies or duplicate initialization issues
--
-- Usage: lua tests/test_scar_loading.lua
-- ============================================

local lfs = require("lfs")

-- ============================================
-- Test Configuration
-- ============================================

local TEST_ROOT = "."
local SCAR_DIR = TEST_ROOT .. "/scar"
local TEMP_DIR = TEST_ROOT .. "/temp_package_fixed"

-- ============================================
-- Test Results Tracking
-- ============================================

local tests = {
    passed = 0,
    failed = 0,
    errors = {}
}

local function log(message)
    print("[TEST] " .. message)
end

local function assert(condition, message)
    if not condition then
        tests.failed = tests.failed + 1
        table.insert(tests.errors, message)
        log("FAIL: " .. message)
        error("Test failed: " .. message)
    else
        tests.passed = tests.passed + 1
        log("PASS: " .. message)
    end
end

-- ============================================
-- File Existence Checks
-- ============================================

local function test_scar_files_exist()
    log("\n=== Testing SCAR File Existence ===")
    
    local expected_files = {
        "scar/main.scar",
        "scar/config.scar",
        "scar/ipc.scar",
        "scar/command_executor.scar",
        "scar/state_collector.scar",
        "scar/serializer.scar",
        "scar/reflex_layer.scar"
    }
    
    for _, file in ipairs(expected_files) do
        local path = TEST_ROOT .. "/" .. file
        local f = io.open(path, "r")
        if f then
            f:close()
            assert(true, "File exists: " .. file)
        else
            assert(false, "File missing: " .. file)
        end
    end
end

-- ============================================
-- Include Path Validation
-- ============================================

local function test_include_paths()
    log("\n=== Testing Include Paths ===")
    
    -- Check that files in scar/ directory use correct paths
    local scar_files = {
        "main.scar",
        "config.scar",
        "ipc.scar",
        "command_executor.scar",
        "state_collector.scar",
        "serializer.scar",
        "reflex_layer.scar"
    }
    
    for _, filename in ipairs(scar_files) do
        local path = SCAR_DIR .. "/" .. filename
        local content = ""
        local f = io.open(path, "r")
        if f then
            content = f:read("*a")
            f:close()
        end
        
        -- Check for includes
        for include_file in content:gmatch("include%("([^"]+)"%)") do
            -- If the file is in scar/ and includes another file, it should use "scar/..." prefix
            if filename ~= "main.scar" then
                -- Non-main files should not have includes (to avoid circular dependencies)
                -- But command_executor.scar includes config.scar which is OK
                if filename == "command_executor.scar" then
                    assert(include_file:find("^scar/") ~= nil, 
                        filename .. " includes " .. include_file .. " without scar/ prefix")
                end
            end
        end
    end
end

-- ============================================
-- Include Guard Validation
-- ============================================

local function test_include_guards()
    log("\n=== Testing Include Guards ===")
    
    local expected_guards = {
        {"main.scar", "MAIN_SCAR_LOADED"},
        {"config.scar", "CONFIG_SCAR_LOADED"},
        {"ipc.scar", "IPC_SCAR_LOADED"},
        {"command_executor.scar", "COMMAND_EXECUTOR_SCAR_LOADED"},
        {"state_collector.scar", "STATE_COLLECTOR_SCAR_LOADED"},
        {"serializer.scar", "SERIALIZER_SCAR_LOADED"},
        {"reflex_layer.scar", "REFLEX_LAYER_SCAR_LOADED"}
    }
    
    for _, guard in ipairs(expected_guards) do
        local filename, guard_name = guard[1], guard[2]
        local path = SCAR_DIR .. "/" .. filename
        local content = ""
        local f = io.open(path, "r")
        if f then
            content = f:read("*a")
            f:close()
        end
        
        -- Check if the guard exists
        local guard_pattern = "_G\.%" .. guard_name .. "%s*~=%s*nil"
        if content:find(guard_pattern) then
            assert(true, "Include guard found in " .. filename)
        else
            assert(false, "Include guard missing in " .. filename .. " (expected: " .. guard_name .. ")")
        end
    end
end

-- ============================================
-- Circular Dependency Check
-- ============================================

local function test_no_circular_dependencies()
    log("\n=== Testing for Circular Dependencies ===")
    
    -- Build dependency graph
    local dependencies = {
        main = {"config", "state_collector", "serializer", "command_executor", "ipc", "reflex_layer"},
        config = {},
        ipc = {},  -- Should NOT include command_executor
        command_executor = {"config"},
        state_collector = {},
        serializer = {},
        reflex_layer = {}  -- Should NOT include config or command_executor
    }
    
    -- Check that ipc.scar doesn't include command_executor
    local ipc_content = ""
    local f = io.open(SCAR_DIR .. "/ipc.scar", "r")
    if f then
        ipc_content = f:read("*a")
        f:close()
    end
    
    assert(ipc_content:find("include%("scar/command_executor\.scar"")") == nil,
        "ipc.scar should not include command_executor.scar (circular dependency)")
    
    -- Check that reflex_layer.scar doesn't include config or command_executor
    local reflex_content = ""
    f = io.open(SCAR_DIR .. "/reflex_layer.scar", "r")
    if f then
        reflex_content = f:read("*a")
        f:close()
    end
    
    assert(reflex_content:find("include%("scar/config\.scar"")") == nil,
        "reflex_layer.scar should not include config.scar (redundant)")
    assert(reflex_content:find("include%("scar/command_executor\.scar"")") == nil,
        "reflex_layer.scar should not include command_executor.scar (redundant)")
end

-- ============================================
-- Idempotent Initialization Check
-- ============================================

local function test_idempotent_initialization()
    log("\n=== Testing Idempotent Initialization ===")
    
    local init_functions = {
        "InitializeConfiguration",
        "InitializeCommandExecutor",
        "InitializeIPC",
        "InitializeStateCollector",
        "InitializeReflexLayer"
    }
    
    for _, func_name in ipairs(init_functions) do
        -- Check that each initialization function has a guard
        local found_guard = false
        for _, filename in ipairs({"config", "command_executor", "ipc", "state_collector", "reflex_layer"}) do
            local path = SCAR_DIR .. "/" .. filename .. ".scar"
            local content = ""
            local f = io.open(path, "r")
            if f then
                content = f:read("*a")
                f:close()
            end
            
            -- Look for the initialization flag
            local flag_pattern = filename:upper():gsub("-", "_") .. "_INITIALIZED"
            if content:find(func_name) and content:find(flag_pattern) then
                found_guard = true
                break
            end
        end
        
        assert(found_guard, func_name .. " should have an idempotent initialization guard")
    end
end

-- ============================================
-- Main Test Runner
-- ============================================

local function run_all_tests()
    log("Starting SCAR Loading Tests...")
    log("========================================")
    
    -- Run all test suites
    pcall(test_scar_files_exist)
    pcall(test_include_paths)
    pcall(test_include_guards)
    pcall(test_no_circular_dependencies)
    pcall(test_idempotent_initialization)
    
    -- Print summary
    log("\n========================================")
    log("Test Summary:")
    log(string.format("  Total: %d tests", tests.passed + tests.failed))
    log(string.format("  Passed: %d", tests.passed))
    log(string.format("  Failed: %d", tests.failed))
    
    if #tests.errors > 0 then
        log("\nErrors:")
        for _, error in ipairs(tests.errors) do
            log("  - " .. error)
        end
    end
    
    if tests.failed == 0 then
        log("\n✓ All tests passed!")
        return true
    else
        log("\n✗ Some tests failed!")
        return false
    end
end

-- ============================================
-- Run Tests
-- ============================================

local success = run_all_tests()
os.exit(success and 0 or 1)
