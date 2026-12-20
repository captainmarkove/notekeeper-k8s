#!/usr/bin/env bash
# Gradually increases memory load on the notes-web service.
# Each request makes the pod that serves it hold MB MiB for SECONDS seconds;
# the Service spreads the requests over all ready pods.
URL=${1:-http://$(minikube ip):30080}
for step in 1 2 3 4 5 6; do
  echo "== step $step: $((step * 2)) requests of 40 MiB"
  for i in $(seq 1 $((step * 2))); do
    curl -s "$URL/memory-load?mb=40&seconds=240"; echo
  done
  sleep 30
done
