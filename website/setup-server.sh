#!/bin/sh
# Sets a web server up for the download site: nginx, the site, a certificate.
# It runs on that server as root. "scripts/publish-iso.sh setup NAME" copies
# it there and starts it; by hand, from the directory that holds this script
# and nginx-site.conf:
#
#   sudo sh setup-server.sh --host dl.example.org [--dir /srv/oboro-download]
#       [--owner USER] [--rate 8m] [--no-tls] [--rename]
#
#   --host    the name the site has on the web; it has to point at this server
#   --dir     where the site is kept (default /srv/oboro-download)
#   --owner   who publishes there (default: the user who called sudo)
#   --rate    how fast one download may be, as nginx writes it: 8m, 500k,
#             0 for no limit (default: 8m for a new site, as it is for one
#             that is there)
#   --no-tls  no certificate; the site answers on plain HTTP only
#   --rename  the site is there under another name: give it this one
#
# nginx and certbot are installed if they are missing, on systems with apt
# (Debian, Ubuntu), dnf (Fedora, RHEL and its relatives) or apk (Alpine); on
# any other system install them first. The script can be run again: a site
# that is there already keeps its certificate, and only its speed is brought
# up to date if one is given. With --rename the site gets a new name and a
# certificate for it; if that fails, it goes on answering under the old one.
# Other sites on the server are not touched: if nginx refuses the new site,
# it is taken out again.
set -eu

host="" root=/srv/oboro-download owner=${SUDO_USER:-} rate="" tls=1 rename=0
while [ $# -gt 0 ]; do
    case "$1" in
        --host|--dir|--owner|--rate)
            [ $# -ge 2 ] || { echo "$1 needs a value" >&2; exit 2; }
            case "$1" in
                --host) host=$2 ;;
                --dir) root=$2 ;;
                --owner) owner=$2 ;;
                --rate) rate=$2 ;;
            esac
            shift 2 ;;
        --no-tls) tls=0; shift ;;
        --rename) rename=1; shift ;;
        *) echo "unknown option: $1" >&2; exit 2 ;;
    esac
done

fail() { echo "$*" >&2; exit 1; }

[ "$(id -u)" = 0 ] || fail "run this as root (sudo)"
case "$host" in
    ""|*[!A-Za-z0-9.-]*) echo "not a host name: '$host' (give it with --host)" >&2; exit 2 ;;
esac
root=${root%/}
case "$root" in
    /?*) ;;
    *) echo "--dir has to be a full path: '$root'" >&2; exit 2 ;;
esac
case "$root" in
    *[!A-Za-z0-9/_.-]*) echo "--dir may only have letters, digits and / _ . - in it: '$root'" >&2; exit 2 ;;
esac
case "$rate" in
    "") ;;
    *[!0-9km]*|[km]*|*[km]?*) echo "not a speed nginx understands (8m, 500k, 0): '$rate'" >&2; exit 2 ;;
esac
[ -n "$owner" ] || { echo "say who publishes on this server: --owner USER" >&2; exit 2; }
id "$owner" >/dev/null 2>&1 || fail "there is no user '$owner' on this server"
here=$(dirname "$(readlink -f "$0")")
[ -f "$here/nginx-site.conf" ] || fail "nginx-site.conf is not next to this script"

# --- nginx and certbot, if they are not there yet
packages=""
command -v nginx >/dev/null 2>&1 || packages="nginx"
if [ "$tls" = 1 ] && ! command -v certbot >/dev/null 2>&1; then
    if command -v apk >/dev/null 2>&1; then
        packages="$packages certbot certbot-nginx"
    else
        packages="$packages certbot python3-certbot-nginx"
    fi
