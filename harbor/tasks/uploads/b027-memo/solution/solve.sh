#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B027",
  "sector": "wholesale",
  "fiscal_year": 2025,
  "dscr": 0.94,
  "leverage": 3.4,
  "current_ratio": 1.1,
  "recommendation": "decline",
  "policy_exceptions": [
    {
      "rule": "dscr"
    }
  ]
}
JSON
