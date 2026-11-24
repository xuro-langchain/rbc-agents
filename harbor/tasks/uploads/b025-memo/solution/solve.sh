#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B025",
  "sector": "manufacturing",
  "fiscal_year": 2025,
  "dscr": 1.09,
  "leverage": 3.2,
  "current_ratio": 1.3,
  "recommendation": "approve_with_exceptions",
  "policy_exceptions": [
    {
      "rule": "dscr"
    }
  ]
}
JSON
