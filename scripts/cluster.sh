#!/usr/bin/env bash
# Run on Linux with Docker Engine and an existing attachable Swarm overlay.
set -euo pipefail
cd "$(dirname "$0")/.."
export WQ_CLUSTER_NETWORK="${WQ_CLUSTER_NETWORK:-waterscope-private}"
controller=(docker compose -p waterscope-lan --profile hdfs -f docker-compose.yml -f docker-compose.cluster.yml)
worker=(docker compose -p waterscope-executor -f docker-compose.worker.yml)
require_swarm() {
  if [[ "$(docker info --format '{{.Swarm.LocalNodeState}}')" != active ]]; then
    echo 'Join both machines to the same Docker Swarm first.' >&2
    exit 1
  fi
}
node() {
  export WQ_NODE_NAME="${2:-wq-worker-02}"
  [[ "$WQ_NODE_NAME" =~ ^[a-z][a-z0-9-]{0,61}[a-z0-9]$ ]] || { echo 'Invalid node name' >&2; exit 1; }
}
case "${1:-help}" in
  controller)
    require_swarm
    docker network inspect "$WQ_CLUSTER_NETWORK" --format '{{.Driver}} {{.Attachable}}' | grep -qx 'overlay true'
    "${controller[@]}" build dashboard
    "${controller[@]}" up -d spark-master spark-worker-1 spark-worker-2
    ;;
  worker)
    require_swarm
    node "$@"
    mkdir -p data/worker-profiles
    "${worker[@]}" up -d --build
    "${worker[@]}" ps
    ;;
  verify)
    node "$@"
    "${controller[@]}" run --rm --no-deps -T dashboard timeout 150 python -m scripts.check_cluster --probe --expect "$WQ_NODE_NAME"
    ;;
  run)
    require_swarm
    node "$@"
    "${controller[@]}" run --rm --no-deps -T dashboard python -m scripts.check_cluster --expect "$WQ_NODE_NAME"
    "${controller[@]}" up -d
    "${controller[@]}" ps
    ;;
  status)
    "${controller[@]}" ps
    "${controller[@]}" exec -T dashboard python -m scripts.check_cluster
    ;;
  stop)
    "${controller[@]}" down
    ;;
  stop-worker)
    node "$@"
    "${worker[@]}" down
    ;;
  *)
    echo 'Controller: bash scripts/cluster.sh controller | verify [worker] | run [worker] | status | stop'
    echo 'Worker:     bash scripts/cluster.sh worker [worker] | stop-worker [worker]'
    ;;
esac
