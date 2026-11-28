"""Pending updates of Flatpak applications and runtimes."""
from __future__ import annotations

COLUMNS = "application,version,branch,download-size"


def list_argv() -> list[str]:
    return ["flatpak", "remote-ls", "--updates", "--system", f"--columns={COLUMNS}"]


def update_argv() -> list[str]:
    return ["flatpak", "update", "--system", "--assumeyes", "--noninteractive"]


def parse_updates(output: str) -> list[dict]:
    """Rows of ``flatpak remote-ls --updates``; columns are tab-separated."""
    updates = []
    for line in output.splitlines():
        fields = [f.strip() for f in line.split("\t")]
        if len(fields) < 3 or "." not in fields[0]:
            continue
        fields += [""] * (4 - len(fields))
        updates.append({"name": fields[0], "new": fields[1], "branch": fields[2],
                        "size": fields[3].replace("\xa0", " ")})
    return updates
