#!/usr/bin/env bash
# Publishes the ISO that was built: uploads it and its checksum to SourceForge
# and writes the download page (website/index.html) for it.
#
#   scripts/publish-iso.sh             publish out/<id>-<version>-amd64.iso
#   scripts/publish-iso.sh --replace   ... and take every other version off SourceForge
#   scripts/publish-iso.sh --page      only write the page again, upload no ISO
#
# An interrupted upload goes on where it stopped when the script is run again.
#
# Where to publish is not in the repository. It comes from
# ~/.config/oboro/publish.conf (shell syntax) or from the environment:
#   SF_USER      SourceForge user name
#   SF_PROJECT   SourceForge project, as in its URL
#   SF_KEY       optional: the SSH key for SourceForge, ~/.ssh/sourceforge_ed25519
#                if it is not set
#   PAGE_TARGET  optional: where rsync puts the page, e.g. server:/srv/oboro-download/
# Environment: ISO (path to the image).
#
# A machine that has not published before needs nothing prepared: the script
# asks for these values and writes the file, makes the SSH key if SourceForge
# accepts none from this machine, and says how SourceForge is told about it.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf

replace=0 page_only=0
for arg in "$@"; do
    case "$arg" in
        --replace) replace=1 ;;
        --page) page_only=1 ;;
        *) echo "unknown option: $arg" >&2; exit 2 ;;
    esac
done

conf=${OBORO_PUBLISH_CONF:-$HOME/.config/oboro/publish.conf}

# The first run on a machine: ask where to publish and remember the answers.
ask_where() {
    local user project target
    echo "This machine has not published before: $conf does not exist."
    read -r -p "  SourceForge user name: " user
    case "$user" in *[!A-Za-z0-9_.-]*|"") echo "not a user name: $user" >&2; exit 2 ;; esac
    read -r -p "  SourceForge project, as in its URL: " project
    case "$project" in *[!A-Za-z0-9_.-]*|"") echo "not a project name: $project" >&2; exit 2 ;; esac
    read -r -p "  Where rsync puts the download page (server:/directory/, empty for nowhere): " target
    mkdir -p "$(dirname "$conf")"
    (
        umask 077
        printf 'SF_USER=%q\nSF_PROJECT=%q\n' "$user" "$project" > "$conf"
        [ -z "$target" ] || printf 'PAGE_TARGET=%q\n' "$target" >> "$conf"
    )
    echo "    written to $conf"
}

if [ ! -f "$conf" ] && [ -z "${SF_USER:-}" ] && [ -z "${SF_PROJECT:-}" ] && [ -t 0 ]; then
    ask_where
fi
# shellcheck disable=SC1090
[ ! -f "$conf" ] || . "$conf"
: "${SF_USER:?set SF_USER in $conf}" "${SF_PROJECT:?set SF_PROJECT in $conf}"

iso=${ISO:-out/${DISTRO_ID}-${DISTRO_VERSION}-amd64.iso}
name=$(basename "$iso")
[ -f "$iso" ] && [ -f "$iso.sha256" ] || { echo "ISO or its .sha256 not found: $iso" >&2; exit 2; }
version=${name#"${DISTRO_ID}"-}
version=${version%-amd64.iso}
case "$version" in
    [0-9]*) ;;
    *) echo "cannot tell the version from the file name: $name" >&2; exit 2 ;;
esac
sum=$(awk '{print $1; exit}' "$iso.sha256")

# SourceForge's host key comes from the repository, so that a machine that
# has never talked to SourceForge does not have to trust whatever answers.
key=${SF_KEY:-$HOME/.ssh/sourceforge_ed25519}
ssh_options=(-o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=20
    -o StrictHostKeyChecking=yes -o "UserKnownHostsFile=$PWD/scripts/sourceforge.known_hosts")
[ ! -f "$key" ] || ssh_options+=(-i "$key")
frs="$SF_USER@frs.sourceforge.net"
project_dir="/home/frs/project/$SF_PROJECT"
sf() { sftp -q "${ssh_options[@]}" -b - "$frs"; }

# How SourceForge is told about the key of this machine. Nothing but a person
# in a browser can do that.
explain_key() {
    local public
    public=$(cat "$key.pub" 2>/dev/null || ssh-keygen -y -f "$key")
    cat <<EXPLAIN

SourceForge does not let this machine in yet. It has to be told the public
half of the key $key
once, in the browser:

  1. Sign in as $SF_USER and open https://sourceforge.net/auth/shell_services
  2. Put this into "SSH Public Keys", on a line of its own, and save. Lines
     that are there already are the keys of other machines: leave them.

$public

  3. The key may not work at once. If it is still refused, try again a few
     minutes later.

If SourceForge has this key already and the key has a passphrase, load it
first: ssh-add $key

EXPLAIN
}

