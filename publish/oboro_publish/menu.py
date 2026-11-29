"""The menu scripts/publish-iso.sh shows when it is started in a terminal
without a command. Every entry does what one of the commands does, and asks
before anything is removed."""

from . import config, release
from .config import ConfigError
from .page import PageError
from .release import human_size
from .remote import Failed, Remote
from .tool import Problem, Tool

ENTRIES = [
    ("1", "Publish the image"),
    ("2", "Publish the image and remove older versions from the servers"),
    ("3", "Show what the servers hold"),
    ("4", "Check the downloads"),
    ("5", "Remove a version from the servers"),
    ("6", "Write the download page again"),
    ("7", "Add a server"),
    ("8", "Set a server up (nginx, the site, a certificate)"),
    ("9", "Forget a server"),
    ("d", "Change the web address (domain) of a server"),
    ("i", "Legal notice (Impressum) on the pages"),
    ("q", "Quit"),
]


class _Quit(Exception):
    """The person is done."""


class _Back(Exception):
    """The person does not want this entry after all."""


class Menu:
    def __init__(self, tool: Tool):
        self.tool = tool
        self.say = tool.say

    # --- asking

    def ask(self, prompt: str) -> str:
        try:
            return self.tool.ask(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            raise _Quit from None

    def yes(self, question: str, default: bool) -> bool:
        answer = self.ask(f"{question} [{'Y/n' if default else 'y/N'}] ").lower()
        return default if not answer else answer in ("y", "yes", "j", "ja")

    def number(self, prompt: str, count: int) -> int:
        """An index into a numbered list; an empty answer goes back to the menu."""
        answer = self.ask(prompt)
        if not answer:
            raise _Back
        if not answer.isdigit() or not 1 <= int(answer) <= count:
            raise Problem(f"there is no entry {answer!r}")
        return int(answer) - 1

    def servers(self) -> dict:
        known = config.load(self.tool.conf)
        if not known:
            raise Problem("there is no server yet: add one first")
        return known

    def one_server(self, question: str) -> str:
        known = self.servers()
        if len(known) == 1:
            return next(iter(known))
        self.say(question)
        for index, server in enumerate(known.values(), 1):
            self.say(f"  {index}  {server.name:<12} {server.url}")
        return list(known)[self.number("> ", len(known))]

    def some_servers(self, question: str) -> list[str] | None:
        """The servers an entry is for: None for all of them."""
        known = self.servers()
        if len(known) == 1:
            return None
        self.say(question)
        for index, server in enumerate(known.values(), 1):
            self.say(f"  {index}  {server.name:<12} {server.url}")
        answer = self.ask("Number, or Enter for all of them > ")
        if not answer:
            return None
        if not answer.isdigit() or not 1 <= int(answer) <= len(known):
            raise Problem(f"there is no entry {answer!r}")
        return [list(known)[int(answer) - 1]]

    @staticmethod
    def named(names: list[str] | None) -> str:
        return names[0] if names else "every server"

    # --- what is shown

    def show(self) -> None:
        tool = self.tool
        image = tool.local_image()
        self.say("")
        self.say(f"{tool.name} {tool.version}: publishing")
        self.say("")
        if image.is_file():
            self.say(f"  Image    {image.name}, {human_size(image.stat().st_size)}")
        else:
            self.say(f"  Image    {image.name} is not built yet (build/build.sh)")
        known = config.load(tool.conf)
        for index, server in enumerate(known.values()):
            self.say(f"  {'Servers' if index == 0 else '       '}  {server.name:<12} {server.url}")
        if not known:
            self.say("  Servers  none yet")
        self.say("")
        for key, text in ENTRIES:
            self.say(f"  {key}  {text}")

    # --- the entries

    def publish(self, removing: bool) -> None:
        image = self.tool.local_image()
        if not image.is_file():
            raise Problem(f"{image.name} is not built yet: run build/build.sh first")
        names = self.some_servers("Publish on which server?")
        keep = None
        if removing:
            answer = self.ask("How many versions stay on the server, the new one included? [1] ") or "1"
            if not answer.isdigit() or int(answer) < 1:
                raise Problem("at least one version has to stay")
            keep = int(answer)
            if not self.yes(f"Publish {image.name} on {self.named(names)} and remove what is older than the "
                            f"newest {keep} there? What is removed cannot be brought back from the server.", False):
                raise _Back
        elif not self.yes(f"Publish {image.name} ({human_size(image.stat().st_size)}) on {self.named(names)}?", True):
            raise _Back
        self.tool.publish(None, names, keep, None, False)

    def check(self) -> None:
        names = self.some_servers("Check which server?")
        full = self.yes("Also download the newest image and compare its checksum? "
                        "That takes as long as a download.", False)
        self.tool.check(names, full)

    def remove(self) -> None:
        names = self.some_servers("Remove from which server?")
        chosen = [server for server in self.servers().values() if not names or server.name in names]
        versions = set()
        for server in chosen:
            versions.update(image.version for image in self.tool.images(Remote(server)))
        if not versions:
            raise Problem("there is no image on " + self.named(names))
        ordered = sorted(versions, key=release.version_key, reverse=True)
        self.say("Which version?")
        for index, version in enumerate(ordered, 1):
            self.say(f"  {index}  {version}")
        version = ordered[self.number("> ", len(ordered))]
        if not self.yes(f"Remove {version} from {self.named(names)}? It cannot be brought back from there.", False):
            raise _Back
        self.tool.remove([version], names, False)

    def add_server(self) -> None:
        known = config.load(self.tool.conf)
        default = "" if known else "main"
        name = self.ask(f"A short name for the server{f' [{default}]' if default else ''}: ") or default
        if not name:
            raise _Back
        self.tool.add(name, None, None, "", 0)
        if self.yes("Set it up now: nginx, the site, a certificate? "
                    "sudo will ask for its password on the server.", False):
            self.set_up(name)

    def set_up(self, name: str | None = None) -> None:
        name = name or self.one_server("Set up which server?")
        rate = self.ask("How fast may one download be, as nginx writes it (8m, 500k, 0 for no limit)? "
                        "Enter leaves it as it is, 8m on a new server: ") or None
        self.tool.setup([name], rate, False)

    def domain(self) -> None:
        name = self.one_server("Change the address of which server?")
        old = self.servers()[name]
        self.say(f"{name} is {old.url} now. The new name has to point at the server already.")
        url = self.ask("New web address (https://...): ")
        if not url:
            raise _Back
        if not self.yes(f"Change {name} from {old.url} to {url}? The site, its certificate and the page "
                        "change; the images stay. sudo will ask for its password on the server.", False):
            raise _Back
        self.tool.change_domain(name, url, False)

    def forget(self) -> None:
        name = self.one_server("Forget which server?")
        if not self.yes(f"Take {name} out of the configuration? The server itself is not touched.", False):
            raise _Back
        config.forget(self.tool.conf, name)
        self.say(f"    {name} is no longer in {self.tool.conf}")

    def notice(self) -> None:
        path = self.tool.notice_file()
        current = path.read_text().strip() if path.is_file() else ""
        if current:
            self.say("The pages carry this legal notice now:")
            for line in current.splitlines():
                self.say(f"    {line}")
        else:
            self.say("The pages carry no legal notice yet.")
        self.say("Type the notice line by line, as it is to stand on the page. An empty line ends it;")
        self.say("a single - takes the notice off the pages. It is kept on this machine only:")
        self.say(f"    {path}")
        lines = []
        while line := self.ask("  | "):
            lines.append(line)
            if lines == ["-"]:
                break
        if not lines:
            raise _Back
        if lines == ["-"]:
            if not current or not self.yes("Take the legal notice off the pages?", False):
                raise _Back
            path.unlink()
            self.say("    the notice is gone from this machine")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(lines) + "\n")
            path.chmod(0o600)
            self.say(f"    saved in {path}")
        if config.load(self.tool.conf) and self.yes("Write the pages on the servers again now?", True):
            self.tool.page(None, False)

    def run(self) -> int:
        actions = {
            "1": lambda: self.publish(False),
            "2": lambda: self.publish(True),
            "3": lambda: self.tool.list_images(None),
            "4": self.check,
            "5": self.remove,
            "6": lambda: self.tool.page(self.some_servers("Write the page of which server?"), False),
            "7": self.add_server,
            "8": self.set_up,
            "9": self.forget,
            "i": self.notice,
            "d": self.domain,
        }
        try:
            first = True
            while True:
                self.show()
                if first and not config.load(self.tool.conf):
                    self.say("")
                    self.say("No server is set up yet. Where is the image to be published?")
                    choice = "7"
                else:
                    choice = self.ask("> ").lower()
                first = False
                if choice in ("q", "quit", "exit"):
                    return 0
                action = actions.get(choice)
                if action is None:
                    self.say(f"    there is no entry {choice!r}")
                    continue
                self.say("")
                try:
                    action()
                except _Back:
                    self.say("    nothing was done")
                except (Problem, ConfigError, Failed, PageError) as error:
                    self.say(f"    {error}")
        except _Quit:
            self.say("")
            return 0
