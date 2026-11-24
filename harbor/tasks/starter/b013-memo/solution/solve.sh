#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B013",
  "sector": "manufacturing",
  "fiscal_year": 2025,
  "dscr": 1.14,
  "leverage": 2.8,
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