# Makes sure that SourceForge lets this machine in before anything is sent.
# A machine without a key that SourceForge accepts gets one of its own.
check_login() {
    local refused explained=0
    # Without -q, or sftp would keep the reason for a refusal to itself.
    while ! refused=$(echo pwd | sftp "${ssh_options[@]}" -b - "$frs" 2>&1 >/dev/null); do
        case "$refused" in
            *"Permission denied"*) ;;
            *) echo "cannot log in to SourceForge: $refused" >&2; exit 1 ;;
        esac
        if [ ! -f "$key" ]; then
            echo ">>> making an SSH key for SourceForge: $key"
            install -d -m 0700 "$(dirname "$key")"
            # No passphrase: the upload runs for a long time and unattended.
            ssh-keygen -q -t ed25519 -N "" -C "oboro-publish" -f "$key"
            ssh_options+=(-i "$key")
        fi
        if [ "$explained" = 0 ]; then
            explain_key
            explained=1
        else
            echo "SourceForge still refuses the key."
        fi
        if [ ! -t 0 ]; then
            echo "run this again when SourceForge has the key" >&2
            exit 1
        fi
        read -r -p "Press Enter when SourceForge has the key (Ctrl+C to stop) " _
    done
}

if [ "$page_only" = 0 ]; then
    echo ">>> checking the login at SourceForge"
    check_login
    # rsync takes the ssh command as one string and splits it at spaces.
    remote_shell=ssh
    for option in "${ssh_options[@]}"; do
        remote_shell+=" '$option'"
    done

    echo ">>> checking $name against its checksum"
    (cd "$(dirname "$iso")" && sha256sum --check --quiet "$name.sha256")

    echo ">>> uploading to SourceForge ($SF_PROJECT/$version)"
    rsync --archive --partial --progress --chmod=F644 -e "$remote_shell" \
        "$iso" "$iso.sha256" "$frs:$project_dir/$version/"

    # What arrived has to be as long as what was sent.
    there=$(echo "ls -l $project_dir/$version/$name" | sf 2>/dev/null | awk '!/^sftp>/ {print $5; exit}') || there=""
    here=$(stat -c %s "$iso")
    [ "$there" = "$here" ] || { echo "SourceForge has ${there:-nothing}, expected $here bytes" >&2; exit 1; }
fi

echo ">>> writing the download page"
base="https://downloads.sourceforge.net/project/$SF_PROJECT/$version"
size=$(LC_ALL=C numfmt --to=si --format=%.1f "$(stat -c %s "$iso")" | sed -E 's/([A-Za-z])$/ \1B/')
mkdir -p out/site
sed -e "s|@VERSION@|$version|g" \
    -e "s|@DATE@|$(date -u -r "$iso" +%F)|g" \
    -e "s|@SIZE@|$size|g" \
    -e "s|@ISO_URL@|$base/$name|g" \
    -e "s|@SHA_URL@|$base/$name.sha256|g" \
    -e "s|@ISO@|$name|g" \
    -e "s|@SHA256@|$sum|g" \
    website/index.html > out/site/index.html
if grep -q '@[A-Z_0-9]*@' out/site/index.html; then
    echo "the page still has fields that were not filled in" >&2
    exit 1
fi
if [ -n "${PAGE_TARGET:-}" ]; then
    rsync --archive --chmod=F644 out/site/index.html "$PAGE_TARGET"
    echo "    page sent to $PAGE_TARGET"
else
    echo "    PAGE_TARGET is not set: the page is in out/site/index.html only"
fi

if [ "$replace" = 1 ] && [ "$page_only" = 0 ]; then
    # Only folders that look like a version are ours to remove.
    echo "ls -1 $project_dir" | sf | grep -v '^sftp>' | while IFS= read -r entry; do
        other=$(basename "$entry")
        case "$other" in
            "$version"|"") continue ;;
            [0-9]*) ;;
            *) continue ;;
        esac
        echo ">>> removing version $other from SourceForge"
        printf -- '-rm %s/%s/*\nrmdir %s/%s\n' "$project_dir" "$other" "$project_dir" "$other" | sf >/dev/null
    done
fi

if [ "$page_only" = 1 ]; then
    echo ">>> the page links to $base/$name"
else
    echo ">>> published: $base/$name"
fi
