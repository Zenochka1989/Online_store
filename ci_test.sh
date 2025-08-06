#!/bin/bash
echo "Running tests..."
pytest --maxfail=1 --disable-warnings --tb=short

chmod +x ci_test.sh