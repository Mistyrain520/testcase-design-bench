#!/bin/bash

set -uo pipefail
mkdir -p /logs/verifier
rm -f /logs/verifier/reward.txt /logs/verifier/reward.json

export PYTHONPATH=/tests/vendor

python /tests/evaluate.py \
  --candidate /app/output/test-points.json \
  --rubric /tests/rubric.json \
  --output /logs/verifier/reward.json \
  --details-output /logs/verifier/judge-details.json

exit $?
