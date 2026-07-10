#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Usage: bash scripts/capture-http.sh <case-name> <command> [args...]" >&2
  exit 1
fi

case_name="$1"
shift

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
safe_case="$(printf '%s' "${case_name}" | tr -c 'A-Za-z0-9._-' '_')"
out_dir="${root_dir}/evidence/${stamp}_${safe_case}"
mkdir -p "${out_dir}"

printf '%s\n' "$*" > "${out_dir}/command.txt"

set +e
"$@" >"${out_dir}/stdout.txt" 2>"${out_dir}/stderr.txt"
exit_code=$?
set -e

printf '%s\n' "${exit_code}" > "${out_dir}/exit_code.txt"

echo "Evidence saved to: ${out_dir}"
echo "  command.txt"
echo "  stdout.txt"
echo "  stderr.txt"
echo "  exit_code.txt"
echo "Exit code: ${exit_code}"

exit "${exit_code}"
