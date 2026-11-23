#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B017",
  "sector": "construction",
  "fiscal_year": 2025,
  "dscr": 1.29,
  "leverage": 2.4,
  "current_ratio": 1.3,
  "exceptions": [
    "dscr"
  ],
  "recommendation": "approve_with_exceptions",
  "policy_exceptions": [
    {
      "rule": "dscr"
    }
  ]
}
JSON
