#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B040",
  "sector": "wholesale",
  "fiscal_year": 2025,
  "dscr": 1.57,
  "leverage": 2.4,
  "current_ratio": 1.5,
  "exceptions": [],
  "recommendation": "approve",
  "policy_exceptions": []
}
JSON
