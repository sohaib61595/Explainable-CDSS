#!/bin/sh
# Persistent volumes (Railway /data) mount root-owned, shadowing the image's
# chown, so the non-root appuser cannot write the clinician/patient stores.
# Start as root, fix ownership of the data dir, then drop to appuser.
set -e
if [ "$(id -u)" = "0" ]; then
    DATA_DIR="${CDSS_DATA_DIR:-/data}"
    mkdir -p "$DATA_DIR"
    chown -R appuser:appuser "$DATA_DIR" /app/data /app/reports 2>/dev/null || true
    exec setpriv --reuid=appuser --regid=appuser --clear-groups "$@"
fi
exec "$@"
