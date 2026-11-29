"""Output as Portage 3.0.83 really prints it, for the tests to read."""

# What Portage 3.0.83 prints (Scheduler.py, through eerror: every line starts
# with " * ", also the empty ones). More than one package: the heading carries
# the count and is wrapped at 72 columns.
TWO_FAILED = """>>> Completed (1 of 4) sys-apps/ok-1::gentoo
>>> Emerging (2 of 4) app-misc/bad-2::oboro
 * ERROR: app-misc/bad-2::oboro failed (compile phase):
 *   emake failed
 *
 * Messages for package app-misc/bad-2-2:

 * ERROR: app-misc/bad-2::oboro failed (compile phase):
 *   emake failed

 * The following 2 packages have failed to build, install, or execute
 * postinst:
 * 
 *  (app-misc/bad-2:0/0::oboro, ebuild scheduled for merge), Log file:
 *   '/var/tmp/portage/app-misc/bad-2/temp/build.log'
 *  (dev-libs/worse-1.2-r1-3:0/0::gentoo, binary scheduled for merge) (postinst failed)
 * 
 * GNU info directory index is up-to-date.
"""

# One package: "has failed", and the heading fits on one line.
ONE_FAILED = """>>> Completed (1 of 2) sys-apps/ok-1::gentoo
>>> Emerging (2 of 2) app-misc/bad-2::oboro
 * ERROR: app-misc/bad-2::oboro failed (compile phase):
 *   emake failed

 * The following package has failed to build, install, or execute postinst:
 * 
 *  (app-misc/bad-2:0/0::oboro, ebuild scheduled for merge), Log file:
 *   '/var/tmp/portage/app-misc/bad-2/temp/build.log'
 * 
"""
