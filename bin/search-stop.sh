#!/usr/bin/env bash
# Stop the practice search server that bin/search-start.sh started.
# This also removes it, with the events loaded into it; load them again next time.

set -u

NAME="practice-search"

if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then
  echo "Docker is not running, so the search server is not running either."
  exit 0
fi
if [ -z "$(docker ps -aq --filter "name=^${NAME}\$")" ]; then
  echo "The search server is not running."
  exit 0
fi
docker rm -f "$NAME" >/dev/null
echo "The search server is stopped."
