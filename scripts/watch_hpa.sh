#!/usr/bin/env bash
# Prints the HPA status, pod count and per-pod memory every 15 seconds.
for i in $(seq 1 "${1:-40}"); do
  echo "---- $(date +%T)"
  kubectl get hpa notes-web-hpa --no-headers
  kubectl top pods -l app=notes-web --no-headers 2>/dev/null
  sleep 15
done
