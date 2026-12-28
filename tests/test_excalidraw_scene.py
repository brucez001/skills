import json
import math
import runpy
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/excalidraw/scripts/scene.py"
scene = runpy.run_path(str(SCRIPT))
apply, check, describe, measure, wrap = (scene[n] for n in ("apply", "check", "describe", "measure", "wrap"))
new_document, SceneError, main = scene["new_document"], scene["SceneError"], scene["main"]

# As Excalidraw writes a rectangle someone drew by hand.
HAND_DRAWN = """    {
      "id": "Hq2mVd0pXe7LrTz4KsWbn",
      "type": "rectangle",
      "x": -412.3371826171875,
      "y": 268.1940002441406,
      "width": 241.50390625000006,
      "height": 84.27734374999997,
      "angle": 0,
      "strokeColor": "#000000",
      "backgroundColor": "transparent",
      "fillStyle": "hachure",
      "strokeWidth": 1,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "index": "a0",
      "roundness": {
        "type": 3
      },
      "seed": 804417295,
      "version": 31,
      "versionNonce": 1293380146,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1765843201117,
      "link": null,
      "locked": false,
      "customData": {
        "note": "钱包 — kept",
        "drift": 1.1368683772161603e-13
      }
    }"""


def box(element_id, x, y, label="", **fields):
    return {"op": "box", "id": element_id, "x": x, "y": y, "label": label, **fields}


def arrow(element_id, start, end, **fields):
    return {"op": "arrow", "id": element_id, "from": start, "to": end, **fields}


def build(*ops, doc=None):
    return apply(doc or new_document(), list(ops))[0]


def get(doc, element_id):
    return next(e for e in doc["elements"] if e["id"] == element_id)


def label_of(doc, owner):
    return next(e for e in doc["elements"] if e.get("containerId") == owner and not e["isDeleted"])


def versions(doc):
    return {e["id"]: e["version"] for e in doc["elements"]}


def ends(doc, element_id):
    element = get(doc, element_id)
    return [(element["x"] + x, element["y"] + y) for x, y in (element["points"][0], element["points"][-1])]


def keys(doc):
    return [e["index"] for e in doc["elements"]]


def two_boxes():
    return build(box("a", 0, 0, "A"), box("b", 400, 0, "B"), arrow("ab", "a", "b", label="go"))


class NewElementTest(unittest.TestCase):
    def test_new_elements_are_complete_and_first_version(self):
        base = set(json.loads(HAND_DRAWN)) - {"customData"}
        for element in two_boxes()["elements"]:
            with self.subTest(element=element["type"]):
                self.assertLessEqual(base, set(element))
                self.assertEqual((element["version"], element["isDeleted"]), (1, False))
                self.assertGreater(element["seed"], 0)
                self.assertGreater(element["versionNonce"], 0)
                self.assertGreater(element["updated"], 1_600_000_000_000)

    def test_an_id_is_never_reused_even_after_deletion(self):
        doc = build({"op": "delete", "id": "a"}, doc=two_boxes())
        with self.assertRaisesRegex(SceneError, "already used"):
            build(box("a", 0, 0), doc=doc)


class VersionTest(unittest.TestCase):
    def test_a_change_bumps_only_what_changed(self):
        doc = build(box("c", 0, 300, "C"), doc=two_boxes())
        nonce = get(doc, "c")["versionNonce"]
        changed = build({"op": "set", "id": "c", "strokeColor": "#e03131"}, doc=doc)
        self.assertEqual(versions(changed), {**versions(doc), "c": 2})
        self.assertNotEqual(get(changed, "c")["versionNonce"], nonce)

    def test_an_operation_that_changes_nothing_bumps_nothing(self):
        doc = two_boxes()
        same = build(
            {"op": "move", "id": "a"}, {"op": "relabel", "id": "a", "label": "A"},
            {"op": "place", "id": "b", "x": 400, "y": 0}, {"op": "resize", "id": "b", "width": 160},
            {"op": "set", "id": "a", "strokeColor": get(doc, "a")["strokeColor"]}, doc=doc)
        self.assertEqual(same, doc)

    def test_the_input_document_is_not_modified(self):
        doc = two_boxes()
        before = json.dumps(doc)
        build({"op": "delete", "id": "a"}, doc=doc)
        self.assertEqual(json.dumps(doc), before)


