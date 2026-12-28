#!/usr/bin/env python3
"""Change and check a local .excalidraw file.

  scene.py apply <file.excalidraw> <ops.json> [--style sketch]
  scene.py describe <file.excalidraw>
  scene.py check <file.excalidraw>
  scene.py render <file.excalidraw> [--out file.png]

apply runs the whole list or nothing, creates the file if needed, and prints the
check warnings. ops.json is a list:

  [{"op": "text", "text": "Sign in", "x": 0, "y": -90, "fontSize": 28},
   {"op": "box", "id": "app", "label": "Mobile app", "x": 0, "y": 0, "tone": "blue"},
   {"op": "box", "id": "api", "label": "API gateway", "right_of": "app", "gap": 140},
   {"op": "arrow", "from": "app", "to": "api", "label": "HTTPS"},
   {"op": "arrow", "from": "api", "to": "app", "waypoints": [[380, 120], [80, 120]]}]

Operations ([ ] is optional):

  box      at [id] [label] [shape] [width] [height] [tone] [code]
  text     text at [id] [fontSize] [tone] [code]
  arrow    from to [id] [label] [dashed] [two_way] [elbow] [waypoints] [tone] [code]
  zone     around [id] [label] [tone] [code]     (backdrop behind the ids in around)
  move     id [dx] [dy]
  place    id x y
  resize   id [width] [height]
  relabel  id label                              ("" removes the label)
  set      id <field> ...                        (native fields, e.g. strokeColor)
  delete   id                                    (with its label and arrows)
  find     label                                 (prints ids whose label contains it)
  get      id                                    (prints the element)
  bbox     ids                                   (prints their bounds)

at:        x y, or one of right_of | left_of | above | below: <id>, with [gap] (100)
size:      160x70 unless given; a shape grows to fit its label
shape:     rectangle (default), ellipse, diamond
tone:      plain gray blue green orange red purple cyan yellow
code:      true for a monospace label
elbow:     true for a square route between facing sides; not with waypoints
waypoints: [[x, y], ...] the arrow passes through, in canvas coordinates like x and y

Labels and bound arrows follow their shape. A free text that describe shows "on" a shape does not:
move or delete it too. find, get and bbox see the list as far as it has run; arrows follow at the end.
"""

import argparse
from bisect import bisect_left
import copy
import itertools
import json
import keyword
import math
import os
import random
import secrets
import subprocess
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path

RENDERER = "mcp-excalidraw-server@2.2.0"

TEXT_PADDING = 5  # Excalidraw's BOUND_TEXT_PADDING
LABEL_WRAP = 200
BOX_SIZE = (160, 70)
BOX_PADDING = (30, 24)
PLACE_GAP = 100
ZONE_PADDING = 24
ARROW_GAP = 6
IGNORED_OVERLAP = 4
LABEL_SIZES = {"arrow": 14, "zone": 16}
DEFAULT_SIZE = 18

# Each outline is the unit ball of a norm over (dx / half width, dy / half height).
# The number is the share of the box that Excalidraw lets a bound label use.
SHAPES = {
    "rectangle": (lambda u, v: max(abs(u), abs(v)), 1),
    "ellipse": (math.hypot, math.sqrt(0.5)),
    "diamond": (lambda u, v: abs(u) + abs(v), 0.5),
}
SOLID = set(SHAPES) | {"image", "embeddable", "iframe"}
FRAMES = ("frame", "magicframe")
SIDES = {"right_of": (1, 0), "left_of": (-1, 0), "below": (0, 1), "above": (0, -1)}
BINDINGS = ("startBinding", "endBinding")

STYLES = {"clean": {"roughness": 0, "fontFamily": 2}, "sketch": {"roughness": 1, "fontFamily": 5}}
CODE_FONT = 3
LINE_HEIGHTS = {2: 1.15, 3: 1.2, 5: 1.25}

# Open Color, as in Excalidraw's picker: (stroke, fill).
TONES = {
    "plain": ("#1e1e1e", "#ffffff"),
    "gray": ("#495057", "#e9ecef"),
    "blue": ("#1971c2", "#a5d8ff"),
    "green": ("#2f9e44", "#b2f2bb"),
    "orange": ("#e8590c", "#ffd8a8"),
    "red": ("#e03131", "#ffc9c9"),
    "purple": ("#6741d9", "#d0bfff"),
    "cyan": ("#0c8599", "#99e9f2"),
    "yellow": ("#f08c00", "#ffec99"),
}


def _em(units_per_em, advances):
    return [int(advance) / units_per_em for advance in advances.split()]


# Advance widths of ASCII 32..126, from the TTFs the renderer ships.
WIDTHS = {
    1: _em(1000, """
        500 296 328 797 803 939 719 266 415 338 516 625 257 411 274 500 688 271 712 681 640 618 640 538 765 609 242
        258 605 617 485 466 805 656 727 644 780 674 574 789 551 545 634 613 599 766 644 726 661 705 678 608 804 714
        517 746 598 516 797 491 500 500 544 826 437 667 508 502 569 547 486 501 494 219 328 487 263 633 467 554 493
        546 430 543 565 568 523 609 562 469 572 573 168 496 841"""),
    2: _em(2048, """
        569 569 727 1139 1139 1821 1366 391 682 682 797 1196 569 682 569 569 1139 1139 1139 1139 1139 1139 1139 1139
        1139 1139 569 569 1196 1196 1196 1139 2079 1366 1366 1479 1479 1366 1251 1593 1479 569 1024 1366 1139 1706
        1479 1593 1366 1593 1479 1366 1251 1479 1366 1933 1366 1366 1251 569 569 569 961 1139 682 1139 1139 1024 1139
        1139 569 1139 1139 455 455 1024 455 1706 1139 1139 1139 1139 682 1024 569 1139 1024 1479 1024 1024 1024 684
        532 684 1196"""),
    3: _em(2048, "1200 " * 95),
    5: _em(1000, """
        400 314 371 783 721 928 718 218 441 402 525 550 257 411 274 561 664 427 700 608 585 618 640 558 636 629 264
        298 550 550 550 466 829 676 761 629 780 707 661 780 573 545 569 613 543 766 632 767 698 768 736 622 857 730
        592 786 628 564 832 472 589 497 510 670 600 576 555 504 605 537 497 555 567 244 328 533 225 663 526 600 537
        539 412 543 553 548 525 693 591 530 572 504 299 544 669"""),
}


