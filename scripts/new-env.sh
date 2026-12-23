#!/bin/sh
# Write .env with independent random secrets. Refuses to overwrite.
set -eu
cd "$(dirname "$0")/.."
[ -e .env ] && { echo ".env already exists; delete it yourself to regenerate." >&2; exit 1; }
umask 077
while IFS= read -r line; do
  case "$line" in
    *=) printf '%s%s\n' "$line" "$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')" ;;
    *) printf '%s\n' "$line" ;;
  esac
done < .env.example > .env
echo "Wrote .env"
