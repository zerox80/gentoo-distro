#!/usr/bin/env python3
"""Keeps the cache of binary packages the build compiled itself (PKGDIR) from
growing without end. Runs inside a build stage, against that stage's Gentoo
snapshot.

Removed are packages that this snapshot cannot use any more:
- whose version is no longer in the Gentoo repository,
- that came from another repository (ours are always built from source, see
  build/portage/repos.conf/oboro.conf),
- and, of one version built several times with the same USE flags (after a
  dependency changed, or for another kernel), all but the newest.

Nothing here decides what a build installs: Portage takes a package from the
cache only where version, USE flags and dependencies still match.
"""
import os
import subprocess

import portage


def main():
    bintree = portage.db[portage.root]["bintree"]
    bintree.populate()
    bindb = bintree.dbapi
    portdb = portage.db[portage.root]["porttree"].dbapi

    newest = {}
    remove = []
    for pkg in bindb.cpv_all():
        repo, use, built = bindb.aux_get(pkg, ["repository", "USE", "BUILD_TIME"])
        if repo != "gentoo" or not portdb.cpv_exists(pkg, myrepo="gentoo"):
            remove.append(pkg)
            continue
        key = (str(pkg), " ".join(sorted(use.split())))
        built = int(built or 0)
        if key not in newest:
            newest[key] = (built, pkg)
        elif built > newest[key][0]:
            remove.append(newest[key][1])
            newest[key] = (built, pkg)
        else:
            remove.append(pkg)

    freed = 0
    for pkg in remove:
        path = bintree.getname(pkg)
        if path and os.path.exists(path):
            freed += os.path.getsize(path)
            os.unlink(path)
    # Rewrites the index from the files that are left.
    subprocess.run(["emaint", "binhost", "--fix"], check=True,
                   stdout=subprocess.DEVNULL)

    kept = sum(os.path.getsize(os.path.join(d, f))
               for d, _, files in os.walk(bintree.pkgdir) for f in files)
    print(f">>> {bintree.pkgdir}: removed {len(remove)} binary packages "
          f"({freed >> 20} MiB), {len(newest)} left ({kept >> 20} MiB)")


if __name__ == "__main__":
    main()
