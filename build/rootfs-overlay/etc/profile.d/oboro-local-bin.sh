# Commands a user installs for themselves, among them the ones the package
# installer writes for programs in a compatibility environment. Last, so that
# nothing in there can take the place of a command of the system.
case ":${PATH}:" in
    *":${HOME}/.local/bin:"*) ;;
    *) PATH="${PATH}:${HOME}/.local/bin" ;;
esac
export PATH
