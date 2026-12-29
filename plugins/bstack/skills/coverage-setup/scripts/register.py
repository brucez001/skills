#!/usr/bin/env python3
"""Shared command line for the three bstack coverage skills. Python 3.9+."""
import argparse
import sys
from contextlib import nullcontext
from pathlib import Path

sys.dont_write_bytecode = True
from ledger import Register, atomic, initialize, location, read, writer
from report import markdown, relevant, review
from scope import encode, local, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=".", help="working checkout or project directory")
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("init", help="create a new draft only")
    setup.add_argument("--plan", help="complete draft JSON")
    setup.add_argument("--owner")
    setup.add_argument("--source", action="append", help="format=relative/path")
    commands.add_parser("check", help="validate structure, sources and accepted history")
    commands.add_parser("inventory", help="show source IDs and authoritative text")
    commands.add_parser("review", help="compute decisions if frozen, otherwise show planning gaps")
    commands.add_parser("render", help="write the generated register.md")
    commands.add_parser("affected").add_argument("paths", nargs="+")
    commands.add_parser("freeze").add_argument("approval", help="owner's reviewed decision JSON file")
    commands.add_parser("prepare").add_argument("check", help="check ID for a receipt template")
    commands.add_parser("import").add_argument("receipt", help="completed JSON attempt")
    args = parser.parse_args()
    root, main_root, folder = location(args.project)
    cmd = args.command
    if cmd == "init":
        if args.plan:
            require(not args.source and not args.owner, "use --plan or --owner with --source")
            plan = read(Path(args.plan))
        else:
            require(args.owner and args.source, "need --plan or --owner and --source format=path")
            sources = [dict(format=k, path=v) for k, v in (s.split("=", 1) for s in args.source)]
            plan = dict(schema=1, owner=args.owner, sources=sources, rules={}, checks={}, commitments={}, open=[])
        require(root == main_root, "initialize in main checkout")
        initialize(root, folder, plan)
    write = cmd in ("init", "render", "import", "freeze")
    with writer(folder) if write else nullcontext():
        reg = Register(root, main_root, folder)
        if cmd == "freeze":
            reg.freeze(read(Path(args.approval)))
        if cmd == "import":
            reg.record(read(Path(args.receipt)))
        if write:
            reg = Register(root, main_root, folder)
            atomic(local(folder, "register.md"), markdown(reg, review(reg)))
        if cmd == "review":
            out = review(reg)
        elif cmd == "inventory":
            out = reg.sources
        elif cmd == "affected":
            out = relevant(reg, args.paths)
        elif cmd == "prepare":
            out = reg.template(args.check)
        else:
            out = dict(state="frozen" if reg.frozen else "changed" if reg.head else "draft",
                       digest=reg.token, head=reg.head, scopeBlockers=len(reg.pending),
                       commitments=len(reg.cms), checks=len(reg.checks), attempts=len(reg.events))
        print(encode(out, True))
        if cmd == "check" and reg.head and not reg.frozen:
            return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, IndexError, TypeError, OSError, RecursionError) as exc:
        sys.exit("coverage unmeasured · " + str(exc))