class SceneError(Exception):
    pass


# Text

def _is_wide(char):
    return unicodedata.east_asian_width(char) in ("W", "F")


def measure(text, font_size, font_family):
    """(width, height) of text as drawn; unknown families measure as Excalifont."""
    table = WIDTHS.get(font_family, WIDTHS[5])
    average = sum(table) / len(table)

    def advance(char):
        if 32 <= ord(char) < 127:
            return table[ord(char) - 32]
        return 1 if _is_wide(char) else average

    lines = text.split("\n")
    width = max(sum(map(advance, line)) for line in lines) * font_size
    return width, len(lines) * font_size * LINE_HEIGHTS.get(font_family, 1.25)


def wrap(text, max_width, font_size, font_family):
    """Break on words, and between wide characters, which are written without spaces."""
    lines = []
    for paragraph in text.split("\n"):
        words = [""]
        for char in paragraph:
            if words[-1].strip() and (char.isspace() or _is_wide(char) or _is_wide(words[-1][-1])):
                words.append("")
            words[-1] += char
        line = ""
        for word in words:
            if line.strip() and measure((line + word).rstrip(), font_size, font_family)[0] > max_width:
                lines.append(line.rstrip())
                line = word.lstrip()
            else:
                line += word
        lines.append(line.rstrip())
    return "\n".join(lines)


def _content(text):
    return text.get("originalText") or text.get("text", "")


def _block(text, max_width=None):
    """(wrapped string, width, height) of a text element at a wrap width."""
    size, family = text["fontSize"], text["fontFamily"]
    lines = wrap(_content(text), max_width, size, family) if max_width else _content(text)
    height = (lines.count("\n") + 1) * size * text.get("lineHeight", LINE_HEIGHTS.get(family, 1.25))
    return lines, measure(lines, size, family)[0], height


def _layout(text, container=None):
    fixed = not container and not text.get("autoResize", True)
    if container and container["type"] == "arrow":
        limit = max(0.7 * container["width"], 11 * text["fontSize"])  # Excalidraw's own rule
    elif container:
        limit = _room(container)[0]
    else:
        limit = text["width"] if fixed else None
    text["text"], width, text["height"] = _block(text, limit)
    if not fixed:
        text["width"] = width


def _room(shape):
    share = SHAPES.get(shape["type"], SHAPES["rectangle"])[1]
    return tuple(shape[side] * share - 2 * TEXT_PADDING for side in ("width", "height"))


def _fit(shape, text, keep_width=False):
    """Grow a shape until its label fits. It never shrinks."""
    share = SHAPES[shape["type"]][1]
    room_width, room_height = _room(shape)
    _, width, height = _block(text, room_width)
    if width <= room_width and height <= room_height:
        return
    if not keep_width:
        _, width, height = _block(text, max(room_width, LABEL_WRAP))
    if width > room_width:
        shape["width"] = math.ceil((width + BOX_PADDING[0]) / share)
    if height > room_height:
        shape["height"] = math.ceil((height + BOX_PADDING[1]) / share)


# Geometry

def _rotate(dx, dy, angle):
    return (dx * math.cos(angle) - dy * math.sin(angle), dx * math.sin(angle) + dy * math.cos(angle))


def _points(element):
    """Absolute vertices of an arrow, line or stroke."""
    points = [(element["x"] + x, element["y"] + y) for x, y in element["points"]]
    if not element.get("angle"):
        return points
    cx, cy = ((min(axis) + max(axis)) / 2 for axis in zip(*points))
    turned = [_rotate(x - cx, y - cy, element["angle"]) for x, y in points]
    return [(cx + x, cy + y) for x, y in turned]


def _bounds(element):
    """(left, top, right, bottom)."""
    if element.get("points"):
        xs, ys = zip(*_points(element))
        return min(xs), min(ys), max(xs), max(ys)
    x, y = element["x"], element["y"]
    return x, y, x + element["width"], y + element["height"]


def _union(elements):
    lefts, tops, rights, bottoms = zip(*map(_bounds, elements))
    return min(lefts), min(tops), max(rights), max(bottoms)


def _centre(element):
    left, top, right, bottom = _bounds(element)
    return (left + right) / 2, (top + bottom) / 2


def _overlap(a, b):
    """(width, height) two boxes share, or None when there is nothing worth a warning."""
    width, height = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return (width, height) if min(width, height) > IGNORED_OVERLAP else None


def _contains(outer, inner):
    return all(outer[i] <= inner[i] + 1 and outer[i + 2] >= inner[i + 2] - 1 for i in (0, 1))


def _crosses(shape, start, end):
    """Whether the segment enters the outline by more than a touch."""
    norm = SHAPES.get(shape["type"], SHAPES["rectangle"])[0]
    half_width, half_height = shape["width"] / 2 - 2, shape["height"] / 2 - 2
    if min(half_width, half_height) <= 0:
        return False
    cx, cy = _centre(shape)
    start, end = (_rotate(x - cx, y - cy, -shape.get("angle", 0)) for x, y in (start, end))

    def depth(t):
        x, y = (a + (b - a) * t for a, b in zip(start, end))
        return norm(x / half_width, y / half_height)

    low, high = 0.0, 1.0
    for _ in range(40):  # a norm is convex along a segment, so ternary search finds the deepest point
        third = (high - low) / 3
        if depth(low + third) < depth(high - third):
            high -= third
        else:
            low += third
    return depth(low) < 1


