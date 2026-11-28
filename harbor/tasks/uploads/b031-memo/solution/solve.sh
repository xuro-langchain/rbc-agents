#!/bin/bash
mkdir -p /work/output
cat > /work/output/memo.json <<'JSON'
{
  "borrower_id": "B031",
  "sector": "agriculture",
  "fiscal_year": 2025,
  "dscr": 1.24,
  "leverage": 3.0,
  "current_ratio": 1.2,
  "recommendation": "approve_with_exceptions",
  "policy_exceptions": [
    {
      "rule": "dscr"
    }
  ]
}
JSON
