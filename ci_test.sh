#!/bin/bash
echo "Запуск тестов..."
pytest --maxfail=1 --disable-warnings --tb=short

chmod +x ci_test.sh