#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B022",
  "sector": "retail",
  "fiscal_year": 2025,
  "dscr": 0.92,
  "leverage": 3.1,
  "current_ratio": 1.2,
  "exceptions": [
    "dscr"
  ],
  "recommendation": "decline",
  "policy_exceptions": [
    {
      "rule": "dscr"
    }
  ]
}
JSON
