#!/usr/bin/env bash
set -euo pipefail

seconds=${1:-70}
end=$((SECONDS + seconds))
while (( SECONDS < end )); do
    status=$(curl --silent --show-error --max-time 3 --output /dev/null \
        --write-out '%{http_code}' http://127.0.0.1:8000/api/error)
    if [[ "$status" != 500 ]]; then
        printf 'Expected 500, got %s\n' "$status" >&2
        exit 1
    fi
    printf 'HTTP %s\n' "$status"
    sleep 0.5
done