class DeletionTest(unittest.TestCase):
    def test_deleting_a_shape_takes_its_label_and_arrows_as_tombstones(self):
        doc = two_boxes()
        label, arrow_label = label_of(doc, "a")["id"], label_of(doc, "ab")["id"]
        deleted = build({"op": "delete", "id": "a"}, doc=doc)
        self.assertEqual(len(deleted["elements"]), len(doc["elements"]))
        for element_id in ("a", label, "ab", arrow_label):
            self.assertTrue(get(deleted, element_id)["isDeleted"], element_id)
            self.assertEqual(get(deleted, element_id)["version"], 2)
        self.assertEqual([r["type"] for r in get(deleted, "b")["boundElements"]], ["text"])

    def test_an_element_added_and_deleted_in_one_list_leaves_no_trace(self):
        doc = two_boxes()
        same = build(box("c", 0, 300, "C"), arrow("ac", "a", "c"), {"op": "delete", "id": "c"}, doc=doc)
        self.assertEqual(same, doc)

    def test_deleting_a_zone_spares_other_text_in_its_group(self):
        doc = build(box("a", 0, 0), {"op": "zone", "id": "z", "around": ["a"], "label": "Zone"},
                    {"op": "text", "id": "note", "text": "Keep", "x": 400, "y": 0})
        caption = doc["elements"][1]
        get(doc, "note")["groupIds"] = get(doc, "z")["groupIds"]
        deleted = build({"op": "delete", "id": "z"}, doc=doc)
        self.assertEqual(get(deleted, "note"), get(doc, "note"))
        self.assertTrue(get(deleted, caption["id"])["isDeleted"])

    def test_a_later_read_in_the_same_list_does_not_see_what_a_delete_took(self):
        _, results = apply(two_boxes(), [{"op": "delete", "id": "b"}, {"op": "find", "label": "go"}])
        self.assertEqual(results, [[]])


class LinkTest(unittest.TestCase):
    def test_a_frame_cannot_be_moved_and_deleting_it_releases_its_children(self):
        doc = two_boxes()
        doc["elements"].append({**get(doc, "a"), "id": "f", "type": "frame", "boundElements": []})
        get(doc, "b")["frameId"] = "f"
        for op in ({"op": "move", "id": "f", "dx": 9}, {"op": "resize", "id": "f", "width": 9}):
            with self.assertRaisesRegex(SceneError, "frame"):
                build(op, doc=doc)
        self.assertIsNone(get(build({"op": "delete", "id": "f"}, doc=doc), "b")["frameId"])

    def test_labels_and_arrows_point_both_ways(self):
        doc = two_boxes()
        link = get(doc, "ab")
        self.assertEqual((link["startBinding"]["elementId"], link["endBinding"]["elementId"]), ("a", "b"))
        self.assertEqual(link["startBinding"], {"elementId": "a", "focus": 0, "gap": 6})
        for owner in ("a", "b"):
            self.assertIn({"id": "ab", "type": "arrow"}, get(doc, owner)["boundElements"])
        for owner in ("a", "b", "ab"):
            self.assertIn({"id": label_of(doc, owner)["id"], "type": "text"}, get(doc, owner)["boundElements"])

    def test_a_label_added_later_is_linked_and_stacked_on_its_shape(self):
        doc = build(box("a", 0, 0), box("b", 400, 0), doc=new_document())
        labelled = build({"op": "relabel", "id": "a", "label": "Later"}, doc=doc)
        text = label_of(labelled, "a")
        self.assertEqual(get(labelled, "a")["boundElements"], [{"id": text["id"], "type": "text"}])
        self.assertEqual([e["id"] for e in labelled["elements"]], ["a", text["id"], "b"])
        removed = build({"op": "relabel", "id": "a", "label": ""}, doc=labelled)
        self.assertTrue(get(removed, text["id"])["isDeleted"])
        self.assertEqual(get(removed, "a")["boundElements"], [])


