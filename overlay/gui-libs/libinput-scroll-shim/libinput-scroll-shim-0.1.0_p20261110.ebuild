# Oboro OS package repository

EAPI=8

CRATES="
	libc@0.2.175
	once_cell@1.21.3
"

inherit cargo

# Upstream publishes no release tags; this is the commit the version refers to.
COMMIT="08085e84776c98e29917dc738a841804738d1e79"

DESCRIPTION="Preload library that scales libinput scroll deltas inside the compositor"
HOMEPAGE="https://github.com/zerox80/LD_PRELOAD-shim"
SRC_URI="
	https://github.com/zerox80/LD_PRELOAD-shim/archive/${COMMIT}.tar.gz -> ${P}.tar.gz
	${CARGO_CRATE_URIS}
"
S="${WORKDIR}/LD_PRELOAD-shim-${COMMIT}"

LICENSE="|| ( MIT Apache-2.0 )"
SLOT="0"
KEYWORDS="amd64"

RDEPEND="dev-libs/libinput"

QA_FLAGS_IGNORED="usr/lib.*/liblibinput_scroll_shim.so"

src_install() {
	dolib.so "$(cargo_target_dir)/liblibinput_scroll_shim.so"

	# Load the library into GNOME Shell only, which is the process that reads
	# libinput events, instead of into every program of the session.
	# The scale is the system default. A user overrides it in the settings
	# file, which the library re-reads while scrolling.
	local dropin="${T}/50-libinput-scroll-shim.conf"
	cat > "${dropin}" <<-UNIT || die
		[Service]
		Environment=LD_PRELOAD=${EPREFIX}/usr/$(get_libdir)/liblibinput_scroll_shim.so
		Environment=SCROLL_SCALE_Y=0.4
		Environment=SCROLL_CONFIG_FILE=%E/libinput-scroll-shim/settings.conf
	UNIT
	insinto /usr/lib/systemd/user/org.gnome.Shell@.service.d
	doins "${dropin}"

	dodoc README.md
}
