#!/usr/bin/env bash
# End-to-end test of the ROS chain. Runs inside the ROS container, see README.md.
set -eo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

if ! command -v ros2 >/dev/null || ! ros2 pkg prefix metamove_bridge >/dev/null 2>&1; then
    echo "metamove_bridge is not available - run this inside the ROS container, see README.md" >&2
    exit 1
fi
pip install --break-system-packages --quiet --ignore-installed cbor2 roslibpy protobuf
rm -rf /tmp/metamove_e2e
exec python3 -m pytest -v -p no:cacheprovider "$here/test_chain.py" "$@"
