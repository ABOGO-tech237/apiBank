#!/usr/bin/env python3
"""Test script to verify Python 3.8+ compatibility with Annotated from typing_extensions."""

import sys

print(f"Testing Python {sys.version}")
print("=" * 60)

# Test 1: Verify typing_extensions can be imported
print("\n[1/4] Testing typing_extensions import...")
try:
    from typing_extensions import Annotated
    print("✅ typing_extensions.Annotated imported successfully")
except ImportError as e:
    print(f"❌ Failed to import typing_extensions.Annotated: {e}")
    sys.exit(1)

# Test 2: Verify standard typing imports work
print("\n[2/4] Testing standard typing imports...")
try:
    from typing import List, Optional, Dict
    print("✅ Standard typing imports work")
except ImportError as e:
    print(f"❌ Failed to import from typing: {e}")
    sys.exit(1)

# Test 3: Test schema imports
print("\n[3/4] Testing schema imports...")
try:
    from app.schemas.user import UserCreate, UserRead
    from app.schemas.account import AccountRead
    from app.schemas.transaction import TransactionRead
    print("✅ Schema imports successful")
except Exception as e:
    print(f"❌ Failed to import schemas: {e}")
    sys.exit(1)

# Test 4: Test AsyncGenerator from typing (not collections.abc)
print("\n[4/4] Testing AsyncGenerator availability...")
try:
    from typing import AsyncGenerator
    print("✅ AsyncGenerator available from typing module")
except ImportError:
    print("⚠️  AsyncGenerator not in typing, checking collections.abc...")
    try:
        from collections.abc import AsyncGenerator
        print("⚠️  AsyncGenerator available from collections.abc (OK for Python 3.9+)")
    except ImportError:
        print("❌ AsyncGenerator not available")
        sys.exit(1)

print("\n" + "=" * 60)
print("✅ All compatibility tests passed!")
print("=" * 60)
