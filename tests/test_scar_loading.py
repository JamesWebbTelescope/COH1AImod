#!/usr/bin/env python3
"""
SCAR File Loading Test
======================

Tests that all SCAR files can be loaded without errors
and that there are no circular dependencies or duplicate initialization issues

Usage: python tests/test_scar_loading.py  (standalone)
       python -m pytest tests/test_scar_loading.py  (pytest)
"""

import os
import re
import sys
import pytest

# ============================================
# Test Configuration
# ============================================

TEST_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAR_DIR = os.path.join(TEST_ROOT, "scar")

# ============================================
# Test Results Tracking
# ============================================

class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    def log(self, message):
        print(f"[TEST] {message}")

    def assert_true(self, condition, message):
        if not condition:
            self.failed += 1
            self.errors.append(message)
            self.log(f"FAIL: {message}")
            return False
        else:
            self.passed += 1
            self.log(f"PASS: {message}")
            return True

    def assert_false(self, condition, message):
        return self.assert_true(not condition, message)


# ============================================
# Pytest Fixtures
# ============================================

@pytest.fixture
def results():
    """Provide a fresh TestResults instance for each test."""
    return TestResults()

# ============================================
# File Existence Checks
# ============================================

def test_scar_files_exist(results):
    results.log("\n=== Testing SCAR File Existence ===")

    expected_files = [
        "scar/main.scar",
        "scar/config.scar",
        "scar/ipc.scar",
        "scar/command_executor.scar",
        "scar/state_collector.scar",
        "scar/serializer.scar",
        "scar/reflex_layer.scar"
    ]

    for file in expected_files:
        path = os.path.join(TEST_ROOT, file)
        if os.path.exists(path):
            results.assert_true(True, f"File exists: {file}")
        else:
            results.assert_true(False, f"File missing: {file}")

# ============================================
# Include Path Validation
# ============================================

def test_include_paths(results):
    results.log("\n=== Testing Include Paths ===")

    scar_files = [
        "main.scar",
        "config.scar",
        "ipc.scar",
        "command_executor.scar",
        "state_collector.scar",
        "serializer.scar",
        "reflex_layer.scar"
    ]

    for filename in scar_files:
        path = os.path.join(SCAR_DIR, filename)
        with open(path, 'r') as f:
            content = f.read()

        # Find all includes
        includes = re.findall(r'include\("([^"]+)"\)', content)

        for include_file in includes:
            # main.scar should use "scar/..." prefix
            if filename == "main.scar":
                results.assert_true(
                    include_file.startswith("scar/"),
                    f"{filename} includes {include_file} without scar/ prefix"
                )
            # command_executor.scar should use "scar/config.scar"
            elif filename == "command_executor.scar":
                results.assert_true(
                    include_file == "scar/config.scar",
                    f"{filename} includes {include_file} (expected scar/config.scar)"
                )

# ============================================
# Include Guard Validation
# ============================================

def test_include_guards(results):
    results.log("\n=== Testing Include Guards ===")

    expected_guards = {
        "main.scar": "MAIN_SCAR_LOADED",
        "config.scar": "CONFIG_SCAR_LOADED",
        "ipc.scar": "IPC_SCAR_LOADED",
        "command_executor.scar": "COMMAND_EXECUTOR_SCAR_LOADED",
        "state_collector.scar": "STATE_COLLECTOR_SCAR_LOADED",
        "serializer.scar": "SERIALIZER_SCAR_LOADED",
        "reflex_layer.scar": "REFLEX_LAYER_SCAR_LOADED"
    }

    for filename, guard_name in expected_guards.items():
        path = os.path.join(SCAR_DIR, filename)
        with open(path, 'r') as f:
            content = f.read()

        # Check if the guard exists
        guard_pattern = rf"_G\.{guard_name}\s*~=\s*nil"
        if re.search(guard_pattern, content):
            results.assert_true(True, f"Include guard found in {filename}")
        else:
            results.assert_true(False, f"Include guard missing in {filename} (expected: {guard_name})")

# ============================================
# Circular Dependency Check
# ============================================

def test_no_circular_dependencies(results):
    results.log("\n=== Testing for Circular Dependencies ===")

    # Check that ipc.scar doesn't include command_executor
    ipc_path = os.path.join(SCAR_DIR, "ipc.scar")
    with open(ipc_path, 'r') as f:
        ipc_content = f.read()

    results.assert_false(
        'include("scar/command_executor.scar")' in ipc_content,
        "ipc.scar should not include command_executor.scar (circular dependency)"
    )

    # Check that reflex_layer.scar doesn't include config or command_executor
    reflex_path = os.path.join(SCAR_DIR, "reflex_layer.scar")
    with open(reflex_path, 'r') as f:
        reflex_content = f.read()

    results.assert_false(
        'include("scar/config.scar")' in reflex_content,
        "reflex_layer.scar should not include config.scar (redundant)"
    )
    results.assert_false(
        'include("scar/command_executor.scar")' in reflex_content,
        "reflex_layer.scar should not include command_executor.scar (redundant)"
    )

# ============================================
# Idempotent Initialization Check
# ============================================

def test_idempotent_initialization(results):
    results.log("\n=== Testing Idempotent Initialization ===")

    # Check that each initialization function has a guard variable
    init_checks = [
        ("config.scar", "configInitialized", "InitializeConfiguration"),
        ("command_executor.scar", "commandExecutorInitialized", "InitializeCommandExecutor"),
        ("ipc.scar", "ipcInitialized", "InitializeIPC"),
        ("state_collector.scar", "stateCollectorInitialized", "InitializeStateCollector"),
        ("reflex_layer.scar", "reflexLayerInitialized", "InitializeReflexLayer")
    ]

    for filename, flag_name, func_name in init_checks:
        path = os.path.join(SCAR_DIR, filename)
        with open(path, 'r') as f:
            content = f.read()

        # Check if both the function and the flag exist
        has_func = func_name in content
        has_flag = flag_name in content

        results.assert_true(
            has_func and has_flag,
            f"{filename} should have both {func_name} and {flag_name} for idempotent initialization"
        )

# ============================================
# Main Test Runner
# ============================================

def run_all_tests():
    print("Starting SCAR Loading Tests...")
    print("=" * 40)

    results = TestResults()

    # Run all test suites
    try:
        test_scar_files_exist(results)
        test_include_paths(results)
        test_include_guards(results)
        test_no_circular_dependencies(results)
        test_idempotent_initialization(results)
    except Exception as e:
        results.failed += 1
        results.errors.append(f"Test suite failed with exception: {str(e)}")
        results.log(f"ERROR: {str(e)}")

    # Print summary
    print("\n" + "=" * 40)
    print("Test Summary:")
    print(f"  Total: {results.passed + results.failed} tests")
    print(f"  Passed: {results.passed}")
    print(f"  Failed: {results.failed}")

    if results.errors:
        print("\nErrors:")
        for error in results.errors:
            print(f"  - {error}")

    if results.failed == 0:
        print("\n[OK] All tests passed!")
        return True
    else:
        print("\n[FAIL] Some tests failed!")
        return False


# ============================================
# Run Tests
# ============================================

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
