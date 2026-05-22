#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="noteit"
IMAGE_TAG="${IMAGE_TAG:-latest}"
CONTAINER_NAME="noteit"
HOST_PORT="${HOST_PORT:-5000}"
ENV_FILE="${ENV_FILE:-.env.production}"
INSTANCE_DIR="$(pwd)/instance"

if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: $ENV_FILE not found. Copy .env.example to $ENV_FILE and set SECRET_KEY + FLASK_ENV=production." >&2
  exit 1
fi

mkdir -p "$INSTANCE_DIR"

echo "==> Building ${IMAGE_NAME}:${IMAGE_TAG}"
docker build -t "${IMAGE_NAME}:${IMAGE_TAG}" .

if docker ps -a --format '{{.Names}}' | grep -Fxq "$CONTAINER_NAME"; then
  echo "==> Stopping existing container: $CONTAINER_NAME"
  docker stop "$CONTAINER_NAME" >/dev/null
  docker rm   "$CONTAINER_NAME" >/dev/null
fi

echo "==> Starting container: $CONTAINER_NAME"
docker run -d \
  --name "$CONTAINER_NAME" \
  --restart unless-stopped \
  --env-file "$ENV_FILE" \
  -p "0.0.0.0:${HOST_PORT}:5000" \
  -v "${INSTANCE_DIR}:/app/instance" \
  "${IMAGE_NAME}:${IMAGE_TAG}"

echo "==> Running. Logs: docker logs -f ${CONTAINER_NAME}"
echo "==> URL:  http://localhost:${HOST_PORT}"