class OrderKeyTest(unittest.TestCase):
    def test_keys_ascend_and_roll_over_to_longer_integers(self):
        doc = build(*[box(f"b{i}", i * 200, 0) for i in range(62 + 62 * 62 + 1)])
        self.assertEqual(keys(doc)[:2] + keys(doc)[61:64], ["a0", "a1", "az", "b00", "b01"])
        self.assertEqual(keys(doc)[-2:], ["bzz", "c000"])
        self.assertEqual(keys(doc), sorted(keys(doc)))

    def test_appending_leaves_existing_keys_and_versions_alone(self):
        doc = two_boxes()
        more = build(box("c", 0, 300), doc=doc)
        self.assertEqual(more["elements"][:-1], doc["elements"])

    def test_only_the_element_without_a_usable_key_gets_one(self):
        for broken in (None, "a0", "zz", "a10"):
            with self.subTest(key=broken):
                doc = two_boxes()
                doc["elements"][1]["index"] = broken
                fixed = build({"op": "set", "id": "b", "opacity": 50}, doc=doc)
                self.assertEqual(keys(fixed), sorted(set(keys(fixed))))
                self.assertTrue(all(map(scene["_is_order_key"], keys(fixed))))
                rekeyed = [new for old, new in zip(doc["elements"], fixed["elements"]) if old["index"] != new["index"]]
                self.assertEqual([e["version"] for e in rekeyed], [2])
                self.assertEqual(sum(e["version"] == 2 for e in fixed["elements"]), 2)

    def test_adding_to_a_board_someone_restacked_bumps_nothing_that_was_there(self):
        doc = two_boxes()
        doc["elements"][2]["index"] = "a1V"  # as the editor keys an element sent backward
        more = build(box("c", 0, 300), {"op": "zone", "id": "z", "around": ["b"]}, doc=doc)
        self.assertEqual([e for e in more["elements"] if e["id"] in versions(doc)], doc["elements"])
        self.assertEqual(keys(more), sorted(set(keys(more))))

    def test_stacking_behind_the_same_element_many_times_keeps_keys_valid(self):
        doc = two_boxes()
        for n in range(70):
            doc = build({"op": "zone", "id": f"z{n}", "around": ["a"]}, doc=doc)
        self.assertEqual(keys(doc), sorted(set(keys(doc))))
        self.assertTrue(all(map(scene["_is_order_key"], keys(doc))))
        self.assertEqual(get(doc, "a")["version"], 1)

    def test_a_zone_goes_behind_its_members_and_keys_follow(self):
        doc = build({"op": "zone", "id": "z", "label": "Zone", "around": ["a", "b"]}, doc=two_boxes())
        self.assertEqual(doc["elements"][0]["id"], "z")
        self.assertEqual(keys(doc), sorted(set(keys(doc))))
        zone, caption = get(doc, "z"), doc["elements"][1]
        self.assertEqual(zone["groupIds"], caption["groupIds"])
        for member in ("a", "b"):
            self.assertLess(zone["x"], get(doc, member)["x"])
            self.assertLess(caption["y"] + caption["height"], get(doc, member)["y"])


