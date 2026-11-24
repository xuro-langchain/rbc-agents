#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B026",
  "sector": "retail",
  "fiscal_year": 2025,
  "dscr": 1.16,
  "leverage": 2.9,
  "current_ratio": 1.2,
  "recommendation": "approve_with_exceptions",
  "policy_exceptions": [
    {
      "rule": "dscr"
    }
  ]
}
JSON
