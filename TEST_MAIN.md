# Testing main.py - Quick Guide

## Step 1: Activate Environment

```bash
cd /home/tj-admin/ai-box-prod-snl/services/pixtral_surveillance
source /home/tj-admin/pixtral-env/bin/activate
```

## Step 2: Check Alert Folders Exist

Your config.yaml has these paths:
- FR: `/home/tj-admin/ai-box-prod/data/alerts/fr`
- LPR: `/home/tj-admin/prod_code/LPR-CTO/alerts`
- Weapon: `/home/tj-admin/prod_code/prison-ai_prev/surveillance_output/alerts_json`

## Step 3: Run main.py

```bash
# Test single cycle
python main.py --once

# Or run continuous mode
python main.py
```

## Expected Output

```
INFO - Surveillance Poller initialized successfully
INFO - [FR] Found X new files to process
INFO - [LPR] Found Y new files to process
INFO - [WEAPON] Found Z new files to process
```

## Troubleshooting

If you see folder errors, check paths exist:
```bash
ls -la /home/tj-admin/ai-box-prod/data/alerts/fr
ls -la /home/tj-admin/prod_code/LPR-CTO/alerts
ls -la /home/tj-admin/prod_code/prison-ai_prev/surveillance_output/alerts_json
```

