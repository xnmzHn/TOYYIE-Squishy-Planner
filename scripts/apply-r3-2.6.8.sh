#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 2 ]]; then
  echo "Usage: $0 /absolute/path/TOYYIE-Squishy-Planner-2.6.7.zip /absolute/path/TOYYIE-Squishy-Planner-2.6.8.zip" >&2
  exit 2
fi
SOURCE_ZIP="$1"
OUTPUT_ZIP="$2"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXPECTED_SHA256="ee0537d1bafa7d20e0420eb94c7f6535743aa5f5003c1b362fc7b76cdad52463"
ACTUAL_SHA256="$(sha256sum "$SOURCE_ZIP" | awk '{print $1}')"
if [[ "$ACTUAL_SHA256" != "$EXPECTED_SHA256" ]]; then
  echo "Refusing to patch: source ZIP SHA-256 does not match the approved 2.6.7 baseline." >&2
  exit 3
fi
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
unzip -q "$SOURCE_ZIP" -d "$WORK"
PLUGIN="$WORK/toyyie-squishy-planner-next"
if [[ ! -d "$PLUGIN" ]]; then
  echo "Expected plugin folder not found in source ZIP." >&2
  exit 4
fi
cat "$REPO_ROOT"/patches/2.6.8-r3.patch.part*.b64 \
  | base64 --decode \
  | gzip --decompress \
  | patch --batch --forward -p1 -d "$PLUGIN"
mkdir -p "$(dirname "$OUTPUT_ZIP")"
( cd "$WORK" && zip -qr "$OUTPUT_ZIP" toyyie-squishy-planner-next )
unzip -t "$OUTPUT_ZIP" >/dev/null
echo "Built: $OUTPUT_ZIP"
sha256sum "$OUTPUT_ZIP"
