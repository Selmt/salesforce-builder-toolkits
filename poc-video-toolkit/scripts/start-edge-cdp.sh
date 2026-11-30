#!/usr/bin/env bash
set -euo pipefail

port="${POC_EDGE_CDP_PORT:-9333}"
profile="${POC_EDGE_PROFILE:-$HOME/.poc-video-creation/edge-profile}"
endpoint="http://127.0.0.1:${port}"

if curl --silent --fail --max-time 1 "${endpoint}/json/version" >/dev/null; then
  echo "Edge CDP is already available at ${endpoint}"
else
  mkdir -p "${profile}"
  open -na "Microsoft Edge" --args \
    "--remote-debugging-port=${port}" \
    "--user-data-dir=${profile}" \
    --no-first-run \
    --no-default-browser-check

  for _ in {1..20}; do
    if curl --silent --fail --max-time 1 "${endpoint}/json/version" >/dev/null; then
      echo "Edge CDP started at ${endpoint}"
      break
    fi
    sleep 1
  done
fi

if ! curl --silent --fail --max-time 1 "${endpoint}/json/version" >/dev/null; then
  echo "Edge CDP did not become ready at ${endpoint}" >&2
  exit 1
fi

echo
echo "Use with macOS Harness:"
echo "BU_NAME=poc-edge BU_CDP_URL=${endpoint} macos-harness"
