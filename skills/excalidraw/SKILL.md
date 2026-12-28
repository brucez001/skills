---
name: excalidraw
description: Draw, read and change Excalidraw diagrams as data, with no mouse, and preview them as PNG. Use when asked to draw, sketch or diagram something in Excalidraw or on a board, canvas or whiteboard, to look at or edit an .excalidraw file or a board, or when given a Draw board URL.
---

# Excalidraw diagrams

You edit an `.excalidraw` file as data, and the user edits the same drawing by hand in Excalidraw. Do not drive the editor with the mouse, and do not write a scene's JSON yourself.

`scripts/scene.py` in this skill's folder changes, checks and renders the file. Run it with `python3`. `scene.py --help` lists its operations.

## Choosing where the diagram lives

- The user names a file or asks for one: work on that file.
- Otherwise run `python3 scripts/draw.py status`. It checks for a board site, which is optional.
  - Exit 0: a site is connected. Follow [references/draw.md](references/draw.md) to get the working file and to publish it.
  - Exit 3: there is no site. Work on a local file. This is the normal case, so leave the site out of your reply unless the user asked for a board on it.
  - Exit 4: the site is set up but did not answer. Tell the user what it said and offer a local file.

Save a new local file where the user asks. Otherwise use the project's docs folder, or the working directory when there is none.

## Editing

1. For an existing drawing, read it with `scene.py describe <path>` immediately before every edit, because the user may have changed it. Captions appear alongside their owners. Arrows show their endpoints.
2. Write a JSON list of operations to a temporary file and run `scene.py apply <path> <ops.json>`. It creates the drawing if the file does not exist. The whole list applies or none of it does. Fix every warning it prints.
3. Run `scene.py render <path> --out <temporary.png>` and view the PNG. Look for clipped labels, overlaps, arrows that cross each other or run through a box, and uneven spacing. Fix and render again until it reads well.
4. Give the user the drawing. For a local file, that is its path and the PNG. They can open the file at excalidraw.com or in an editor's Excalidraw extension. If they already have it open, tell them to reload it.

## Protecting the user's work

- Change only what was asked. Leave the user's own elements, positions and styling alone.
- A free text that `describe` shows `on` a shape is the user's hand-placed caption. It does not follow its shape, so move or delete it in the same list.
- Start a new drawing for each new topic. Reuse one only when the user asks to continue it or names it.

## Drawing so it reads

- Pick one direction of flow, left to right or top to bottom, and lay out rows and columns before writing operations. Place the first box with `x`, `y` and the rest with `right_of`, `below`, `left_of` or `above`, so rows stay aligned when a label changes a box's size.
- Leave a `gap` of 100 between boxes, and 140 or more where an arrow carries a label.
- Give boxes with the same role the same `tone`, and use at most four tones. Group related boxes with a `zone`.
- Keep a label to a few words. Label an arrow only when the relationship is not obvious from its ends.
- Route an arrow around a box with `elbow` or `waypoints` instead of through it.
- Put a title in a `text` above the diagram.
- The default style is clean lines in a plain font. Pass `--style sketch` to `apply` only when the user asks for a hand-drawn look.
