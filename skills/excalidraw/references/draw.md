# Boards on a Draw site

Draw is an optional private site that hosts Excalidraw boards. The user edits a board in a browser tab while you edit the same board as data. `scripts/draw.py` moves a board between the site and a working file. `draw.py --help` lists its commands.

## Steps

1. Get a working file. Each command prints its `path` and the board's `url`.
   - A new board: `draw.py new --title "<title>" --project <project>`. Add `--from <file>` to start from a local drawing.
   - An existing one, by id or URL: `draw.py pull <board>`
2. Give the user the URL straight away. In the Codex app, open it in the side panel with `open_in_codex`.
3. Edit the working file as SKILL.md describes.
4. Publish with `draw.py push <path> --summary "<what changed>"`. An open tab updates without a reload.

`--project` is the folder the board belongs to: the product or repository under discussion, or `scratch`.

## Rules

- Pull immediately before every edit. The user may have changed the board since you last saw it.
- When `push` exits 5, pull again and compare the new file with your working copy. Reapply only compatible edits to the new file, check and render again, then push. Ask before overwriting a conflicting hand edit.
- When the user says "this" or "these", ask the site what they have selected: `draw.py selection <board>`. If `ids` is empty, ask the user which elements they mean.
- Boards start as drafts, which expire 30 days after their last change. Run `draw.py set <board> --state saved` when the user wants to keep one. Confirm that the command succeeds before saying it is saved.
- Exit 3 means no site is set up on this machine. Never read, print or look for the token yourself.
- Exit 4 means the site refused the request or could not be reached. Tell the user what it said.