class GeometryTest(unittest.TestCase):
    def test_arrow_ends_stop_at_each_outline(self):
        for shape, norm in (("rectangle", lambda u, v: max(u, v)), ("ellipse", math.hypot),
                            ("diamond", lambda u, v: u + v)):
            with self.subTest(shape=shape):
                doc = build(box("a", 0, 0, shape=shape), box("b", 400, 300, shape=shape), arrow("ab", "a", "b"))
                x, y = ends(doc, "ab")[0]
                gap_x, gap_y = 6 * 0.8, 6 * 0.6  # the line between the centres runs 4 across, 3 down
                self.assertAlmostEqual(norm((x - gap_x - 80) / 80, (y - gap_y - 35) / 35), 1, places=2)

    def test_moving_a_shape_carries_its_label_and_re_aims_its_arrows(self):
        moved = build({"op": "move", "id": "b", "dy": 300}, doc=two_boxes())
        shape, text = get(moved, "b"), label_of(moved, "b")
        self.assertAlmostEqual(text["x"] + text["width"] / 2, shape["x"] + 80)
        self.assertAlmostEqual(text["y"] + text["height"] / 2, shape["y"] + 35)
        start, end = ends(moved, "ab")
        self.assertGreater(start[1], 35)
        self.assertLess(end[1], shape["y"])
        link, caption = get(moved, "ab"), label_of(moved, "ab")
        self.assertAlmostEqual(caption["x"] + caption["width"] / 2, (start[0] + end[0]) / 2, places=1)
        self.assertEqual(link["version"], 2)
        self.assertEqual(get(moved, "a")["version"], 1)

    def test_a_hand_set_focus_keeps_the_far_end_where_it_was_put(self):
        doc = two_boxes()
        link = get(doc, "ab")
        link["startBinding"]["focus"] = -0.5
        link["x"], link["y"], link["points"] = 166, 10, [[0, 0], [228, 0]]
        moved = build({"op": "move", "id": "b", "dy": 100}, doc=doc)
        self.assertEqual(ends(moved, "ab")[0], (166, 10))
        self.assertEqual(get(moved, "ab")["startBinding"]["focus"], -0.5)
        self.assertGreater(ends(moved, "ab")[1][1], 60)

    def test_waypoints_stay_put_and_only_the_near_end_moves(self):
        doc = build(arrow("w", "a", "b", waypoints=[[80, 200], [480, 200]]), doc=two_boxes())
        moved = build({"op": "move", "id": "b", "dx": 100}, doc=doc)
        self.assertEqual(ends(moved, "w")[0], ends(doc, "w")[0])
        self.assertNotEqual(ends(moved, "w")[1], ends(doc, "w")[1])
        absolute = [(get(moved, "w")["x"] + x, get(moved, "w")["y"] + y) for x, y in get(moved, "w")["points"]]
        self.assertEqual(absolute[1:3], [(80, 200), (480, 200)])

    def test_an_end_someone_placed_is_re_aimed_when_the_arrow_would_cross_its_own_shape(self):
        doc = two_boxes()
        get(doc, "ab")["endBinding"]["focus"] = 0.4  # as the editor records an end dragged off centre
        nudged = build({"op": "move", "id": "a", "dy": 20}, doc=doc)
        self.assertEqual(ends(nudged, "ab")[1], ends(doc, "ab")[1])
        swapped = build({"op": "move", "id": "a", "dx": 800}, doc=doc)
        b = get(swapped, "b")
        self.assertGreater(ends(swapped, "ab")[1][0], b["x"] + b["width"])

    def test_moving_a_native_elbow_endpoint_refuses_to_discard_manual_routing(self):
        doc = two_boxes()
        link = get(doc, "ab")
        link["elbowed"] = True
        link["startBinding"]["fixedPoint"] = [1, 0.5]
        link["endBinding"]["fixedPoint"] = [0, 0.5]
        with self.assertRaisesRegex(SceneError, "ab.*editor"):
            build({"op": "move", "id": "b", "dy": 90}, doc=doc)

    def test_an_elbow_arrow_stays_square_after_a_move(self):
        doc = build(box("a", 0, 0), box("b", 400, 200), arrow("e", "a", "b", elbow=True))
        for moved in (doc, build({"op": "move", "id": "b", "dy": 90}, doc=doc)):
            link = get(moved, "e")
            self.assertEqual((len(link["points"]), link["elbowed"], link["roundness"]), (4, False, None))
            for (ax, ay), (bx, by) in zip(link["points"], link["points"][1:]):
                self.assertTrue(ax == bx or ay == by)

    def test_an_arrow_label_sits_where_excalidraw_draws_it(self):
        doc = build(arrow("w", "a", "b", label="mid", waypoints=[[80, 300]]), doc=two_boxes())
        text = label_of(doc, "w")
        self.assertAlmostEqual(text["x"] + text["width"] / 2, 80)
        self.assertAlmostEqual(text["y"] + text["height"] / 2, 300)

    def test_shapes_grow_for_their_label_and_never_shrink(self):
        long = "Session reservation service with token refresh"
        doc = build(box("a", 0, 0, "A"))
        grown = build({"op": "relabel", "id": "a", "label": long}, doc=doc)
        shape, text = get(grown, "a"), label_of(grown, "a")
        self.assertEqual(shape["width"], 160)
        self.assertGreater(shape["height"], 70)
        self.assertLess(shape["y"], 0)
        self.assertEqual(text["originalText"], long)
        self.assertIn("\n", text["text"])
        self.assertLessEqual(text["width"], shape["width"] - 10)
        short = build({"op": "relabel", "id": "a", "label": "A"}, doc=grown)
        self.assertEqual(get(short, "a")["height"], shape["height"])

    def test_an_unbreakable_label_widens_a_new_shape(self):
        doc = build(box("d", 0, 0, "Supercalifragilisticexpialidocious", shape="diamond"))
        self.assertLessEqual(label_of(doc, "d")["width"], get(doc, "d")["width"] / 2 - 10)

    def test_relative_placement_centres_on_the_other_element(self):
        doc = build(box("a", 0, 0), {"op": "box", "id": "r", "right_of": "a", "gap": 40},
                    {"op": "box", "id": "u", "above": "a", "height": 50},
                    {"op": "text", "id": "t", "text": "note", "below": "a", "gap": 10})
        self.assertEqual((get(doc, "r")["x"], get(doc, "r")["y"]), (200, 0))
        self.assertEqual((get(doc, "u")["x"], get(doc, "u")["y"]), (0, -150))
        note = get(doc, "t")
        self.assertEqual((note["x"] + note["width"] / 2, note["y"]), (80, 80))


