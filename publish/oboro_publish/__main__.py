"""The command behind scripts/publish-iso.sh."""

import argparse
import sys
from pathlib import Path

from . import config
from .config import ConfigError
from .menu import Menu
from .tool import Problem, Tool

USAGE = """\
scripts/publish-iso.sh [command] [options]

Without a command, in a terminal: a menu of everything below.

  publish            upload the ISO in out/ to every server and write its page
                     (also what an option without a command means, and what
                     happens without a terminal)
      --iso FILE         another image than out/<id>-<version>-amd64.iso
      --keep N           afterwards keep only the N newest versions on the server
      --replace          the same as --keep 1
      --limit KIB        upload no faster than this, in KiB per second
  page               write the page again from what the server holds
  list               what each server holds and how much room it has left
  check              ask the web addresses whether they give what the server holds
      --full             also download the newest image and compare its checksum
  remove VERSION...  take versions off the server and write the page again
  notice             the legal notice (Impressum) the pages carry, and where it is kept
  servers            the servers in the configuration
  add NAME           add a server (--target, --url, --ssh, --limit; asks for what is missing)
  forget NAME        take a server out of the configuration; the server is not touched
  setup NAME         set the server up: nginx, the site, a certificate (--rate 8m)
  domain NAME URL    give a server another address on the web: the site, its
                     certificate and the page change, the images stay

  --server NAME      only this server; may be given more than once (default: all)
  --dry-run          say what would be done on the servers, change nothing
"""


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="scripts/publish-iso.sh", usage=USAGE, add_help=True)
    commands = top.add_subparsers(dest="command", required=True)

    def command(name, servers=True, dry_run=True):
        sub = commands.add_parser(name, usage=USAGE)
        if servers:
            sub.add_argument("--server", action="append", metavar="NAME")
        if dry_run:
            sub.add_argument("--dry-run", action="store_true")
        return sub

    publish = command("publish")
    publish.add_argument("--iso", type=Path)
    publish.add_argument("--keep", type=int)
    publish.add_argument("--replace", action="store_true")
    publish.add_argument("--limit", type=int)
    command("page")
    command("list", dry_run=False)
    command("check", dry_run=False).add_argument("--full", action="store_true")
    command("remove").add_argument("versions", nargs="+", metavar="VERSION")
    command("servers", servers=False, dry_run=False)
    command("menu", servers=False, dry_run=False)
    command("notice", servers=False, dry_run=False)
    add = command("add", servers=False, dry_run=False)
    add.add_argument("name")
    add.add_argument("--target")
    add.add_argument("--url")
    add.add_argument("--ssh", default="")
    add.add_argument("--limit", type=int, default=0)
    command("forget", servers=False, dry_run=False).add_argument("name")
    setup = command("setup", servers=False)
    setup.add_argument("name")
    setup.add_argument("--rate")
    domain = command("domain", servers=False)
    domain.add_argument("name")
    domain.add_argument("url")
    return top


def run(arguments: list[str], tool: Tool) -> int:
    arguments = list(arguments)
    if not arguments:
        arguments = ["menu" if tool.terminal else "publish"]
    elif arguments[0].startswith("-") and arguments[0] not in ("-h", "--help"):
        arguments.insert(0, "publish")
    args = parser().parse_args(arguments)
    if args.command == "menu":
        return Menu(tool).run()
    if args.command == "publish":
        if args.replace and args.keep not in (None, 1):
            raise Problem("--replace keeps one version: leave --keep out")
        return tool.publish(args.iso, args.server, 1 if args.replace else args.keep, args.limit, args.dry_run)
    if args.command == "page":
        return tool.page(args.server, args.dry_run)
    if args.command == "list":
        return tool.list_images(args.server)
    if args.command == "check":
        return tool.check(args.server, args.full)
    if args.command == "remove":
        return tool.remove(args.versions, args.server, args.dry_run)
    if args.command == "servers":
        return tool.show_servers()
    if args.command == "notice":
        return tool.show_notice()
    if args.command == "add":
        tool.add(args.name, args.target, args.url, args.ssh, args.limit)
        return 0
    if args.command == "forget":
        config.forget(tool.conf, args.name)
        tool.say(f"    {args.name} is no longer in {tool.conf}; the server itself was not touched")
        return 0
    if args.command == "domain":
        return tool.change_domain(args.name, args.url, args.dry_run)
    return tool.setup([args.name], args.rate, args.dry_run)


def main() -> int:
    try:
        return run(sys.argv[1:], Tool())
    except (Problem, ConfigError) as error:
        print(f"publish-iso: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\npublish-iso: stopped", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
