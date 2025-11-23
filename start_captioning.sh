#!/bin/bash
# Start Pixtral Captioning Worker
cd "$(dirname "$0")"
source ../../../env/bin/activate
python3 pixtral_worker.py --continuous