def _attach(shape, toward, gap):
    """Where the ray from a shape's centre toward a point leaves its outline, plus the gap."""
    norm = SHAPES.get(shape["type"], SHAPES["rectangle"])[0]
    cx, cy = _centre(shape)
    angle = shape.get("angle", 0)
    dx, dy = _rotate(toward[0] - cx, toward[1] - cy, -angle)
    size = norm(dx / (shape["width"] / 2 or 1), dy / (shape["height"] / 2 or 1))
    if not size:
        return cx, cy
    reach = 1 / size + gap / math.hypot(dx, dy)
    dx, dy = _rotate(dx * reach, dy * reach, angle)
    return cx + dx, cy + dy


def _elbow(start, end, gaps):
    """Three axis-aligned legs between the facing sides' midpoints."""
    (ax, ay), (bx, by) = _centre(start), _centre(end)
    across = abs(bx - ax) - (start["width"] + end["width"]) / 2
    down = abs(by - ay) - (start["height"] + end["height"]) / 2
    if across >= down:
        first, last = _attach(start, (bx, ay), gaps[0]), _attach(end, (ax, by), gaps[1])
        middle = (first[0] + last[0]) / 2
        return [first, (middle, first[1]), (middle, last[1]), last]
    first, last = _attach(start, (ax, by), gaps[0]), _attach(end, (bx, ay), gaps[1])
    middle = (first[1] + last[1]) / 2
    return [first, (first[0], middle), (last[0], middle), last]


def _is_elbow(points):
    """Four points whose legs alternate between flat and upright."""
    if len(points) != 4:
        return False
    legs = [[abs(b[axis] - a[axis]) < 0.5 for axis in (0, 1)] for a, b in zip(points, points[1:])]
    return any(all(leg[(first + i) % 2] for i, leg in enumerate(legs)) for first in (0, 1))


def _route(arrow, ends, moved, elbow):
    """Re-aim bound ends. Waypoints and unbound ends stay where they are."""
    points = _points(arrow)
    start, end = ends
    gaps = [(arrow.get(key) or {}).get("gap", ARROW_GAP) for key in BINDINGS]
    squared = bool(elbow and start and end)
    if squared:
        points = _elbow(start, end, gaps)
        aimed = [0, 1]
    else:
        straight = len(points) == 2
        # A straight arrow's centred end (focus 0) turns when either shape moves. A focus someone set by
        # hand keeps that end where they put it until its own shape moves, or until the arrow would
        # otherwise run through that shape.
        aimed = [i for i, shape in enumerate(ends)
                 if shape and (shape["id"] in moved or straight and not arrow[BINDINGS[i]].get("focus"))]
        while True:
            towards = {i: _centre(ends[1 - i]) if straight and 1 - i in aimed else points[(1, -2)[i]] for i in aimed}
            for i, toward in towards.items():
                points[(0, -1)[i]] = _attach(ends[i], toward, gaps[i])
            through = [i for i, shape in enumerate(ends) if shape and i not in aimed
                       and _crosses(shape, points[(1, -2)[i]], points[(0, -1)[i]])]
            if not through:
                break
            aimed += through
    points = [(round(px, 2), round(py, 2)) for px, py in points]
    x, y = points[0]
    arrow["points"] = [[round(px - x, 2), round(py - y, 2)] for px, py in points]
    xs, ys = zip(*arrow["points"])
    arrow.update(x=x, y=y, width=max(xs) - min(xs), height=max(ys) - min(ys), angle=0, elbowed=False)
    if squared:
        # elbowed stays false, so this is how a later move knows to keep the legs square.
        arrow["customData"] = {**(arrow.get("customData") or {}), "elbow": True}
    for key in (BINDINGS[i] for i in aimed):
        arrow[key] = {"elementId": arrow[key]["elementId"], "focus": 0, "gap": arrow[key].get("gap", ARROW_GAP)}


def _keeps_elbow(arrow):
    """A square route stays square until someone bends it off the axes."""
    if arrow.get("elbowed"):
        raise SceneError(f'arrow "{arrow["id"]}" has native elbow bindings; move its shapes in the editor')
    marked = (arrow.get("customData") or {}).get("elbow")
    return bool(marked and _is_elbow(_points(arrow)))


