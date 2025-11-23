#!/bin/bash
# Start Pixtral Surveillance Polling Service
cd "$(dirname "$0")"
source ../../../env/bin/activate
python3 main.py
