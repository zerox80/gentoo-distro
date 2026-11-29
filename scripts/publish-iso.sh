#!/usr/bin/env bash
# Publishes the ISO that was built on web servers of your own: uploads it and
# its checksum with rsync and writes the download page (website/index.html)
# from what the server then holds.
#
#   scripts/publish-iso.sh                    in a terminal: a menu of everything below
#   scripts/publish-iso.sh publish            publish out/<id>-<version>-amd64.iso on every server
#   scripts/publish-iso.sh --replace          ... and take every other version off the servers
#   scripts/publish-iso.sh add NAME           add a server; "setup NAME" gives it nginx, the site
#                                             and a certificate
#   scripts/publish-iso.sh list               what each server holds
#   scripts/publish-iso.sh --help             everything else
#
# The servers are not in the repository: they are in ~/.config/oboro/publish.conf
# (see publish/oboro_publish/config.py). The first run on a machine asks for one.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
PYTHONPATH="$root/publish${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m oboro_publish "$@"
