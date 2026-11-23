#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B004",
  "sector": "professional_services",
  "fiscal_year": 2025,
  "dscr": 1.31,
  "leverage": 1.6,
  "current_ratio": 1.05,
  "exceptions": [],
  "recommendation": "approve",
  "policy_exceptions": []
}
JSON
