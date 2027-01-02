"""Command line interface: aleph-kb init|add|today|list|search|tag|links|backlinks|stats|export"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import KnowledgeBase
from .export import export_html


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="aleph-kb", description=__doc__)
    p.add_argument("--root", default=".", help="knowledge base directory (default: .)")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="create notes/ directory")

    a = sub.add_parser("add", help="add a note")
    a.add_argument("title")
    a.add_argument("--body", default="", help="note body (markdown)")
    a.add_argument("--tags", default="", help="comma-separated tags")

    td = sub.add_parser("today", help="create (or open) today's daily note; "
                                      "a body is appended if it already exists")
    td.add_argument("--body", default="", help="text to put in / append to the note")
    td.add_argument("--tags", default="", help="extra comma-separated tags")
    td.add_argument("--date", default=None, help="YYYY-MM-DD (default: today)")

    sub.add_parser("list", help="list all notes, newest first")

    s = sub.add_parser("search", help="full-text search titles, bodies and tags")
    s.add_argument("query")

    t = sub.add_parser("tag", help="list notes with a tag")
    t.add_argument("tag")

    lk = sub.add_parser("links", help="list [[wikilinks]] a note points to")
    lk.add_argument("title")

    bl = sub.add_parser("backlinks", help="list notes linking to a title")
    bl.add_argument("title")

    sub.add_parser("stats", help="note/tag/character counts")

    e = sub.add_parser("export", help="export a static HTML site")
    e.add_argument("--out", default="site/index.html")
    e.add_argument("--title", default="Knowledge Base")

    args = p.parse_args(argv)
    kb = KnowledgeBase(Path(args.root))

    if args.cmd == "init":
        kb.init()
        print(f"initialized {kb.notes_dir}")
    elif args.cmd == "add":
        body = args.body or (sys.stdin.read() if not sys.stdin.isatty() else "")
        note = kb.add(args.title, body,
                      [t.strip() for t in args.tags.split(",") if t.strip()])
        print(f"added {note.path}")
    elif args.cmd == "today":
        body = args.body or (sys.stdin.read() if not sys.stdin.isatty() else "")
        try:
            note, created = kb.daily(
                args.date, body,
                [t.strip() for t in args.tags.split(",") if t.strip()])
        except ValueError:
            p.error(f"invalid --date {args.date!r}, expected YYYY-MM-DD")
        verb = "created" if created else ("updated" if body.strip() else "exists")
        print(f"{verb} {note.path}")
    elif args.cmd in ("list", "search", "tag"):
        notes = (kb.all_notes() if args.cmd == "list"
                 else kb.search(args.query) if args.cmd == "search"
                 else kb.by_tag(args.tag))
        for n in notes:
            tags = f" [{', '.join(n.tags)}]" if n.tags else ""
            print(f"{n.created}  {n.title}{tags}")
        print(f"-- {len(notes)} note(s)")
    elif args.cmd == "links":
        match = [n for n in kb.all_notes() if n.title == args.title]
        for link in (match[0].links if match else []):
            print(link)
        print(f"-- {len(match[0].links) if match else 0} link(s)")
    elif args.cmd == "backlinks":
        notes = kb.backlinks(args.title)
        for n in notes:
            print(f"{n.created}  {n.title}")
        print(f"-- {len(notes)} backlink(s)")
    elif args.cmd == "stats":
        st = kb.stats()
        print(f"notes: {st['notes']}\nchars: {st['chars']}")
        for tag, count in sorted(st["tags"].items(), key=lambda x: -x[1]):
            print(f"  #{tag}: {count}")
    elif args.cmd == "export":
        out = export_html(kb, Path(args.root) / args.out, args.title)
        print(f"exported {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
