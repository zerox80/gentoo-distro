#!/usr/bin/env bash
# One-time setup of the download page on a web server that already runs nginx
# and certbot. Run it on that server as root, from the directory that holds
# this script and nginx-site.conf:
#
#   sudo bash setup-server.sh dl.example.org
#
# It creates /srv/oboro-download, owned by the user who called sudo, so that
# scripts/publish-iso.sh can put the page there later without root; installs
# the nginx site for the given host name; and asks certbot for a certificate.
# The host name has to point at this server already. Other sites are not
# touched: if nginx refuses the new site, it is taken out again.
set -euo pipefail

host=${1:?usage: setup-server.sh <host name> [user who publishes the page]}
owner=${2:-${SUDO_USER:?give the user who publishes the page as the second argument}}
root=/srv/oboro-download
here=$(dirname "$(readlink -f "$0")")
available=/etc/nginx/sites-available/oboro-download.conf
enabled=/etc/nginx/sites-enabled/oboro-download.conf

[ "$(id -u)" = 0 ] || { echo "run this as root (sudo)" >&2; exit 1; }
case "$host" in
    *[!A-Za-z0-9.-]*|"") echo "not a host name: $host" >&2; exit 2 ;;
esac
for tool in nginx certbot; do
    command -v "$tool" >/dev/null || { echo "$tool is not installed" >&2; exit 1; }
done
id "$owner" >/dev/null

install -d -o "$owner" -g "$owner" -m 0755 "$root"
if [ ! -e "$root/index.html" ]; then
    echo "<!doctype html><title>Oboro OS</title><p>Nothing has been published yet." > "$root/index.html"
    chown "$owner:$owner" "$root/index.html"
fi

# certbot writes its HTTPS lines into the installed file. Keep them when this
# script runs a second time: only a site that is not there yet is written.
if [ ! -e "$available" ]; then
    sed -e "s|@HOST@|$host|g" -e "s|@ROOT@|$root|g" "$here/nginx-site.conf" > "$available"
    created=1
else
    echo "$available is there already and is left as it is"
    created=0
fi
ln -sfn "$available" "$enabled"
if ! nginx -t; then
    rm -f "$enabled"
    [ "$created" = 0 ] || rm -f "$available"
    echo "nginx refused the configuration; the site was taken out again" >&2
    exit 1
fi
systemctl reload nginx

certbot --nginx -d "$host" --redirect --non-interactive
echo "done: https://$host/ serves $root"
