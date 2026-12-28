#!/usr/bin/env bash
# Simulates publishing: starts a temporary registry, pushes the images to it,
# lists the tags it received, and removes the registry again.
#
# Usage: scripts/publish.sh <tag> <service>...
set -euo pipefail

tag="$1"
shift

# A fixed port, because Docker Desktop cannot push to a randomly assigned one.
# Not 5000, because macOS AirPlay uses it.
registry="127.0.0.1:${REGISTRY_PORT:-5001}"
container="$(docker run --detach --rm --publish "$registry:5000" registry:3)"
trap 'docker stop "$container" >/dev/null' EXIT

curl --silent --fail --retry 20 --retry-delay 1 --retry-all-errors "http://$registry/v2/" >/dev/null

for service in "$@"; do
  for image_tag in "$tag" latest; do
    docker tag "$service:$tag" "$registry/$service:$image_tag"
    docker push --quiet "$registry/$service:$image_tag"
    docker rmi "$registry/$service:$image_tag" >/dev/null
  done
  echo "Registry now has: $(curl --silent --fail "http://$registry/v2/$service/tags/list")"
done
