#!/bin/bash
# Harbor verifier for a Gatekeeper task.
#
# 1. install the hidden suite (the agent never saw it), 2. run the fail-to-pass feature tests,
# 3. run the existing suite as the regression guard, 4. score per the validation matrix and write
# the reward to /logs/verifier/reward.txt.
set -uo pipefail

mkdir -p /logs/verifier /tmp/verifier

cp -f /tests/test_gatekeeper.py /testbed/tests/test_gatekeeper.py

cd /testbed

python -m pytest tests/test_gatekeeper.py -q -p no:cacheprovider \
    -W ignore::pytest.PytestUnknownMarkWarning \
    --json-report --json-report-file=/tmp/verifier/feature.json
echo $? > /tmp/verifier/feature.exit

# Bare `pytest` mirrors the repository's own configuration, exactly as the recorded baseline ran.
python -m pytest -q -p no:cacheprovider --ignore=tests/test_gatekeeper.py \
    --json-report --json-report-file=/tmp/verifier/regression.json
echo $? > /tmp/verifier/regression.exit

cp -f /tmp/verifier/feature.json /logs/verifier/feature.json 2>/dev/null || true
cp -f /tmp/verifier/regression.json /logs/verifier/regression.json 2>/dev/null || true

python /tests/score.py