class TextTest(unittest.TestCase):
    def test_widths_come_from_the_font(self):
        self.assertAlmostEqual(measure("A", 2048, 2)[0], 1366)
        self.assertAlmostEqual(measure("iiii", 20, 3)[0], measure("WWWW", 20, 3)[0])
        self.assertLess(measure("iiii", 20, 2)[0], measure("WWWW", 20, 2)[0])
        self.assertEqual(measure("钱包", 20, 2)[0], 40)

    def test_height_is_lines_times_size_times_line_height(self):
        for family, line_height in ((2, 1.15), (3, 1.2), (5, 1.25)):
            self.assertAlmostEqual(measure("a\nb", 20, family)[1], 2 * 20 * line_height)

    def test_wraps_on_words_and_between_wide_characters(self):
        text = "one two three four five"
        lines = wrap(text, 80, 18, 2).split("\n")
        self.assertEqual(" ".join(lines), text)
        self.assertTrue(all(measure(line, 18, 2)[0] <= 80 for line in lines))
        self.assertEqual(wrap("钱包服务钱包", 72, 18, 2), "钱包服务\n钱包")

    def test_an_arrow_label_wraps_to_its_arrows_width(self):
        long = "reserve the funds then confirm the quoted price"
        for x, limit in ((0, 154), (900, 0.7 * 740)):
            with self.subTest(x=x):
                end = box("b", x, 400) if x == 0 else box("b", x, 0)
                doc = build(box("a", 0, 0), end, arrow("ab", "a", "b", label=long))
                text = label_of(doc, "ab")
                self.assertLessEqual(text["width"], limit + 1)
                self.assertGreater(text["width"], limit / 2)

    def test_code_and_sketch_pick_their_fonts(self):
        doc = apply(new_document(), [box("a", 0, 0, "A"), {"op": "text", "id": "t", "text": "x", "x": 0, "y": 99,
                                                          "code": True}], style="sketch")[0]
        self.assertEqual(label_of(doc, "a")["fontFamily"], 5)
        self.assertEqual(get(doc, "a")["roughness"], 1)
        self.assertEqual((get(doc, "t")["fontFamily"], get(doc, "t")["lineHeight"]), (3, 1.2))


