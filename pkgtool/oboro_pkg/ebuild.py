"""Turning a foreign package into something Portage can install and remove."""
from __future__ import annotations

import re

CATEGORY = "foreign-pkg"
LICENSE = "foreign-package"
DEFAULT_HOMEPAGE = "https://wiki.gentoo.org/"
# Characters a web address may have in the ebuild: none that bash reads inside
# double quotes (" $ ` \), no spaces, no brackets or quotes of any kind.
WEB_ADDRESS = re.compile(r"https?://[A-Za-z0-9._~:/?#@%&=+,;-]{1,200}")
# "category/name" or "category/name:slot": what a dependency of ours looks like.
ATOM = re.compile(r"[A-Za-z0-9][A-Za-z0-9+_.-]*/[A-Za-z0-9][A-Za-z0-9+_.-]*(:[A-Za-z0-9+_.*-]+)?")


def portage_name(name: str) -> str:
    """A valid Portage package name from a Debian or RPM one."""
    name = re.sub(r"[^a-z0-9+_-]", "-", name.lower()).strip("-_+") or "package"
    if not name[0].isalnum():
        name = "x" + name
    # A name must not end in something that reads as a version ("-1", "-2.0").
    if re.search(r"-\d[\d.]*$", name):
        name += "-pkg"
    return name


def portage_version(version: str) -> str:
    """A valid Portage version: the leading dotted numbers of the original.
    '1:2.10-3+b1' -> '2.10', '130.0.6723.58-1' -> '130.0.6723.58'."""
    version = version.split(":", 1)[-1]                 # drop a Debian epoch
    match = re.match(r"[0-9]+(\.[0-9]+)*", version)
    return match.group(0) if match else "0"


def distfile(name: str, version: str, kind: str) -> str:
    return f"oboro-foreign-{portage_name(name)}-{portage_version(version)}.{kind}"


def quote(text: str) -> str:
    """For a double-quoted bash string in the ebuild. Whatever a package says
    about itself ends up here, and Portage reads the ebuild as root, so the
    result is one line of printable characters in which bash sees only text."""
    one_line = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    # Cut before escaping: a cut after the backslash of an escape would
    # change what the next character means.
    return re.sub(r'(["\\$`])', r"\\\1", one_line[:180])


def web_address(text: str) -> str:
    """The package's website if it is a plain http(s) address, else a neutral one."""
    text = (text or "").strip()
    return text if WEB_ADDRESS.fullmatch(text) else DEFAULT_HOMEPAGE


def render(*, name: str, version: str, kind: str, summary: str, homepage: str,
           source_name: str, depends: list[str]) -> str:
    """The ebuild. It unpacks the package file as it is: nothing is built.
    Raises ValueError for a kind or a dependency that is not what we make."""
    if kind not in ("deb", "rpm"):
        raise ValueError(f"unknown kind of package: {kind!r}")
    for atom in depends:
        if not ATOM.fullmatch(atom):
            raise ValueError(f"not a Portage dependency: {atom!r}")
    rdepend = "\n\t".join(sorted(set(depends)))
    unpack = (
        '	bsdtar -x -p -f "${DISTDIR}/${A}" -C "${ED}" || die "cannot unpack the package"'
        if kind == "rpm" else
        '	bsdtar -x -f "${DISTDIR}/${A}" -C "${T}" --include "data.tar*" || die\n'
        '	bsdtar -x -p -f "${T}"/data.tar* -C "${ED}" || die "cannot unpack the package"'
    )
    return f'''# Written by the Oboro OS package installer from {quote(source_name)}.
# It installs the files of that {kind} package unchanged. Remove the package
# with the installer or with: emerge --unmerge {CATEGORY}/{portage_name(name)}

EAPI=8

inherit xdg

DESCRIPTION="{quote(summary) or portage_name(name)} ({kind} {quote(version)})"
HOMEPAGE="{quote(web_address(homepage))}"
SRC_URI="{distfile(name, version, kind)}"
S="${{WORKDIR}}"

LICENSE="{LICENSE}"
SLOT="0"
KEYWORDS="amd64"
RESTRICT="fetch mirror strip bindist"

RDEPEND="
	{rdepend}
"

QA_PREBUILT="*"

src_unpack() {{
	:
}}

src_install() {{
	# As root, so that owners and special permissions are kept.
	dodir /
{unpack}

	# This system has /bin, /sbin, /lib and /lib64 as links into /usr.
	local pair from to
	for pair in usr/sbin:usr/bin sbin:usr/bin bin:usr/bin lib64:usr/lib64 lib:usr/lib; do
		from=${{pair%%:*}} to=${{pair##*:}}
		if [[ -d ${{ED}}/${{from}} && ! -L ${{ED}}/${{from}} ]]; then
			mkdir -p "${{ED}}/${{to}}" || die
			cp -a "${{ED}}/${{from}}/." "${{ED}}/${{to}}/" || die
			rm -rf "${{ED}}/${{from}}" || die
		fi
	done
}}
'''
