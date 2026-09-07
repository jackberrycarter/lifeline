#!/usr/bin/env bash
# Generates a self-signed TLS cert for local/LAN use into ./tls/.
# HTTPS is required (not cosmetic) -- the barcode scanner needs camera access
# via getUserMedia(), which browsers block on plain HTTP for anything but
# localhost. Your browser will show a one-time "not secure" warning per
# device the first time you visit; click through it, it's expected for a
# self-signed cert on a private server.
#
# Usage: ./generate-cert.sh [primary-hostname] [extra-SAN ...]
# Example: ./generate-cert.sh mytracker.local 192.168.1.50 mytracker.tailnet.ts.net

set -euo pipefail

PRIMARY="${1:-localhost}"
shift || true
EXTRA_SANS=("$@")

mkdir -p tls

SAN="DNS:${PRIMARY},DNS:localhost,IP:127.0.0.1"
for s in "${EXTRA_SANS[@]}"; do
  if [[ "$s" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    SAN="${SAN},IP:${s}"
  else
    SAN="${SAN},DNS:${s}"
  fi
done

openssl req -x509 -newkey rsa:2048 -nodes \
  -keyout tls/key.pem -out tls/cert.pem \
  -days 730 \
  -subj "/CN=${PRIMARY}" \
  -addext "subjectAltName=${SAN}"

echo "Wrote tls/cert.pem and tls/key.pem, valid 2 years, covering: ${SAN}"
