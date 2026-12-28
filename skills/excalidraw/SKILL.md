---
name: excalidraw
description: Draw, read and change Excalidraw boards on the user's Draw site as data, with no mouse. Use when asked to draw, sketch or diagram something on a board, canvas or whiteboard, to look at or edit a board, or when given a Draw board URL.
---

# Excalidraw boards on Draw

Draw is the user's private site of Excalidraw boards. They edit a board by hand in a browser tab while you edit the same board as data. Do not drive the editor with the mouse, and do not write a board's JSON yourself.

Two scripts in this skill's `scripts/` folder do the work. Run them with `python3`.

- `draw.py` moves a board between the site and a working file. `draw.py --help` lists its commands.
- `scene.py` changes, checks and renders the working file. `scene.py --help` lists its operations.

## Editing a board

1. Get a working file. Both commands print its `path` and the board's `url`.
   - A new board: `draw.py new --title "<title>" --project <project>`
   - An existing one, by id or URL: `draw.py pull <board>`
2. Give the user the URL straight away. In the Codex app, open it in the side panel with `open_in_codex`.
3. Read the board with `scene.py describe <path>`. Captions appear alongside their owners. Arrows show their endpoints.
4. Write a JSON list of operations next to the working file and run `scene.py apply <path> <ops.json>`. The whole list applies or none of it does. Fix every warning it prints.
5. Run `scene.py render <path>` and view the PNG. Look for clipped labels, overlaps, arrows that cross each other or run through a box, and uneven spacing. Fix and render again until it reads well.
6. Publish with `draw.py push <path> --summary "<what changed>"`.

## Rules that protect the user's work

- Pull immediately before every edit. The user may have changed the board since you last saw it.
- When `push` exits 5, pull again and compare the new file with your working copy. Reapply only compatible edits to the new file, check and render again, then push. Ask before overwriting a conflicting hand edit.
- Change only what was asked. Leave the user's own elements, positions and styling alone.
- A free text that `describe` shows `on` a shape is the user's hand-placed caption. It does not follow its shape, so move or delete it in the same list.
- Start a new board for each new topic. Reuse a board only when the user asks to continue it or gives its URL. `--project` is the folder it belongs to: the product or repository under discussion, or `scratch`.
- Boards start as drafts, which expire 30 days after their last change. Run `draw.py set <board> --state saved` when the user wants to keep one. Confirm that the command succeeds before saying it is saved.
- When the user says "this" or "these", ask the site what they have selected: `draw.py selection <board>`. If `ids` is empty, ask the user which elements they mean.
- Exit 3 means Draw is not set up on this machine. Say so and stop. Never read, print or look for the token yourself.
- Exit 4 means the site refused the request or could not be reached. Tell the user what it said.

## Drawing so it reads

- Pick one direction of flow, left to right or top to bottom, and lay out rows and columns before writing operations. Place the first box with `x`, `y` and the rest with `right_of`, `below`, `left_of` or `above`, so rows stay aligned when a label changes a box's size.
- Leave a `gap` of 100 between boxes, and 140 or more where an arrow carries a label.
- Give boxes with the same role the same `tone`, and use at most four tones. Group related boxes with a `zone`.
- Keep a label to a few words. Label an arrow only when the relationship is not obvious from its ends.
- Route an arrow around a box with `elbow` or `waypoints` instead of through it.
- Put a title in a `text` above the diagram.
- The default style is clean lines in a plain font. Pass `--style sketch` to `apply` only when the user asks for a hand-drawn look.
