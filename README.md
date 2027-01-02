# aleph-kb 📚

**Your notes are just markdown files. aleph-kb makes them searchable — and turns them into a website.**

A zero-dependency personal knowledge base CLI in pure Python (stdlib only).
No database, no account, no lock-in: notes live as plain `.md` files you can
read with any editor, grep, version with git, and export to a single-file
static HTML site you can host anywhere.

## Quick start

```bash
git clone https://github.com/alephxai/aleph-kb.git
cd aleph-kb
pip install .               # or run from source: python -m aleph_kb

aleph-kb init
aleph-kb add "How agents remember" --tags ai,workflow \
  --body "Memory is **files**, not magic."
aleph-kb add "Reading list" --tags life --body "- Dune\n- The Making of Prince of Persia"
aleph-kb today --body "Shipped the daily note command"
aleph-kb list
aleph-kb search agents
aleph-kb tag ai
aleph-kb links "How agents remember"
aleph-kb backlinks "Memory"
aleph-kb stats
aleph-kb export --title "Ale's Knowledge Base"   # -> site/index.html
```

Pipe a body in from stdin:

```bash
cat meeting.md | aleph-kb add "Meeting notes" --tags work
```

## Note format

```markdown
---
title: How agents remember
tags: [ai, workflow]
created: 2026-12-30
---

Memory is **files**, not magic.
```

That's it. The frontmatter is optional — a bare markdown file is a note too.

## Features

- 📝 **Plain markdown notes** with title / tags / created date
- 🔎 **Full-text search** across titles, bodies and tags (Chinese-friendly)
- 🏷️ **Tag listing** and stats
- 📅 **Daily notes** — `aleph-kb today` creates today's note once (dated file, `daily` tag, starter template); running it again
  with `--body` appends instead of duplicating
- 🌐 **Static HTML export** — one self-contained file, dark-mode aware,
  headings / lists / code blocks / bold / links, with a live **search box**
  and clickable **tag filters** (no server, no dependencies)
- 🪶 **Zero dependencies**, Python ≥ 3.10, ~300 lines you can read in one sitting

## Roadmap

- [x] Backlinks between notes (`[[wikilinks]]`)
- [x] Tag pages + search box in the exported site
- [x] Daily note command (`aleph-kb today`)
- [ ] Import from Notion / Obsidian vaults
- [ ] RSS feed export

This project is iterated in public, a little every day. Issues and ideas welcome.

## Development

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
