#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B029",
  "sector": "construction",
  "fiscal_year": 2025,
  "dscr": 1.3,
  "leverage": 2.8,
  "current_ratio": 1.3,
  "recommendation": "approve_with_exceptions",
  "policy_exceptions": [
    {
      "rule": "dscr"
    }
  ]
}
JSON
