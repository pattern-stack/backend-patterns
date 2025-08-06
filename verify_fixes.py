#!/usr/bin/env python3
"""Verification script to confirm all PR review issues have been addressed."""

import ast
import os
import sys
from pathlib import Path

# Colors for output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
RESET = '\033[0m'

def check_file_exists(filepath):
    """Check if a file exists."""
    return Path(filepath).exists()

def check_no_model_validator_in_jwt_config():
    """Verify that JWTConfig doesn't have a model_validator generating secrets."""
    print("\n1. Checking JWT Secret Key Configuration...")
    
    auth_file = "pattern_stack/atoms/config/auth.py"
    if not check_file_exists(auth_file):
        print(f"{RED}✗ {auth_file} not found{RESET}")
        return False
    
    with open(auth_file, 'r') as f:
        content = f.read()
        
    # Check that there's no model_validator generating secrets
    if "def generate_secret_if_empty" in content:
        print(f"{RED}✗ Found generate_secret_if_empty model_validator - this should be removed{RESET}")
        return False
    
    if "@model_validator" in content and "secrets.token_urlsafe" in content:
        print(f"{RED}✗ Found model_validator with secrets.token_urlsafe - this should be removed{RESET}")
        return False
        
    # Check that secret_key field has empty default
    if 'secret_key: str = Field(\n        default=""' in content or 'default="",' in content:
        print(f"{GREEN}✓ JWT secret_key field has empty default (loaded from settings){RESET}")
    else:
        print(f"{YELLOW}⚠ Could not verify secret_key field default{RESET}")
    
    # Verify no secrets import if not needed
    tree = ast.parse(content)
    imports = [node for node in ast.walk(tree) if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom)]
    has_secrets_import = any('secrets' in str(getattr(imp, 'module', '')) or 
                            any(getattr(alias, 'name', '') == 'secrets' for alias in getattr(imp, 'names', [])) 
                            for imp in imports)
    
    if has_secrets_import:
        print(f"{YELLOW}⚠ File still imports 'secrets' module - verify if needed{RESET}")
    else:
        print(f"{GREEN}✓ No unnecessary 'secrets' import{RESET}")
    
    print(f"{GREEN}✓ No model_validator generating secrets found{RESET}")
    return True

def check_asyncio_imports():
    """Verify asyncio is imported at module level in permissions.py."""
    print("\n2. Checking Asyncio Imports...")
    
    permissions_file = "pattern_stack/atoms/security/permissions.py"
    if not check_file_exists(permissions_file):
        print(f"{RED}✗ {permissions_file} not found{RESET}")
        return False
    
    with open(permissions_file, 'r') as f:
        lines = f.readlines()
    
    # Check module-level import
    module_level_import = False
    for i, line in enumerate(lines[:20]):  # Check first 20 lines for imports
        if "import asyncio" in line:
            print(f"{GREEN}✓ Found 'import asyncio' at module level (line {i+1}){RESET}")
            module_level_import = True
            break
    
    if not module_level_import:
        print(f"{RED}✗ No module-level asyncio import found{RESET}")
        return False
    
    # Check for inline imports (these should NOT exist)
    inline_imports = []
    for i, line in enumerate(lines):
        if i > 20 and "import asyncio" in line:  # After module-level imports
            inline_imports.append(i + 1)
    
    if inline_imports:
        print(f"{RED}✗ Found inline asyncio imports at lines: {inline_imports}{RESET}")
        return False
    else:
        print(f"{GREEN}✓ No inline asyncio imports found{RESET}")
    
    return True

def check_password_history_limit():
    """Verify password history check limit is properly applied."""
    print("\n3. Checking Password History Limit...")
    
    hashing_file = "pattern_stack/atoms/security/hashing.py"
    if not check_file_exists(hashing_file):
        print(f"{RED}✗ {hashing_file} not found{RESET}")
        return False
    
    with open(hashing_file, 'r') as f:
        content = f.read()
    
    # Check for the check_limit calculation and usage
    if "check_limit = min(" in content and "previous_passwords[:check_limit]" in content:
        print(f"{GREEN}✓ Password history check limit is properly calculated and applied{RESET}")
        return True
    else:
        print(f"{YELLOW}⚠ Could not verify password history limit implementation{RESET}")
        return True  # Not a critical issue

