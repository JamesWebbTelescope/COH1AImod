#!/usr/bin/env python3
"""
Test script to verify SCAR file loading issues are fixed.

This script checks:
1. mod.ini exists in scar directory
2. Version consistency across all SCAR files
3. Include paths are correct
4. File paths are configured correctly
"""

import os
import re
from pathlib import Path

# Use ASCII-compatible checkmarks
CHECK = "[OK] "
CROSS = "[FAIL] "


def test_mod_ini_exists():
    """Test that mod.ini exists in scar directory."""
    scar_dir = Path("scar")
    mod_ini = scar_dir / "mod.ini"
    
    assert mod_ini.exists(), f"mod.ini not found in {scar_dir}"
    
    # Check mod.ini content
    with open(mod_ini, 'r') as f:
        content = f.read()
    
    assert "ModName=" in content, "ModName not found in mod.ini"
    assert "ModVersion=" in content, "ModVersion not found in mod.ini"
    assert "0.2.0" in content, "Version 0.2.0 not found in mod.ini"
    
    print(CHECK + "mod.ini exists and has correct content")


def test_version_consistency():
    """Test that all SCAR files have consistent version numbers."""
    scar_dir = Path("scar")
    version_pattern = re.compile(r'Version:\s*([0-9.]+)', re.IGNORECASE)
    
    versions = {}
    for scar_file in scar_dir.glob("*.scar"):
        with open(scar_file, 'r') as f:
            content = f.read()
        
        match = version_pattern.search(content)
        if match:
            version = match.group(1)
            versions[scar_file.name] = version
    
    # All files should have version 0.2.0
    for filename, version in versions.items():
        assert version == "0.2.0", f"{filename} has version {version}, expected 0.2.0"
    
    print(CHECK + f"All {len(versions)} SCAR files have consistent version 0.2.0")


def test_include_paths():
    """Test that include paths don't use scar/ prefix."""
    scar_dir = Path("scar")
    include_pattern = re.compile(r'include\("([^"]+)"\)')
    
    issues = []
    for scar_file in scar_dir.glob("*.scar"):
        with open(scar_file, 'r') as f:
            content = f.read()
        
        for match in include_pattern.finditer(content):
            include_path = match.group(1)
            if include_path.startswith("scar/"):
                issues.append(f"{scar_file.name}: include('{include_path}') should not use scar/ prefix")
    
    assert len(issues) == 0, f"Include path issues:\n" + "\n".join(issues)
    
    print(CHECK + "All include paths use relative paths without scar/ prefix")


def test_config_path_resolution():
    """Test that Python config can resolve data directory paths."""
    from config import resolve_data_dir, COH1AI_DATA_DIR, MOD_INSTALL_DIR
    
    # Test resolving coh1ai_data
    resolved = resolve_data_dir("coh1ai_data")
    
    # After the fix, it should ALWAYS resolve to COH1 base directory
    # (not mod directory) to match where SCAR writes from .sga files
    expected_coh1_dir = COH1AI_DATA_DIR
    
    # The resolution must be the COH1 base directory
    assert resolved == expected_coh1_dir, \
        f"Expected {expected_coh1_dir}, got {resolved}. " \
        f"Data directory must resolve to COH1 base, not mod directory."
    
    # Verify it's NOT the mod directory
    expected_mod_dir = MOD_INSTALL_DIR / "coh1ai_data"
    assert resolved != expected_mod_dir, \
        f"Data directory should not resolve to mod directory: {expected_mod_dir}"
    
    # Verify it's NOT the current working directory's coh1ai_data
    cwd = Path.cwd()
    expected_cwd_dir = cwd / "coh1ai_data"
    assert resolved != expected_cwd_dir, \
        f"Data directory should not resolve to cwd/coh1ai_data: {expected_cwd_dir}"
    
    print(CHECK + f"Data directory correctly resolves to COH1 base: {resolved}")
    
    # Additional check: verify the resolved path contains "Company of Heroes Relaunch"
    assert "Company of Heroes Relaunch" in str(resolved), \
        f"Resolved path should be in COH1 base directory: {resolved}"


def test_ipc_file_structure():
    """Test that IPC files have proper structure."""
    ipc_file = Path("scar/ipc.scar")
    
    assert ipc_file.exists(), "ipc.scar not found"
    
    with open(ipc_file, 'r') as f:
        content = f.read()
    
    # Check for key IPC constants
    assert "IPC_STATE_FILE" in content, "IPC_STATE_FILE constant not found"
    assert "IPC_COMMAND_FILE" in content, "IPC_COMMAND_FILE constant not found"
    assert "IPC_LOCK_FILE" in content, "IPC_LOCK_FILE constant not found"
    
    # Check for key functions
    assert "WriteGameState" in content, "WriteGameState function not found"
    assert "ReadCommands" in content, "ReadCommands function not found"
    assert "UpdateIPC" in content, "UpdateIPC function not found"
    
    print(CHECK + "IPC file has correct structure")


def test_file_locking_compatibility():
    """Test that file locking is implemented in both SCAR and Python."""
    # Check SCAR locking
    ipc_file = Path("scar/ipc.scar")
    with open(ipc_file, 'r') as f:
        scar_content = f.read()
    
    assert "AcquireLock" in scar_content, "AcquireLock function not found in SCAR"
    assert "ReleaseLock" in scar_content, "ReleaseLock function not found in SCAR"
    
    # Check Python locking
    ipc_reader = Path("python/ipc_reader.py")
    with open(ipc_reader, 'r') as f:
        python_content = f.read()
    
    assert "FileLock" in python_content, "FileLock class not found in Python"
    
    print(CHECK + "File locking implemented in both SCAR and Python")


def main():
    """Run all tests."""
    print("Testing SCAR file loading fixes...")
    print("=" * 60)
    
    tests = [
        ("mod.ini existence", test_mod_ini_exists),
        ("Version consistency", test_version_consistency),
        ("Include paths", test_include_paths),
        ("Config path resolution", test_config_path_resolution),
        ("IPC file structure", test_ipc_file_structure),
        ("File locking compatibility", test_file_locking_compatibility),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            test_func()
            passed += 1
        except AssertionError as e:
            print(CROSS + f"{name}: FAILED")
            print(f"  {e}")
            failed += 1
        except Exception as e:
            print(CROSS + f"{name}: ERROR")
            print(f"  {e}")
            failed += 1
    
    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    
    return failed == 0


if __name__ == "__main__":
    import sys
    
    # Add python directory to path
    sys.path.insert(0, str(Path("python")))
    
    success = main()
    sys.exit(0 if success else 1)
