#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B033",
  "sector": "retail",
  "fiscal_year": 2025,
  "dscr": 1.51,
  "leverage": 2.3,
  "current_ratio": 1.4,
  "recommendation": "approve",
  "policy_exceptions": []
}
JSON