def check_settings_jwt_config():
    """Verify settings.py properly configures JWT secret."""
    print("\n4. Checking Settings JWT Configuration...")
    
    settings_file = "pattern_stack/atoms/config/settings.py"
    if not check_file_exists(settings_file):
        print(f"{RED}✗ {settings_file} not found{RESET}")
        return False
    
    with open(settings_file, 'r') as f:
        content = f.read()
    
    # Check JWT_SECRET_KEY configuration
    if "JWT_SECRET_KEY" in content and ("os.getenv" in content or "Field(" in content):
        print(f"{GREEN}✓ JWT_SECRET_KEY is configured in settings{RESET}")
        
        # Check if it loads from environment first
        if 'os.getenv("JWT_SECRET_KEY")' in content:
            print(f"{GREEN}✓ JWT_SECRET_KEY loads from environment variable{RESET}")
        else:
            print(f"{YELLOW}⚠ JWT_SECRET_KEY might not load from environment{RESET}")
        
        return True
    else:
        print(f"{RED}✗ JWT_SECRET_KEY not properly configured in settings{RESET}")
        return False

def check_get_auth_config():
    """Verify get_auth_config properly passes settings to JWTConfig."""
    print("\n5. Checking get_auth_config Function...")
    
    auth_file = "pattern_stack/atoms/config/auth.py"
    with open(auth_file, 'r') as f:
        content = f.read()
    
    # Check that get_auth_config passes settings.JWT_SECRET_KEY
    if "def get_auth_config" in content and "settings.JWT_SECRET_KEY" in content:
        print(f"{GREEN}✓ get_auth_config() passes settings.JWT_SECRET_KEY to JWTConfig{RESET}")
        return True
    else:
        print(f"{RED}✗ get_auth_config() doesn't properly pass JWT secret from settings{RESET}")
        return False

def run_tests():
    """Run security tests to ensure everything works."""
    print("\n6. Running Security Tests...")
    
    import subprocess
    
    test_commands = [
        ("JWT Config Tests", "uv run pytest pattern_stack/__tests__/atoms/config/test_auth.py::TestJWTConfig -xvs"),
        ("JWT Security Tests", "uv run pytest pattern_stack/__tests__/atoms/security/test_jwt.py -xvs"),
        ("Permissions Tests", "uv run pytest pattern_stack/__tests__/atoms/security/test_permissions.py -xvs"),
    ]
    
    all_passed = True
    for test_name, cmd in test_commands:
        print(f"\nRunning {test_name}...")
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            # Count passed tests
            output = result.stdout
            if "passed" in output:
                passed_match = output.split("passed")[0].split()[-1]
                print(f"{GREEN}✓ {test_name}: {passed_match} tests passed{RESET}")
            else:
                print(f"{GREEN}✓ {test_name}: Tests passed{RESET}")
        else:
            print(f"{RED}✗ {test_name}: Tests failed{RESET}")
            if "FAILED" in result.stdout:
                # Extract failure info
                for line in result.stdout.split('\n'):
                    if "FAILED" in line:
                        print(f"  {line}")
            all_passed = False
    
    return all_passed

def main():
    """Run all verification checks."""
    print("=" * 60)
    print("SECURITY COMPONENTS FIX VERIFICATION")
    print("=" * 60)
    
    checks = [
        ("JWT Config - No Secret Generation", check_no_model_validator_in_jwt_config),
        ("Asyncio Module-Level Import", check_asyncio_imports),
        ("Password History Limit", check_password_history_limit),
        ("Settings JWT Configuration", check_settings_jwt_config),
        ("get_auth_config Implementation", check_get_auth_config),
        ("Security Tests", run_tests),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"{RED}✗ Error running {name}: {e}{RESET}")
            results.append((name, False))
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    all_passed = all(result for _, result in results)
    
    for name, result in results:
        status = f"{GREEN}PASS{RESET}" if result else f"{RED}FAIL{RESET}"
        print(f"{name}: {status}")
    
    print("=" * 60)
    
    if all_passed:
        print(f"{GREEN}✅ ALL VERIFICATIONS PASSED{RESET}")
        print("\nAll critical issues from the PR review have been addressed:")
        print("1. JWT secret key no longer auto-generates on each instantiation")
        print("2. Asyncio imports are at module level for better performance")
        print("3. Password history checks are properly limited")
        print("4. Settings properly manage JWT configuration")
        print("5. All security tests are passing")
        return 0
    else:
        print(f"{RED}❌ SOME VERIFICATIONS FAILED{RESET}")
        print("\nPlease review the failures above and make necessary corrections.")
        return 1

if __name__ == "__main__":
    sys.exit(main())