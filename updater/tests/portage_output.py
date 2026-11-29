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

# --pretend with a blocker. Portage lists the packages (_show_merge_list), then
# explains the conflict, and exits 1.
BLOCKED_PRETEND = """
These are the packages that would be merged, in order:

Calculating dependencies ... done!
Dependency resolution took 1.84 s (backtrack: 0/20).

[binary     U  ] dev-libs/glib-2.86.3-1:2::gentoo [2.86.2:2::gentoo] 5,112 KiB
[ebuild     U  ] app-misc/newer-3.0::gentoo [2.0::gentoo] 140 KiB
[blocks B      ] <app-misc/older-2.0 ("<app-misc/older-2.0" is soft blocking app-misc/newer-3.0)

 * Error: The above package list contains packages which cannot be
 * installed at the same time on the same system.

  (app-misc/older-1.5:0/0::gentoo, installed) pulled in by
    app-misc/older required by @selected 

For more information about Blocked Packages, please refer to the following
section of the Gentoo Linux x86 Handbook (architecture is irrelevant):

https://wiki.gentoo.org/wiki/Handbook:X86/Working/Portage#Blocked_packages

"""
