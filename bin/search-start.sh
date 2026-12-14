#!/usr/bin/env bash
# Start the practice search server: OpenSearch, in a container, on this laptop only.
# Run from the practice folder: bin/search-start.sh   Stop it with: bin/search-stop.sh
# Safe to run twice. Security is off because the server listens only on this laptop
# (127.0.0.1). Never run a server like this on a shared machine.

set -u

IMAGE="opensearchproject/opensearch:2.19.1"
NAME="practice-search"
URL="http://localhost:9200"
WAIT_SECONDS=120

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is not installed. See the 'Set up the practice kit' page."
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "Docker is installed but not running (or you may not use it yet)."
  echo "Start Docker, then run this script again."
  echo "On Linux and WSL: sudo systemctl start docker, and check that 'groups' lists docker."
  exit 1
fi
if ! command -v curl >/dev/null 2>&1; then
  echo "curl is not installed. On Ubuntu and WSL: sudo apt install curl"
  exit 1
fi

if [ "$(uname -s)" = "Linux" ]; then
  map_count=$(cat /proc/sys/vm/max_map_count 2>/dev/null || echo 0)
  if [ "$map_count" -lt 262144 ]; then
    echo "Note: vm.max_map_count is $map_count; OpenSearch wants at least 262144."
    echo "If the server stops while starting, run this once, then start again:"
    echo "  sudo sysctl -w vm.max_map_count=262144"
  fi
fi

running=$(docker ps -q --filter "name=^${NAME}\$")
if [ -n "$running" ]; then
  echo "The search server is already running."
else
  # A stopped copy from an earlier run: remove it and start fresh.
  docker rm -f "$NAME" >/dev/null 2>&1
  echo "Starting the search server (the first time, Docker downloads about 1 GB)..."
  if ! docker run -d --name "$NAME" \
    -p 127.0.0.1:9200:9200 \
    -e discovery.type=single-node \
    -e DISABLE_SECURITY_PLUGIN=true \
    -e DISABLE_INSTALL_DEMO_CONFIG=true \
    -e "OPENSEARCH_JAVA_OPTS=-Xms512m -Xmx512m" \
    "$IMAGE" >/dev/null; then
    echo "Docker could not start the search server. Is port 9200 already in use?"
    exit 1
  fi
fi

waited=0
until curl -s -o /dev/null "$URL"; do
  if [ -z "$(docker ps -q --filter "name=^${NAME}\$")" ]; then
    echo "The search server stopped while starting. Its last lines:"
    docker logs --tail 15 "$NAME" 2>&1
    exit 1
  fi
  if [ "$waited" -ge "$WAIT_SECONDS" ]; then
    echo "The search server did not answer within $WAIT_SECONDS seconds."
    echo "See what it says with: docker logs --tail 20 $NAME"
    exit 1
  fi
  sleep 2
  waited=$((waited + 2))
done

# New practice indexes get no replica copies: one server has nowhere to put them.
curl -s -o /dev/null -X PUT "$URL/_index_template/practice" \
  -H 'Content-Type: application/json' \
  -d '{"index_patterns": ["events*"], "template": {"settings": {"number_of_replicas": 0}}}'

version=$(curl -s "$URL" | sed -n 's/.*"number" *: *"\([^"]*\)".*/\1/p')
echo "OpenSearch $version is ready at $URL"