fi
packages=${packages# }
if [ -n "$packages" ]; then
    echo ">>> installing: $packages"
    # $packages is a list of words on purpose.
    # shellcheck disable=SC2086
    if command -v apt-get >/dev/null 2>&1; then
        apt-get update -q
        DEBIAN_FRONTEND=noninteractive apt-get install -y -q $packages
    elif command -v dnf >/dev/null 2>&1; then
        dnf install -y $packages ||
            fail "dnf could not install: $packages (on RHEL and its relatives certbot comes from EPEL)"
    elif command -v apk >/dev/null 2>&1; then
        apk add --no-cache $packages
    else
        fail "this system has no apt, dnf or apk: install $packages yourself and run this again"
    fi
fi

# --- where this nginx keeps its sites
enabled=""
if [ -d /etc/nginx/sites-available ] && [ -d /etc/nginx/sites-enabled ]; then
    site=/etc/nginx/sites-available/oboro-download.conf
    enabled=/etc/nginx/sites-enabled/oboro-download.conf
elif [ -d /etc/nginx/http.d ]; then
    site=/etc/nginx/http.d/oboro-download.conf
elif [ -d /etc/nginx/conf.d ]; then
    site=/etc/nginx/conf.d/oboro-download.conf
else
    fail "cannot tell where this nginx keeps its sites (no sites-available, http.d or conf.d in /etc/nginx)"
fi

# --- the directory the site is served from, writable for the publisher
group=$(id -gn "$owner")
install -d -o "$owner" -g "$group" -m 0755 "$root" "$root/files"
if [ ! -e "$root/index.html" ]; then
    echo "<!doctype html><title>Download</title><p>Nothing has been published yet." > "$root/index.html"
    chown "$owner:$group" "$root/index.html"
fi
if command -v selinuxenabled >/dev/null 2>&1 && selinuxenabled; then
    echo ">>> SELinux: marking $root as content for the web server"
    if command -v semanage >/dev/null 2>&1; then
        semanage fcontext -a -t httpd_sys_content_t "$root(/.*)?" 2>/dev/null ||
            semanage fcontext -m -t httpd_sys_content_t "$root(/.*)?"
        restorecon -R "$root"
    else
        chcon -R -t httpd_sys_content_t "$root"
    fi
fi

# --- (re)start nginx with whatever looks after services here
restart_nginx() {
    if [ -d /run/systemd/system ]; then
        systemctl enable nginx >/dev/null 2>&1 || true
        if systemctl is-active --quiet nginx; then systemctl reload nginx; else systemctl start nginx; fi
    elif command -v rc-service >/dev/null 2>&1 && [ -d /run/openrc ]; then
        rc-update add nginx default >/dev/null 2>&1 || true
        rc-service nginx restart
    else
        # No service manager, as in a container: reload nginx if it runs, else start it.
        nginx -s reload 2>/dev/null || nginx
    fi
}

# --- a site that is there under another name. With --rename it is written
# afresh for the new one; the old file is kept until the new name works.
backup="" old=""
if [ -e "$site" ] && ! grep -q "server_name $host;" "$site"; then
    old=$(sed -n 's/^[[:space:]]*server_name[[:space:]]*\([^;[:space:]]*\).*/\1/p' "$site" | head -n 1)
    [ "$rename" = 1 ] ||
        fail "$site is there already, for ${old:-another host name}. Run this with --rename to give the site the new name."
    [ -n "$rate" ] || rate=$(sed -n 's/^[[:space:]]*limit_rate[[:space:]]*\([^;[:space:]]*\).*/\1/p' "$site" | head -n 1)
    backup=$(mktemp)
    cp -p "$site" "$backup"
    rm -f "$site"
    echo ">>> the site changes its name from ${old:-its old one} to $host"
fi
# Puts the site of the old name back, when the new one could not be made to work.
back_to_old_name() {
    cp -p "$backup" "$site"
    rm -f "$backup"
    nginx -t >/dev/null 2>&1 && restart_nginx
}

# --- the site. certbot writes its HTTPS lines into the installed file, so a
# file that is there is kept; only the speed in it is brought up to date.
if [ -e "$site" ]; then
    created=0
    if [ -n "$rate" ]; then
        sed -i -E "s/^([[:space:]]*limit_rate )[^;]*;/\\1$rate;/" "$site"
        echo ">>> $site is there already: its speed is now $rate, the rest is left as it is"
    else
        echo ">>> $site is there already and is left as it is"
    fi
else
    created=1
    sed -e "s|@HOST@|$host|g" -e "s|@ROOT@|$root|g" -e "s|@RATE@|${rate:-8m}|g" "$here/nginx-site.conf" > "$site"
    echo ">>> wrote $site"
fi
[ -z "$enabled" ] || ln -sfn "$site" "$enabled"
if ! nginx -t; then
    if [ -n "$backup" ]; then
        back_to_old_name
        fail "nginx refused the configuration; the site answers for $old as before"
    fi
    [ -z "$enabled" ] || rm -f "$enabled"
    [ "$created" = 0 ] || rm -f "$site"
    fail "nginx refused the configuration; the site was taken out again"
fi
restart_nginx

# --- a certificate, and HTTP sent on to HTTPS
if [ "$tls" = 1 ]; then
    if grep -q "managed by Certbot" "$site"; then
        echo ">>> the site has its certificate already"
    else
        # In a terminal certbot asks for what it needs the first time:
        # an address for expiry notices and its terms.
        if [ -t 0 ]; then quiet=""; else quiet="--non-interactive"; fi
        # shellcheck disable=SC2086
        if ! certbot --nginx -d "$host" --redirect --keep-until-expiring $quiet; then
            if [ -n "$backup" ]; then
                back_to_old_name
                fail "no certificate for $host (does the name point at this server yet?). The site answers for $old as before."
            fi
            fail "no certificate for $host (does the name point at this server yet?). The site answers on plain HTTP until this is run again."
        fi
    fi
fi

# --- the name was changed: the old one's certificate has no use any more
if [ -n "$backup" ]; then
    rm -f "$backup"
    if [ -n "$old" ] && command -v certbot >/dev/null 2>&1 && [ -e "/etc/letsencrypt/renewal/$old.conf" ]; then
        if grep -rqs "letsencrypt/live/$old/" /etc/nginx; then
            echo "note: the certificate of $old is still used by another site and stays"
        elif certbot delete --cert-name "$old" --non-interactive; then
            echo ">>> removed the certificate of $old"
        fi
    fi
fi

if command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
    echo "note: firewalld is running. If the site cannot be reached from outside:"
    echo "      firewall-cmd --permanent --add-service=http --add-service=https && firewall-cmd --reload"
fi
if command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -q "^Status: active"; then
    echo "note: ufw is active. If the site cannot be reached from outside: ufw allow 80/tcp && ufw allow 443/tcp"
fi

if [ "$tls" = 1 ]; then scheme=https; else scheme=http; fi
echo "done: $scheme://$host/ serves $root, and $owner publishes there"
