#!/usr/bin/env bash
# Gradually increases memory load on the notes-web service.
# Each request makes the pod that serves it hold MB MiB for HOLD seconds;
# the Service spreads the requests over all ready pods.
URL=${1:-http://$(minikube ip):30080}
MB=${MB:-30}
HOLD=${HOLD:-240}
for step in 1 2 3 4 5 6; do
  echo "== $(date +%T) step $step: $((step * 2)) requests, each holding ${MB} MiB for ${HOLD} s"
  for i in $(seq 1 $((step * 2))); do
    curl -s "$URL/memory-load?mb=${MB}&seconds=${HOLD}"; echo
  done
  sleep 30
done
echo "== $(date +%T) load finished; memory is released after ${HOLD} s"
