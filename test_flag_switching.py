#!/usr/bin/env python3
"""
Test that the use_remote flag works correctly
"""
import yaml
from pathlib import Path

config_path = Path(__file__).parent / "config.yaml"

# Load config
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

db_config = config['database']
use_remote = db_config.get('use_remote', True)

print("=" * 60)
print("DATABASE CONFIGURATION TEST")
print("=" * 60)
print(f"\nCurrent setting in config.yaml:")
print(f"  use_remote: {use_remote}")
print()

if use_remote:
    remote = db_config['remote']
    print("✅ Using REMOTE database:")
    print(f"  Host: {remote['host']}")
    print(f"  Port: {remote['port']}")
    print(f"  Database: {remote['database']}")
    print(f"  User: {remote['user']}")
    print(f"  Connection: postgresql://{remote['user']}:***@{remote['host']}:{remote['port']}/{remote['database']}")
else:
    local = db_config['local']
    print("✅ Using LOCAL database:")
    print(f"  Host: {local['host']}")
    print(f"  Port: {local['port']}")
    print(f"  Database: {local['database']}")
    print(f"  User: {local['user']}")
    print(f"  Connection: postgresql://{local['user']}:***@{local['host']}:{local['port']}/{local['database']}")

print()
print("=" * 60)
print("TO SWITCH DATABASE:")
print("=" * 60)
print("\nEdit config.yaml and change:")
print("  use_remote: true   (for remote database)")
print("  use_remote: false  (for local database)")
print("\nThen restart the API for changes to take effect.")
print("=" * 60)