class CheckTest(unittest.TestCase):
    def warnings(self, *ops):
        return check(build(*ops))

    def test_a_label_spilling_out_of_its_box(self):
        fits = box("a", 0, 0, "Trade service")
        self.assertEqual(self.warnings(fits), [])
        [warning] = self.warnings(fits, {"op": "resize", "id": "a", "width": 60})
        self.assertIn('a "Trade service"', warning)

    def test_overlapping_shapes_and_texts(self):
        [warning] = self.warnings(box("a", 0, 0, "A"), box("b", 100, 30, "B"))
        self.assertTrue('a "A"' in warning and 'b "B"' in warning)
        self.assertEqual(len(self.warnings(box("a", 0, 0), {"op": "text", "text": "hello", "x": 140, "y": 20})), 1)
        self.assertEqual(len(self.warnings(box("a", 0, 0), box("twin", 0, 0))), 1)

    def test_containment_groups_and_slack_are_not_overlaps(self):
        inside = box("in", 20, 20, width=50, height=30)
        self.assertEqual(self.warnings(box("out", 0, 0), inside), [])
        self.assertEqual(self.warnings(box("a", 0, 0), box("b", 157, 0)), [])
        self.assertEqual(self.warnings(
            box("a", 0, 0), box("b", 100, 30),
            {"op": "set", "id": "a", "groupIds": ["g"]}, {"op": "set", "id": "b", "groupIds": ["g"]}), [])
        self.assertEqual(self.warnings(
            box("a", 0, 0, "A"), box("b", 300, 0, "B"), {"op": "zone", "label": "Both", "around": ["a", "b"]}), [])

    def test_an_arrow_through_an_unrelated_box(self):
        row = [box("a", 0, 0), box("mid", 300, 0, "Mid"), box("b", 600, 0)]
        [warning] = self.warnings(*row, arrow("ab", "a", "b"))
        self.assertIn('mid "Mid"', warning)
        self.assertEqual(self.warnings(*row, arrow("ab", "a", "b", waypoints=[[380, -80]])), [])

    def test_crossing_follows_the_rotated_outline(self):
        doc = build(box("a", 0, 0), box("b", 600, 0), box("mid", 250, 70, width=200, height=20),
                    arrow("ab", "a", "b"))
        self.assertEqual(check(doc), [])
        get(doc, "mid")["angle"] = math.pi / 2
        [warning] = check(doc)
        self.assertIn("runs through mid", warning)

    def test_a_zone_around_an_end_may_be_crossed(self):
        ops = [box("a", 0, 0), box("b", 600, 0), {"op": "zone", "around": ["b"]}, arrow("ab", "a", "b")]
        self.assertEqual(self.warnings(*ops), [])

    def test_an_arrow_label_over_a_shape_or_another_label(self):
        tight = self.warnings(box("a", 0, 0), box("b", 200, 0), arrow("ab", "a", "b", label="a long arrow label"))
        self.assertEqual(len(tight), 2)
        crossed = self.warnings(
            box("a", 0, 0), box("b", 600, 400), box("c", 600, 0), box("d", 0, 400),
            arrow("ab", "a", "b", label="one"), arrow("cd", "c", "d", label="two"))
        self.assertEqual(len(crossed), 1)
        self.assertEqual(self.warnings(
            box("a", 0, 0), box("b", 600, 0), arrow("ab", "a", "b", label="fine")), [])

    def test_tombstones_are_ignored(self):
        doc = build(box("a", 0, 0, "Gone"), box("b", 100, 30, "Stays"), {"op": "delete", "id": "b"},
                    doc=build(box("c", 0, 300)))
        deleted = build({"op": "delete", "id": "a"}, doc=doc)
        self.assertEqual(check(deleted), [])
        self.assertNotIn("Gone", describe(deleted))


class ReadTest(unittest.TestCase):
    def test_find_get_and_bbox_answer_without_changing_the_scene(self):
        doc = build({"op": "zone", "id": "z", "label": "Money zone", "around": ["a"]}, doc=two_boxes())
        same, results = apply(doc, [{"op": "find", "label": "money"}, {"op": "get", "id": "a"},
                                    {"op": "bbox", "ids": ["a", "b"]}])
        self.assertEqual(same, doc)
        self.assertEqual(results, [["z"], get(doc, "a"), {"x": 0, "y": 0, "width": 560, "height": 70}])

    def test_describe_names_elements_and_where_loose_text_sits(self):
        doc = build({"op": "text", "id": "t", "text": "over", "x": 10, "y": 10}, doc=two_boxes())
        summary = describe(doc).splitlines()
        self.assertIn('rectangle a "A" at 0,0 size 160x70', summary)
        self.assertIn('arrow ab a -> b "go"', summary)
        self.assertRegex(summary[-1], r'^text t "over" at 10,10 .* on a$')
        self.assertEqual(len(summary), 5)


class FileTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "board.excalidraw"
        self.ops = Path(folder.name) / "ops.json"

    def run_cli(self, *args):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = main([str(arg) for arg in args])
        return status, out.getvalue(), err.getvalue()

    def apply_file(self, *ops):
        self.ops.write_text(json.dumps(list(ops)))
        return self.run_cli("apply", self.path, self.ops)

    def write_board(self, *extra):
        blocks = ",\n".join([HAND_DRAWN, *extra])
        self.path.write_text(
            '{\n  "type": "excalidraw",\n  "version": 2,\n  "source": "https://excalidraw.com",\n'
            f'  "elements": [\n{blocks}\n  ],\n  "appState": {{\n    "gridSize": null\n  }},\n  "files": {{}},\n'
            '  "draw": {\n    "revision": 7\n  }\n}\n', encoding="utf-8")

    def test_an_untouched_hand_drawn_element_is_written_back_byte_for_byte(self):
        self.write_board()
        status, _, _ = self.apply_file(box("new", 0, 0, "New"))
        self.assertEqual(status, 0)
        written = self.path.read_text(encoding="utf-8")
        self.assertIn(HAND_DRAWN, written)
        self.assertEqual(json.loads(written)["draw"], {"revision": 7})

    def test_unknown_elements_and_keys_pass_through(self):
        stranger = {**json.loads(HAND_DRAWN), "id": "s", "type": "hologram", "index": "a1",
                    "projector": {"beams": [1, 2]}}
        self.write_board(json.dumps(stranger))
        self.assertEqual(self.apply_file(box("new", 0, 0))[0], 0)
        self.assertEqual(get(json.loads(self.path.read_text()), "s"), stranger)
        self.assertIn("hologram s at", self.run_cli("describe", self.path)[1])
        self.assertEqual(self.run_cli("check", self.path)[0], 0)

    def test_apply_creates_the_file_and_reports_warnings(self):
        status, out, _ = self.apply_file(box("a", 0, 0), box("b", 100, 30))
        self.assertEqual(status, 0)
        self.assertIn("2 added", out)
        self.assertIn("warning:", out)

    def test_one_bad_operation_writes_nothing_and_is_named(self):
        bad = [
            {"op": "move", "id": "nope", "dx": 1},
            {"op": "teleport"},
            {"op": "move", "id": "a", "dz": 1},
            {"op": "move", "id": "a", "dx": "40"},
            {"op": "set", "id": "a", "version": 9},
            {"op": "set", "id": "a", "tone": "red"},
            {"op": "set", "id": "a", "customData": "zone"},
            {"op": "set", "id": "a", "frameId": "gone"},
            {"op": "box", "x": 0},
            {"op": "box", "right_of": "a", "x": 0},
            {"op": "box", "x": 0, "y": 0, "tone": "mauve"},
            {"op": "text", "text": " ", "x": 0, "y": 0},
            {"op": "arrow", "from": "a", "to": "a"},
        ]
        for op in bad:
            with self.subTest(op=op):
                status, _, err = self.apply_file(box("a", 0, 0), op)
                self.assertEqual(status, 1)
                self.assertIn(f"op 2 ({op['op']})", err)
                self.assertFalse(self.path.exists())

    def test_a_read_only_list_does_not_rewrite_the_file(self):
        self.write_board()
        before = self.path.read_bytes()
        status, out, _ = self.apply_file({"op": "find", "label": "x"})
        self.assertEqual((status, self.path.read_bytes()), (0, before))
        self.assertIn("unchanged", out)

    def test_an_unreadable_file_exits_one(self):
        self.path.write_text("not json")
        for command in ("check", "describe", "render"):
            with self.subTest(command=command):
                self.assertEqual(self.run_cli(command, self.path)[0], 1)

    def test_render_runs_the_pinned_exporter_and_reports_failure(self):
        self.write_board()
        with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, "", "")) as run:
            status, out, _ = self.run_cli("render", self.path)
        png = str(self.path.with_suffix(".png").resolve())
        self.assertEqual((status, out.strip()), (0, png))
        self.assertEqual(run.call_args.args[0],
                         ["npx", "-y", "mcp-excalidraw-server@2.2.0", "render", str(self.path), "--out", png,
                          "--scale", "2"])
        for failure, said in (({"side_effect": FileNotFoundError()}, "needs npx"),
                              ({"return_value": subprocess.CompletedProcess([], 1, "", "Error: boom\nUsage: x")},
                               "boom")):
            with patch("subprocess.run", **failure):
                status, _, err = self.run_cli("render", self.path)
            self.assertEqual((status, len(err.splitlines())), (1, 1))
            self.assertIn(said, err)


class HelpTest(unittest.TestCase):
    def test_help_lists_every_operation_with_its_fields(self):
        lines = scene["__doc__"].split("Operations ([ ] is optional):\n\n", 1)[1].split("\n\n", 1)[0].splitlines()
        documented = {line.split()[0]: line.replace("[", " ").replace("]", " ").split()[1:] for line in lines}
        self.assertEqual(list(documented), list(scene["OPS"]))
        placement = set(scene["AT"].split())
        for name, (_, required, optional) in scene["OPS"].items():
            fields = set(required.split()) | set((optional or "").split()) - placement
            with self.subTest(op=name):
                self.assertLessEqual(fields, set(documented[name]))
                self.assertEqual("at" in documented[name], "right_of" in (optional or ""))


if __name__ == "__main__":
    unittest.main()
