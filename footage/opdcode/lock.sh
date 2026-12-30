#!/bin/bash
# Packs a folder and locks it for the holder of take.key, as this repository's artifacts are public.
#   openssl cms -decrypt -binary -inform DER -inkey take.key -in take.cms | tar -x
set -eu
here=$(cd "$(dirname "$0")" && pwd)
tar -C "$1" -cf /tmp/take.tar .
rm -rf "${1:?}"/*
openssl cms -encrypt -binary -stream -aes256 -outform DER -in /tmp/take.tar -out "$1/take.cms" "${TAKE_PEM:-$here/take.pem}"
rm /tmp/take.tar