def _seat(label, container):
    """Put a bound label where Excalidraw draws it: in its shape, or at the middle of its arrow."""
    if container["type"] == "arrow":
        points = _points(container)
        # The exporter ignores a stored position: it draws on the middle vertex, or mid middle leg.
        a, b = points[(len(points) - 1) // 2], points[len(points) // 2]
        label["x"] = (a[0] + b[0] - label["width"]) / 2
        label["y"] = (a[1] + b[1] - label["height"]) / 2
        return
    across = {"left": 0, "right": 1}.get(label.get("textAlign"), 0.5)
    down = {"top": 0, "bottom": 1}.get(label.get("verticalAlign"), 0.5)
    for axis, side, room, at in zip("xy", ("width", "height"), _room(container), (across, down)):
        label[axis] = container[axis] + (container[side] - room) / 2 + (room - label[side]) * at
    label["angle"] = container.get("angle", 0)


# Elements

def _live(elements):
    return [element for element in elements if not element.get("isDeleted")]


def _is_zone(element):
    return bool((element.get("customData") or {}).get("zone"))


def _labels(elements):
    """The text element that labels each owner: bound to it, or grouped with a zone."""
    texts = [element for element in _live(elements) if element["type"] == "text"]
    labels = {text["containerId"]: text for text in texts if text.get("containerId")}
    loose = {text["id"]: text for text in texts if text.get("groupIds") and not text.get("containerId")}
    for element in _live(elements):
        if _is_zone(element) and element.get("groupIds"):
            caption = loose.get(element["customData"].get("captionId"))
            if caption and caption["groupIds"][0] == element["groupIds"][0]:
                labels[element["id"]] = caption
    return labels


def _title(element, labels):
    text = element if element["type"] == "text" else labels.get(element["id"])
    title = " ".join(_content(text).split()) if text else ""
    return title if len(title) <= 40 else title[:39] + "…"


def _name(element, labels):
    title = _title(element, labels)
    return f'{element["id"]} "{title}"' if title else element["id"]


def _new(kind, element_id=None, **fields):
    return {
        "id": element_id or secrets.token_urlsafe(15), "type": kind, "x": 0, "y": 0, "width": 0, "height": 0,
        "angle": 0, "strokeColor": TONES["plain"][0], "backgroundColor": "transparent", "fillStyle": "solid",
        "strokeWidth": 2, "strokeStyle": "solid", "roughness": 0, "opacity": 100, "groupIds": [], "frameId": None,
        "index": None, "roundness": None, "seed": 0, "version": 1, "versionNonce": 0, "isDeleted": False,
        "boundElements": [], "updated": 0, "link": None, "locked": False, **fields,
    }


def _tone(name):
    if name not in TONES:
        raise SceneError(f'unknown tone "{name}"; use one of {", ".join(TONES)}')
    return TONES[name]


class _Draft:
    """The elements an operations list is editing. _commit does the bookkeeping afterwards."""

    def __init__(self, elements, style):
        self.elements = elements
        self.style = STYLES[style]

    def get(self, element_id):
        for element in _live(self.elements):
            if element["id"] == element_id:
                return element
        raise SceneError(f'no live element with id "{element_id}"')

    def add(self, element, at=None):
        if any(other["id"] == element["id"] for other in self.elements):
            raise SceneError(f'id "{element["id"]}" is already used (deleted elements keep theirs)')
        self.elements.insert(len(self.elements) if at is None else at, element)

    def shape(self, kind, element_id, tone, **fields):
        stroke, fill = _tone(tone)
        fields = {"strokeColor": stroke, "backgroundColor": fill, **fields}
        return _new(kind, element_id, roughness=self.style["roughness"], **fields)

    def words(self, content, size, code, element_id=None, **fields):
        family = CODE_FONT if code else self.style["fontFamily"]
        fields = {"textAlign": "center", "verticalAlign": "middle", "containerId": None, **fields}
        return _new(
            "text", element_id, text=content, originalText=content, fontSize=size, fontFamily=family,
            lineHeight=LINE_HEIGHTS[family], autoResize=True,
            roughness=self.style["roughness"], **fields,
        )

    def position(self, width, height, x=None, y=None, gap=PLACE_GAP, **beside):
        """Top left of a new element: x and y, or beside another and centred on it."""
        if len(beside) == 1 and x is None and y is None:
            side, other = next(iter(beside.items()))
            across, down = SIDES[side]
            left, top, right, bottom = _bounds(self.get(other))
            x = (left + right - width) / 2 + across * ((right - left + width) / 2 + gap)
            y = (top + bottom - height) / 2 + down * ((bottom - top + height) / 2 + gap)
        elif beside or x is None or y is None:
            raise SceneError(f"give x and y, or one of {', '.join(SIDES)}")
        return x, y


# Operations

def _box(draft, label="", shape="rectangle", width=None, height=None, tone="plain", code=False, id=None, **at):
    if shape not in SHAPES:
        raise SceneError(f'unknown shape "{shape}"; use one of {", ".join(SHAPES)}')
    box = draft.shape(shape, id, tone, width=width or BOX_SIZE[0], height=height or BOX_SIZE[1],
                      roundness={"type": 3} if shape == "rectangle" else None)
    text = draft.words(label, DEFAULT_SIZE, code, containerId=box["id"]) if label else None
    if text:
        _fit(box, text, keep_width=width is not None)
    box["x"], box["y"] = draft.position(box["width"], box["height"], **at)
    draft.add(box)
    if text:
        draft.add(text)


def _text(draft, text, fontSize=DEFAULT_SIZE, tone="plain", code=False, id=None, **at):
    if not text.strip():
        raise SceneError("a free text cannot be empty")
    words = draft.words(text, fontSize, code, id, strokeColor=_tone(tone)[0], textAlign="left",
                        verticalAlign="top")
    _layout(words)
    words["x"], words["y"] = draft.position(words["width"], words["height"], **at)
    draft.add(words)


def _arrow(draft, from_, to, label="", dashed=False, two_way=False, elbow=False, waypoints=(), tone="plain",
           code=False, id=None):
    ends = [draft.get(from_), draft.get(to)]
    for end in ends:
        if "points" in end or end.get("containerId"):
            raise SceneError(f'an arrow cannot attach to "{end["id"]}"; use a shape or a free text')
    if from_ == to:
        raise SceneError("an arrow needs two different ends")
    if elbow and waypoints:
        raise SceneError("use elbow or waypoints, not both")
    start, end = ({"elementId": shape["id"], "focus": 0, "gap": ARROW_GAP} for shape in ends)
    arrow = draft.shape(
        "arrow", id, tone, backgroundColor="transparent", strokeStyle="dashed" if dashed else "solid",
        points=[[0, 0], *[list(point) for point in waypoints], [0, 0]], lastCommittedPoint=None,
        startBinding=start, endBinding=end, startArrowhead="arrow" if two_way else None,
        endArrowhead="arrow", elbowed=False,
    )
    _route(arrow, ends, {from_, to}, elbow)
    draft.add(arrow)
    if label:
        draft.add(draft.words(label, LABEL_SIZES["arrow"], code, containerId=arrow["id"]))


def _caption(draft, zone, label, code):
    """A zone's label is a free text grouped with it: a bound one would sit in the middle, over the members."""
    zone["groupIds"] = zone.get("groupIds") or [secrets.token_urlsafe(15)]
    text = draft.words(
        label, LABEL_SIZES["zone"], code, strokeColor=zone["strokeColor"], textAlign="left", verticalAlign="top",
        groupIds=zone["groupIds"][:1], x=zone["x"] + ZONE_PADDING / 2, y=zone["y"] + ZONE_PADDING / 2,
    )
    zone["customData"]["captionId"] = text["id"]
    _layout(text)
    return text


def _zone(draft, around, label="", tone="gray", code=False, id=None):
    members = [draft.get(member) for member in around]
    left, top, right, bottom = _union(members)
    zone = draft.shape("rectangle", id, tone, roundness={"type": 3}, customData={"zone": True}, opacity=50)
    text = _caption(draft, zone, label, code) if label else None
    head = text["height"] if text else 0
    zone.update(
        x=left - ZONE_PADDING, y=top - ZONE_PADDING - head, height=bottom - top + 2 * ZONE_PADDING + head,
        width=max(right - left + 2 * ZONE_PADDING, text["width"] + ZONE_PADDING if text else 0),
    )
    below = min(draft.elements.index(member) for member in members)
    draft.add(zone, at=below)
    if text:
        text.update(x=zone["x"] + ZONE_PADDING / 2, y=zone["y"] + ZONE_PADDING / 2)
        draft.add(text, at=below + 1)


def _move(draft, id, dx=0, dy=0):
    element = draft.get(id)
    if element.get("containerId"):
        raise SceneError(f'"{id}" is the label of "{element["containerId"]}"; move that')
    if element.get("startBinding") or element.get("endBinding"):
        raise SceneError(f'"{id}" is an arrow held by its shapes; move those')
    if element["type"] in FRAMES:
        raise SceneError(f'"{id}" is a frame and its children would stay behind; move it in the editor')
    caption = _labels(draft.elements).get(id) if _is_zone(element) else None
    for part in filter(None, (element, caption)):
        part["x"], part["y"] = part["x"] + dx, part["y"] + dy


def _place(draft, id, x, y):
    element = draft.get(id)
    _move(draft, id, x - element["x"], y - element["y"])


def _resize(draft, id, width=None, height=None):
    element = draft.get(id)
    if "points" in element or element["type"] in ("text", *FRAMES):
        raise SceneError(f'a {element["type"]} cannot be resized')
    if width is None and height is None:
        raise SceneError("give width, height or both")
    element["width"] = width or element["width"]
    element["height"] = height or element["height"]


def _relabel(draft, id, label):
    element = draft.get(id)
    if element.get("containerId"):
        element = draft.get(element["containerId"])
    if element["type"] == "text":
        if not label:
            raise SceneError("a free text cannot be empty; delete it")
        if label != _content(element):
            element["originalText"] = label
            _layout(element)
        return
    if element["type"] not in SHAPES and element["type"] != "arrow":
        raise SceneError(f'a {element["type"]} cannot have a label')
    text = _labels(draft.elements).get(element["id"])
    if label == (_content(text) if text else ""):
        return
    if not label:
        text["isDeleted"] = True
        return
    zone = _is_zone(element)
    if not text:
        if zone:
            text = _caption(draft, element, label, False)
        else:
            size = LABEL_SIZES.get(element["type"], DEFAULT_SIZE)
            text = draft.words(label, size, False, containerId=element["id"])
        draft.add(text, at=draft.elements.index(element) + 1)
    text["originalText"] = label
    if zone:
        _layout(text)
        element["width"] = max(element["width"], text["width"] + ZONE_PADDING)
    elif element["type"] != "arrow":
        # Width stays, as when typing in the editor. Growth is about the centre so rows stay level.
        width, height = element["width"], element["height"]
        _fit(element, text, keep_width=True)
        element["x"] -= (element["width"] - width) / 2
        element["y"] -= (element["height"] - height) / 2


# Fields set refuses, with the operation that owns them; None means nothing does.
OWNED = {
    "x": "move or place", "y": "move or place", "width": "resize", "height": "resize", "text": "relabel",
    "originalText": "relabel", "label": "relabel",
    **dict.fromkeys(("type", "version", "versionNonce", "updated", "isDeleted", "index", "boundElements",
                     "containerId", "frameId", "startBinding", "endBinding", "points", "elbowed", "lineHeight")),
}


def _set(draft, id, **fields):
    element = draft.get(id)
    for name, value in fields.items():
        if name in OWNED:
            owner = OWNED[name]
            raise SceneError(f'set cannot change "{name}"' + (f"; use {owner}" if owner else ""))
        if name not in element and name != "customData":
            label = _labels(draft.elements).get(element["id"])
            hint = f'; set it on the label, "{label["id"]}"' if label and name in label else ""
            raise SceneError(f'a {element["type"]} has no field "{name}"{hint}')
        element[name] = value


def _delete(draft, id):
    element = draft.get(id)
    caption = _labels(draft.elements).get(id) if _is_zone(element) else None
    gone = [part for part in (element, caption) if part]
    while gone:
        for part in gone:
            part["isDeleted"] = True
        taken = {part["id"] for part in gone}
        gone = [e for e in _live(draft.elements) if taken.intersection(_links(e))]


def _find(draft, label):
    labels = _labels(draft.elements)
    captions = {text["id"] for text in labels.values()}
    found = []
    for element in _live(draft.elements):
        text = element if element["type"] == "text" else labels.get(element["id"])
        if element["id"] not in captions and text and label.lower() in " ".join(_content(text).split()).lower():
            found.append(element["id"])
    return found


def _get(draft, id):
    return copy.deepcopy(draft.get(id))


def _bbox(draft, ids):
    left, top, right, bottom = _union([draft.get(element_id) for element_id in ids])
    return {"x": left, "y": top, "width": right - left, "height": bottom - top}


AT = "x y gap right_of left_of above below"
# name: (handler, required fields, optional fields or None for any)
OPS = {
    "box": (_box, "", "id label shape width height tone code " + AT),
    "text": (_text, "text", "id fontSize tone code " + AT),
    "arrow": (_arrow, "from to", "id label dashed two_way elbow waypoints tone code"),
    "zone": (_zone, "around", "id label tone code"),
    "move": (_move, "id", "dx dy"),
    "place": (_place, "id x y", ""),
    "resize": (_resize, "id", "width height"),
    "relabel": (_relabel, "id label", ""),
    "set": (_set, "id", None),
    "delete": (_delete, "id", ""),
    "find": (_find, "label", ""),
    "get": (_get, "id", ""),
    "bbox": (_bbox, "ids", ""),
}


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_string(value):
    return isinstance(value, str)


# (fields, test, what the value must be). Native fields are here for set.
TYPES = [
    ("x y dx dy gap angle opacity strokeWidth roughness fontFamily", _is_number, "a number"),
    ("width height fontSize", lambda v: _is_number(v) and v > 0, "a positive number"),
    ("code dashed two_way elbow autoResize locked", lambda v: isinstance(v, bool), "true or false"),
    ("id from to label text shape tone strokeColor backgroundColor fillStyle strokeStyle textAlign verticalAlign "
     + " ".join(SIDES), _is_string, "a string"),
    ("customData", lambda v: isinstance(v, dict), "an object"),
    ("around ids", lambda v: isinstance(v, list) and v and all(map(_is_string, v)), "a list of ids"),
    ("groupIds", lambda v: isinstance(v, list) and all(map(_is_string, v)), "a list of strings"),
    ("waypoints", lambda v: isinstance(v, list) and all(
        isinstance(p, list) and len(p) == 2 and all(map(_is_number, p)) for p in v), "a list of [x, y]"),
]


def _run(draft, op):
    if not isinstance(op, dict) or str(op.get("op")) not in OPS:
        raise SceneError(f'each operation needs "op", one of {", ".join(OPS)}')
    handler, required, optional = OPS[op["op"]]
    fields = {name: value for name, value in op.items() if name != "op"}
    missing = [name for name in required.split() if name not in fields]
    if missing:
        raise SceneError(f"missing {', '.join(missing)}")
    if optional is not None:
        allowed = (required + " " + optional).split()
        unknown = [name for name in fields if name not in allowed]
        if unknown:
            raise SceneError(f"unknown field {', '.join(unknown)}; it takes {', '.join(allowed)}")
    for names, test, expected in TYPES:
        for name in names.split():
            if name in fields and not test(fields[name]):
                raise SceneError(f"{name} must be {expected}")
    return handler(draft, **{name + "_" if keyword.iskeyword(name) else name: v for name, v in fields.items()})


# Commit

def _links(element):
    """The ids this element cannot exist without."""
    bound = [(element.get(key) or {}).get("elementId") for key in BINDINGS]
    return [target for target in [element.get("containerId"), *bound] if target]


ORDER_DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def _integer_length(head):
    return ord(head) - ord("a") + 2 if head.islower() else ord("Z") - ord(head) + 2


def _midpoint(a, b):
    """A fraction strictly between two fractions; b None means no upper bound."""
    if b is not None:
        same = 0
        while (a[same] if same < len(a) else ORDER_DIGITS[0]) == b[same]:
            same += 1
        if same:
            return b[:same] + _midpoint(a[same:], b[same:])
    low = ORDER_DIGITS.index(a[0]) if a else 0
    high = ORDER_DIGITS.index(b[0]) if b is not None else len(ORDER_DIGITS)
    if high - low > 1:
        return ORDER_DIGITS[(low + high + 1) // 2]
    if b is not None and len(b) > 1:
        return b[:1]
    return ORDER_DIGITS[low] + _midpoint(a[1:], None)


def _step_integer(key, up):
    """The next integer part up or down, or None past the last one."""
    head, digits = key[0], list(key[1:])
    edge, wrap = (ORDER_DIGITS[-1], ORDER_DIGITS[0]) if up else (ORDER_DIGITS[0], ORDER_DIGITS[-1])
    for i in reversed(range(len(digits))):
        if digits[i] != edge:
            digits[i] = ORDER_DIGITS[ORDER_DIGITS.index(digits[i]) + (1 if up else -1)]
            return head + "".join(digits)
        digits[i] = wrap
    if head == ("z" if up else "A"):
        return None
    if head == ("Z" if up else "a"):
        return ("a" + ORDER_DIGITS[0]) if up else ("Z" + ORDER_DIGITS[-1])
    grows = head.islower() if up else head.isupper()
    return chr(ord(head) + (1 if up else -1)) + "".join(digits + [wrap] if grows else digits[:-1])


def _key_between(a, b):
    """A fractional-index key strictly between two keys; None means no bound on that side."""
    if a is None and b is None:
        return "a" + ORDER_DIGITS[0]
    if a is None:
        whole = b[:_integer_length(b[0])]
        if whole == "A" + ORDER_DIGITS[0] * 26:  # the lowest integer part is not a key on its own
            return whole + _midpoint("", b[len(whole):])
        return whole if whole < b else _step_integer(whole, up=False)
    whole = a[:_integer_length(a[0])]
    if b is None:
        return _step_integer(whole, up=True) or whole + _midpoint(a[len(whole):], None)
    if whole == b[:_integer_length(b[0])]:
        return whole + _midpoint(a[len(whole):], b[len(whole):])
    after = _step_integer(whole, up=True)
    return after if after < b else whole + _midpoint(a[len(whole):], None)


def _order_keys(keys):
    """Keys in stacking order, changing as few as possible.

    Excalidraw rejects a scene whose keys are not valid and strictly ascending, and a changed element
    replaces the copy in an open tab. So the longest ascending run of usable keys stays, and every other
    element gets a key between its kept neighbours.
    """
    tails, tail_at, before = [], [], [None] * len(keys)
    for i, key in enumerate(keys):
        if not _is_order_key(key):
            continue
        slot = bisect_left(tails, key)
        before[i] = tail_at[slot - 1] if slot else None
        if slot == len(tails):
            tails.append(key)
            tail_at.append(i)
        else:
            tails[slot], tail_at[slot] = key, i
    kept, i = [], tail_at[-1] if tail_at else None
    while i is not None:
        kept.append(i)
        i = before[i]
    result, previous = list(keys), None
    for i in range(len(keys)):
        if kept and kept[-1] == i:
            previous = keys[kept.pop()]
        else:
            result[i] = previous = _key_between(previous, keys[kept[-1]] if kept else None)
    return result


def _is_order_key(key):
    """The head letter fixes the integer part's length; a fraction may follow and cannot end in 0."""
    if not isinstance(key, str) or not key.isascii() or not key.isalnum() or not key[0].isalpha():
        return False
    size = ord(key[0]) - ord("a") + 2 if key[0].islower() else ord("Z") - ord(key[0]) + 2
    return len(key) >= size and not (len(key) > size and key.endswith("0")) and key != "A" + "0" * 26


def _commit(before, elements):
    """Make a draft a valid scene by comparing it with what was loaded."""
    old = {element["id"]: element for element in before}

    def differs(element, *fields):
        was = old.get(element["id"])
        return was is None or any(element.get(name) != was.get(name) for name in fields)

    def newly_deleted():
        return {e["id"] for e in elements if e.get("isDeleted") and not old.get(e["id"], {}).get("isDeleted")}

    elements = [e for e in elements if e["id"] in old or not e["isDeleted"]]
    live = {element["id"]: element for element in _live(elements)}

    # Geometry follows: text sizes, then arrows, then the labels that sit on both.
    bound = [e for e in live.values() if e["type"] == "text" and e.get("containerId") in live]

    def reflow(on_arrows):
        for text in (e for e in live.values() if e["type"] == "text"):
            container = live.get(text.get("containerId"))
            if on_arrows != bool(container and container["type"] == "arrow"):
                continue
            if differs(text, "originalText", "fontSize", "fontFamily") or container and differs(container, "width"):
                if text["id"] in old and differs(text, "fontFamily"):
                    text["lineHeight"] = LINE_HEIGHTS.get(text["fontFamily"], 1.25)
                _layout(text, container)

    reflow(on_arrows=False)
    moved = {e["id"] for e in live.values()
             if "points" not in e and differs(e, "x", "y", "width", "height", "angle")}
    for arrow in (e for e in live.values() if e["type"] == "arrow"):
        ends = [live.get((arrow.get(key) or {}).get("elementId")) for key in BINDINGS]
        if moved.intersection(end["id"] for end in ends if end):
            _route(arrow, ends, moved, _keeps_elbow(arrow))
    reflow(on_arrows=True)  # an arrow label wraps to the routed arrow's width
    for text in bound:
        container = live[text["containerId"]]
        if (differs(text, "text", "width", "height", "textAlign", "verticalAlign")
                or differs(container, "x", "y", "width", "height", "angle", "points")):
            _seat(text, container)

    # Links go both ways. Only links made or broken here are touched.
    for element in live.values():
        if element["id"] not in old:
            for target in _links(element):
                kind = "text" if element["type"] == "text" else "arrow"
                live[target]["boundElements"] = [*(live[target].get("boundElements") or []),
                                                 {"id": element["id"], "type": kind}]
    gone = newly_deleted()
    for element in live.values():
        refs = element.get("boundElements") or []
        if any(ref["id"] in gone for ref in refs):
            element["boundElements"] = [ref for ref in refs if ref["id"] not in gone]
        # The renderer refuses a scene whose element names a deleted frame.
        if element.get("frameId") in gone:
            element["frameId"] = None

    if elements == before:
        return before

    for element, key in zip(elements, _order_keys([element.get("index") for element in elements])):
        element["index"] = key

    now = int(time.time() * 1000)
    result = []
    for element in elements:
        was = old.get(element["id"])
        if element == was:
            result.append(was)  # the loaded object, so it is written back exactly as read
            continue
        element.update(versionNonce=random.randrange(1, 2 ** 31), updated=now)
        if was:
            element["version"] = was.get("version", 0) + 1
        else:
            element.update(version=1, seed=random.randrange(1, 2 ** 31), isDeleted=False)
        result.append(element)
    return result


# Public functions

def new_document():
    return {"type": "excalidraw", "version": 2, "source": "excalidraw-skill", "elements": [],
            "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None}, "files": {}}


def apply(doc, ops, style="clean"):
    """(new document, results of the read operations). doc is not modified."""
    if not isinstance(ops, list):
        raise SceneError("the operations must be a JSON list")
    draft = _Draft(copy.deepcopy(doc["elements"]), style)
    results = []
    for number, op in enumerate(ops, 1):
        try:
            result = _run(draft, op)
        except SceneError as error:
            name = op.get("op") if isinstance(op, dict) else op
            raise SceneError(f"op {number} ({name}): {error}; nothing was written")
        if result is not None:
            results.append(result)
    return {**doc, "elements": _commit(doc["elements"], draft.elements)}, results


def check(doc):
    """Advisory warnings about what would look wrong."""
    live = {element["id"]: element for element in _live(doc["elements"])}
    labels = _labels(doc["elements"])
    boxes = {element_id: _bounds(element) for element_id, element in live.items()}
    shapes = [e for e in live.values() if e["type"] in SOLID]
    free = [e for e in live.values() if e["type"] == "text" and e.get("containerId") not in live]
    warnings = []

    for shape in shapes:
        text = labels.get(shape["id"])
        if not text or text.get("containerId") != shape["id"]:
            continue
        width, height = measure(text["text"], text["fontSize"], text["fontFamily"])
        room_width, room_height = _room(shape)
        if width > room_width + 2 or height > room_height + 2:
            share = SHAPES.get(shape["type"], SHAPES["rectangle"])[1]
            need = [math.ceil((size + 2 * TEXT_PADDING) / share) for size in (width, height)]
            warnings.append(
                f"label spills out of {_name(shape, labels)}: resize it to at least "
                f"{max(need[0], math.ceil(shape['width']))}x{max(need[1], math.ceil(shape['height']))} "
                f"or shorten the label")

    for a, b in itertools.combinations(shapes + free, 2):
        first, second = boxes[a["id"]], boxes[b["id"]]
        shared = _overlap(first, second)
        grouped = set(a.get("groupIds") or []) & set(b.get("groupIds") or [])
        # Containment is a backdrop and its member. Boxes that contain each other are stacked twins.
        if shared and not grouped and _contains(first, second) == _contains(second, first):
            warnings.append(
                f"{_name(a, labels)} and {_name(b, labels)} overlap by {shared[0]:.0f}x{shared[1]:.0f}: "
                f"move one {math.ceil(shared[0])} sideways or {math.ceil(shared[1])} up or down")

    texts = list(free)
    for arrow in (e for e in live.values() if e["type"] == "arrow"):
        points = _points(arrow)
        bound = {(arrow.get(key) or {}).get("elementId") for key in BINDINGS}
        ends = [boxes[end] for end in bound if end in live]
        ends += [(*point, *point) for point in (points[0], points[-1])]
        # A shape around either end, such as a zone, is meant to be crossed.
        behind = {e["id"] for e in shapes
                  if e["id"] not in bound and any(_contains(boxes[e["id"]], end) for end in ends)}
        for shape in shapes:
            if shape["id"] not in bound | behind and any(
                    _crosses(shape, a, b) for a, b in zip(points, points[1:])):
                warnings.append(
                    f"arrow {_name(arrow, labels)} runs through {_name(shape, labels)}: move that shape, or "
                    f"delete the arrow and add it with elbow or waypoints")
        text = labels.get(arrow["id"])
        if not text:
            continue
        drawn = dict(text)
        _seat(drawn, arrow)
        box = boxes[text["id"]] = _bounds(drawn)
        for other in shapes + texts:
            if other["id"] in behind and _contains(boxes[other["id"]], box):
                continue
            if _overlap(box, boxes[other["id"]]):
                owner = live.get(other.get("containerId"))
                what = f"the label of arrow {owner['id']}" if owner else _name(other, labels)
                warnings.append(
                    f"label of arrow {_name(arrow, labels)} overlaps {what}: move the shapes further apart "
                    f"or shorten the label")
        texts.append(text)
    return warnings


def describe(doc):
    """One line per live element, with captions on their owners' lines."""
    live = _live(doc["elements"])
    if not live:
        return "empty scene"
    labels = _labels(doc["elements"])
    captions = {text["id"] for text in labels.values()}
    left, top, right, bottom = _union(live)
    counts = Counter("zone" if _is_zone(e) else e["type"] for e in live if e["id"] not in captions)
    # A free text laid over a shape is not bound to it, so moving the shape would leave it behind.
    shapes = sorted((e for e in live if e["type"] in SHAPES and not _is_zone(e)),
                    key=lambda e: e["width"] * e["height"])
    lines = [f"bounds {left:.0f},{top:.0f} size {right - left:.0f}x{bottom - top:.0f}; "
             + ", ".join(f"{count} {kind}" for kind, count in sorted(counts.items()))]
    for element in live:
        kind = "zone" if _is_zone(element) else element["type"]
        title = _title(element, labels)
        quoted = f' "{title}"' if title else ""
        if element["id"] in captions:
            continue
        if element["type"] != "arrow":
            line = (f"{kind} {element['id']}{quoted} at {element['x']:.0f},{element['y']:.0f} "
                    f"size {element['width']:.0f}x{element['height']:.0f}")
            if element["type"] == "text" and not element.get("containerId"):
                under = [s["id"] for s in shapes if _contains(_bounds(s), _bounds(element))]
                line += f" on {under[0]}" if under else ""
            lines.append(line)
        else:
            points = _points(element)
            start, end = ((element.get(key) or {}).get("elementId") or f"({point[0]:.0f},{point[1]:.0f})"
                          for key, point in zip(BINDINGS, (points[0], points[-1])))
            lines.append(f"arrow {element['id']} {start} -> {end}{quoted}")
    return "\n".join(lines)


def load(path):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SceneError(f"cannot read {path}: {error}")
    if not isinstance(doc, dict) or not isinstance(doc.get("elements"), list):
        raise SceneError(f"{path} is not an Excalidraw file")
    return doc


def save(path, doc):
    """Replace the file in one step, so a failure never leaves half a board."""
    partial = Path(f"{path}.partial")
    partial.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(partial, path)


def render(path, out=None):
    out = str(Path(out or Path(path).with_suffix(".png")).resolve())
    command = ["npx", "-y", RENDERER, "render", str(path), "--out", out, "--scale", "2"]
    try:
        run = subprocess.run(command, capture_output=True, text=True, timeout=180)
    except FileNotFoundError:
        raise SceneError("render needs npx; install Node.js")
    except subprocess.TimeoutExpired:
        raise SceneError("render timed out after 180 seconds")
    if run.returncode:
        lines = run.stderr.strip().splitlines() or ["no output"]
        # The renderer prints its error first and its usage after it.
        raise SceneError("render failed: " + next((line for line in lines if "error" in line.lower()), lines[-1]))
    return out


def _apply_file(path, ops_path, style):
    try:
        ops = json.loads(Path(ops_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SceneError(f"cannot read {ops_path}: {error}")
    exists = Path(path).exists()
    doc = load(path) if exists else new_document()
    changed, results = apply(doc, ops, style)
    for result in results:
        print(json.dumps(result, ensure_ascii=False))
    if exists and changed == doc:
        print(f"{path}: unchanged")
        return
    save(path, changed)
    old = {element["id"]: element for element in doc["elements"]}
    touched = [e for e in changed["elements"] if e["id"] in old and e != old[e["id"]]]
    deleted = sum(bool(e.get("isDeleted") and not old[e["id"]].get("isDeleted")) for e in touched)
    added = len(changed["elements"]) - len(old)
    print(f"{path}: {added} added, {len(touched) - deleted} changed, {deleted} deleted")
    for warning in check(changed):
        print(f"warning: {warning}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="scene.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("apply", "describe", "check", "render"):
        command = commands.add_parser(name)
        command.add_argument("file")
        if name == "apply":
            command.add_argument("ops", help="JSON list of operations; scene.py --help lists them")
            command.add_argument("--style", choices=STYLES, default="clean", help="look of new elements")
        if name == "render":
            command.add_argument("--out", help="PNG path; defaults to the file name with .png")
    args = parser.parse_args(argv)
    try:
        if args.command == "apply":
            _apply_file(args.file, args.ops, args.style)
        elif args.command == "describe":
            print(describe(load(args.file)))
        elif args.command == "check":
            print("\n".join(check(load(args.file))) or "no warnings")
        else:
            load(args.file)
            print(render(args.file, args.out))
    except (SceneError, OSError) as error:
        print(f"scene.py: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
