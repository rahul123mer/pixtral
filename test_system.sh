#!/bin/bash
# Test Pixtral Surveillance System
cd "$(dirname "$0")"
source ../../../env/bin/activate
python3 test_end_to_end.py --cleanup --verbose
