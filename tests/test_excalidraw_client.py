import copy
import json
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


SCRIPT = Path(__file__).resolve().parents[1] / "skills/excalidraw/scripts/draw.py"
TOKEN = "fake-service-token-3f9c1a7e5b"
NOW = "2026-12-28T00:00:00Z"


def element(name):
    return {"id": name, "type": "rectangle", "version": 1, "isDeleted": False}


def valid_scene(scene):
    return (scene.get("type") == "excalidraw" and scene.get("version") == 2
            and isinstance(scene.get("elements"), list)
            and isinstance(scene.get("appState"), dict) and isinstance(scene.get("files"), dict))


class FakeDraw(ThreadingHTTPServer):
    """The contract, with the deployed Site's status codes and request checks."""

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d" % self.server_port
        self.boards, self.checkpoints, self.requests = {}, {}, []
        self.canned = {}

    def create(self, body):
        scene = body.get("scene", {"type": "excalidraw", "version": 2, "elements": [], "appState": {}, "files": {}})
        if not valid_scene(scene):
            return 400, {"error": "Invalid scene"}
        ident = str(uuid.uuid4())
        board = {"title": body["title"], "project": body["project"], "state": body.get("state", "draft"),
                 "id": ident, "revision": 1, "created_at": NOW, "updated_at": NOW,
                 "url": "https://draw.example/b/" + ident}
        self.boards[ident] = {**board, "scene": scene}
        self.checkpoints[ident] = [{"revision": 1, "actor": "agent", "summary": "", "created_at": NOW}]
        return 201, board

    def write(self, board, scene, summary=""):
        board["revision"] += 1
        board["scene"] = scene
        self.checkpoints[board["id"]].append(
            {"revision": board["revision"], "actor": "agent", "summary": summary, "created_at": NOW})
        return 200, {"revision": board["revision"]}

    def edit_by_hand(self, ident, added):
        scene = copy.deepcopy(self.boards[ident]["scene"])
        scene["elements"].append(added)
        self.write(self.boards[ident], scene)

    def route(self, method, target, body):
        url = urlsplit(target)
        parts = url.path.split("/")[3:]
        if parts == ["health"]:
            return 200, {"service": "draw", "api": 1}
        if parts == ["boards"]:
            if method == "POST":
                return self.create(body)
            query = {key: values[0] for key, values in parse_qs(url.query).items()}
            found = [{key: value for key, value in board.items() if key != "scene"}
                     for board in self.boards.values()
                     if not board.get("trashed_at")
                     and query.get("project", board["project"]) == board["project"]
                     and query.get("state", board["state"]) == board["state"]
                     and query.get("q", "") in board["title"]]
            return 200, {"boards": found[:int(query.get("limit", 50))]}
        board, action = self.boards.get(parts[1]), parts[2:]
        if not board:
            return 404, {"error": "Board not found"}
        if method == "GET" and not action:
            return 200, board
        if method == "PUT" and action == ["scene"]:
            if board.get("trashed_at"):
                return 409, {"error": "Restore the board from Trash first", "current_revision": board["revision"]}
            if not valid_scene(body["scene"]):
                return 400, {"error": "Invalid scene"}
            if body["base_revision"] != board["revision"]:
                return 409, {"current_revision": board["revision"]}
            if body["scene"] == board["scene"]:
                return 200, {"revision": board["revision"], "unchanged": True}
            return self.write(board, body["scene"], body.get("summary", ""))
        if method == "PATCH" and not action:
            board.update(body, revision=board["revision"] + 1)
            return 200, {key: value for key, value in board.items() if key != "scene"}
        if method == "DELETE" and not action:
            board.update(trashed_at=NOW, revision=board["revision"] + 1)
            return 200, {key: value for key, value in board.items() if key != "scene"}
        if method == "GET" and action == ["revisions"]:
            return 200, {"revisions": self.checkpoints[board["id"]]}
        if method == "POST" and action == ["restore"]:
            return self.write(board, board["scene"], "restored %d" % body["revision"])
        if method == "GET" and action == ["selection"]:
            return 200, {"ids": ["api"], "updated_at": NOW}
        return 404, {"error": "Not found"}


class Handler(BaseHTTPRequestHandler):
    def handle_any(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.server.requests.append((self.command, self.path, self.headers, raw))
        if self.command in self.server.canned:
            return self.reply(*self.server.canned[self.command])
        if self.headers.get("OAI-Sites-Authorization") != "Bearer " + TOKEN:
            return self.reply(401, "<html>Sign in</html>")
        if self.command in ("POST", "PUT", "PATCH") and self.headers.get("Content-Type") != "application/json":
            return self.reply(415, {"error": "Content-Type must be application/json"})
        return self.reply(*self.server.route(self.command, self.path, json.loads(raw) if raw else None))

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = handle_any

    def reply(self, status, payload, headers=()):
        data = (payload if isinstance(payload, str) else json.dumps(payload)).encode()
        self.send_response(status)
        for name, value in dict(headers).items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class DrawClientTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        for folder in ("bin", "home", "tmp"):
            (self.root / folder).mkdir()
        # Stands in for macOS `security`, so no test can read the real Keychain.
        security = self.root / "bin/security"
        security.write_text('#!/bin/sh\necho "$*" >> "%s"\n[ -n "$FAKE_KEYCHAIN" ] || exit 44\n'
                            'echo "$FAKE_KEYCHAIN"\n' % (self.root / "security.log"))
        security.chmod(0o755)
        self.site = self.serve()
        self.env = {"HOME": str(self.root / "home"), "TMPDIR": str(self.root / "tmp"),
                    "PATH": str(self.root / "bin"), "DRAW_BASE_URL": self.site.url, "DRAW_TOKEN": TOKEN}

    def tearDown(self):
        for path in self.root.rglob("*"):
            if path.is_file():
                self.assertNotIn(TOKEN.encode(), path.read_bytes(), "the token was written to %s" % path)

    def serve(self):
        site = FakeDraw()
        threading.Thread(target=site.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.addCleanup(site.server_close)
        self.addCleanup(site.shutdown)
        return site

    def draw(self, *args, code=0, **env):
        """Run the client. Returns its JSON result, or its error line when it is meant to fail."""
        environment = {key: value for key, value in {**self.env, **env}.items() if value is not None}
        done = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], env=environment, cwd=self.root,
                              capture_output=True, text=True, timeout=30)
        self.assertNotIn(TOKEN, done.stdout + done.stderr)
        self.assertEqual(done.returncode, code, done.stderr)
        if not code:
            self.assertEqual(done.stderr, "")
            return json.loads(done.stdout)
        self.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        return done.stderr

    def new_board(self, title="Auth", project="atlas"):
        created = self.draw("new", "--title", title, "--project", project)
        return created["board"], Path(created["path"])

    def test_create_pull_edit_push_round_trip(self):
        source = self.root / "diagram.excalidraw"
        source.write_text(json.dumps({"type": "excalidraw", "version": 2, "elements": [element("api")],
                                      "draw": {"board": "another", "revision": 9}}))
        created = self.draw("new", "--title", "登录流程", "--project", "atlas", "--from", source)
        ident = created["board"]
        board = self.site.boards[ident]
        path = Path(created.pop("path"))
        self.assertTrue(path.is_relative_to(self.root / "tmp"))
        self.assertEqual(created, {"board": ident, "revision": 1,
                                   "url": board["url"], "elements": 1})
        self.assertEqual((board["scene"]["appState"], board["scene"]["files"]), ({}, {}))

        self.site.edit_by_hand(ident, element("drawn-by-bruce"))
        pulled = self.draw("pull", ident)
        self.assertEqual((pulled["revision"], pulled["elements"]), (2, 2))
        path = Path(pulled["path"])
        document = json.loads(path.read_text("utf-8"))
        self.assertEqual(document["draw"], {"board": ident, "revision": 2, "url": board["url"],
                                            "title": "登录流程", "project": "atlas"})

        document["elements"][0]["isDeleted"] = True
        del document["appState"], document["files"]
        path.write_text(json.dumps(document))
        pushed = self.draw("push", path, "--summary", "remove the API box")
        self.assertEqual(pushed, {"board": ident, "url": board["url"], "revision": 3})
        self.assertEqual(board["scene"]["elements"], document["elements"])
        self.assertEqual(self.site.checkpoints[ident][-1]["summary"], "remove the API box")
        self.assertEqual(json.loads(path.read_text())["draw"]["revision"], 3)
        self.assertIs(self.draw("push", path)["unchanged"], True)
        self.assertEqual(self.draw("pull", ident)["elements"], 1)

        sent = [json.loads(raw) for *_, raw in self.site.requests if raw]
        self.assertEqual(len(sent), 3)
        for body in sent:
            self.assertNotIn("draw", body["scene"])

    def test_stale_push_is_refused_and_changes_nothing(self):
        ident, path = self.new_board()
        document = json.loads(path.read_text())
        document["elements"].append(element("drawn-by-codex"))
        path.write_text(json.dumps(document))
        local = path.read_bytes()
        self.site.edit_by_hand(ident, element("drawn-by-bruce"))
        remote = copy.deepcopy(self.site.boards[ident])

        self.draw("pull", ident)
        self.assertEqual(path.read_bytes(), local)
        error = self.draw("push", path, code=5)

        self.assertIn("revision 2", error)
        self.assertIn("pull again", error)
        self.assertEqual(self.site.boards[ident], remote)
        self.assertEqual(path.read_bytes(), local)

    def test_board_url_names_a_board_on_the_configured_site(self):
        ident, _ = self.new_board()
        out = self.root / "elsewhere/board.excalidraw"

        pulled = self.draw("pull", "https://draw.example/b/%s/" % ident, "--out", out)

        self.assertEqual((pulled["board"], pulled["path"]), (ident, str(out)))
        self.assertEqual(json.loads(out.read_text())["draw"]["board"], ident)
        before = len(self.site.requests)
        for wrong in ("https://draw.example/projects/atlas", "../health", "a?trashed=1"):
            self.draw("pull", wrong, code=2)
        self.assertEqual(len(self.site.requests), before)

    def test_other_commands_follow_the_contract(self):
        ident, _ = self.new_board()
        self.new_board("Wallet", "atlas")
        self.new_board("Auth", "ledge")

        listed = self.draw("list", "--project", "atlas", "--query", "Au", "--state", "draft", "--limit", 5)
        self.assertEqual(self.site.requests[-1][1], "/api/v1/boards?project=atlas&q=Au&state=draft&limit=5")
        self.assertEqual(listed["boards"], [{"id": ident, "title": "Auth", "project": "atlas", "state": "draft",
                                             "url": self.site.boards[ident]["url"], "updated": NOW}])
        self.draw("set", ident, "--title", "Sign in", "--project", "web", "--state", "saved", "--favourite")
        self.assertEqual(json.loads(self.site.requests[-1][3]),
                         {"title": "Sign in", "project": "web", "state": "saved", "favourite": True})
        self.draw("set", ident, "--no-favourite")
        self.assertEqual(json.loads(self.site.requests[-1][3]), {"favourite": False})
        self.assertEqual(self.draw("selection", ident)["ids"], ["api"])
        self.assertEqual([entry["revision"] for entry in self.draw("revisions", ident)["revisions"]], [1])
        self.assertEqual(self.draw("restore", ident, 1), {"board": ident, "revision": 4})
        self.assertEqual(json.loads(self.site.requests[-1][3]), {"revision": 1})
        self.assertEqual(self.draw("trash", ident)["trashed_at"], NOW)
        self.assertEqual(len(self.draw("list")["boards"]), 2)

    def test_a_missing_board_is_reported_as_missing(self):
        for command, *args in (["pull"], ["set", "--title", "x"], ["trash"], ["selection"], ["revisions"]):
            with self.subTest(command=command):
                error = self.draw(command, "no-such-board", *args, code=4)
                self.assertIn("Board not found", error)
                self.assertNotIn("support", error)

    def test_a_push_to_a_trashed_board_does_not_ask_for_another_pull(self):
        ident, path = self.new_board()
        self.draw("trash", ident)
        error = self.draw("push", path, code=4)
        self.assertIn("Restore the board from Trash first", error)
        self.assertNotIn("pull again", error)

    def test_not_set_up(self):
        url, token = "base URL", "the token"
        for env, named in (({"DRAW_BASE_URL": None}, [url]), ({"DRAW_TOKEN": None}, [token]),
                           ({"DRAW_BASE_URL": None, "DRAW_TOKEN": None}, [url, token])):
            with self.subTest(missing=named):
                error = self.draw("status", code=3, **env)
                self.assertIn("Draw is not set up", error)
                self.assertEqual([piece for piece in (url, token) if piece in error], named)
        self.assertEqual(self.site.requests, [])

    def test_settings_fall_back_to_the_config_file_and_keychain(self):
        config = self.root / "home/.config/draw/config.json"
        config.parent.mkdir(parents=True)
        config.write_text(json.dumps({"base_url": self.site.url + "/"}))

        result = self.draw("status", DRAW_BASE_URL=None, DRAW_TOKEN=None, FAKE_KEYCHAIN=TOKEN)

        self.assertEqual(result, {"base_url": self.site.url + "/", "base_url_from": "~/.config/draw/config.json",
                                  "token_from": "Keychain", "answers_as_draw": True})
        self.assertEqual((self.root / "security.log").read_text(),
                         "find-generic-password -s draw-site -a service-token -w\n")

    def test_actor_labels_each_request(self):
        for expected, env in (("agent", {}),
                              ("codex-main", {"CODEX_HOME": "/Users/x/.codex"}),
                              ("codex-jarvis", {"CODEX_HOME": "/Users/x/.config/jarvis/codex"}),
                              ("by-hand", {"CODEX_HOME": "/Users/x/.codex", "DRAW_ACTOR": "by-hand"})):
            with self.subTest(actor=expected):
                self.draw("status", **env)
                self.assertEqual(self.site.requests[-1][2]["X-Draw-Actor"], expected)

    def test_the_token_goes_to_no_other_host(self):
        other = self.serve()
        redirect = (302, "", {"Location": other.url + "/signin"})
        self.site.canned = {"GET": redirect, "POST": redirect}
        for command in (["status"], ["new", "--title", "t", "--project", "p"]):
            error = self.draw(*command, code=4, http_proxy=other.url)
            self.assertIn("did not accept the token", error)
        self.assertEqual(len(self.site.requests), 2)
        self.assertEqual(other.requests, [])

    def test_plain_http_is_refused_outside_loopback(self):
        # 0.0.0.0 reaches the fake on this machine, so a request sent there would be logged.
        port = self.site.server_port
        for url in ("http://0.0.0.0:%d" % port, "http://127.0.0.1@0.0.0.0:%d" % port, "http://draw.example",
                    "ftp://127.0.0.1", "draw.example", "https://draw.example:port", "https://["):
            with self.subTest(url=url):
                self.assertIn("must be a valid https URL", self.draw("status", code=3, DRAW_BASE_URL=url))
        self.assertEqual(self.site.requests, [])

    def test_an_https_base_url_speaks_tls(self):
        received = []
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(10)

            def accept():
                connection, _ = listener.accept()
                with connection:
                    received.append(connection.recv(4096))

            thread = threading.Thread(target=accept)
            thread.start()
            self.draw("status", code=4, DRAW_BASE_URL="https://127.0.0.1:%d" % listener.getsockname()[1])
            thread.join()
        self.assertEqual(received[0][:2], b"\x16\x03", "expected a TLS handshake")
        self.assertNotIn(TOKEN.encode(), received[0])

    def test_failures_are_one_line_without_the_token(self):
        ident, _ = self.new_board()
        rejected = self.draw("status", code=4, DRAW_TOKEN=TOKEN + "-old")
        self.assertIn("did not accept the token (HTTP 401); base URL from DRAW_BASE_URL, token from DRAW_TOKEN",
                      rejected)
        self.draw("status", code=3, DRAW_TOKEN=TOKEN + "\nsecond-line")
        self.assertIn("could not reach", self.draw("pull", ident, code=4, DRAW_BASE_URL="http://127.0.0.1:1"))
        for reply, expected in (
                ((403, {"error": "denied " + TOKEN}), "did not accept the token (HTTP 403: denied <token>)"),
                ((500, {"error": "boom\n" + TOKEN}), "HTTP 500: boom <token>"),
                ((200, "<html>" + TOKEN), "not a JSON object (HTTP 200)"),
                ((200, {}), "the Site's reply has no 'revision'")):
            with self.subTest(expected=expected):
                self.site.canned = {"GET": reply}
                self.assertIn(expected, self.draw("pull", ident, code=4))
        self.site.canned = {"GET": (200, {"service": "other"})}
        self.assertIn("does not answer as Draw", self.draw("status", code=4))
        self.site.canned = {"GET": (200, {"echo": TOKEN})}
        self.assertEqual(self.draw("selection", ident)["echo"], "<token>")

    def test_new_names_the_board_it_created_when_the_pull_fails(self):
        self.site.canned = {"GET": (500, {"error": "storage down"})}
        error = self.draw("new", "--title", "t", "--project", "p", code=4)
        self.assertIn(next(iter(self.site.boards.values()))["url"], error)
        self.assertIn("storage down", error)

    def test_usage_errors_send_nothing(self):
        scene = self.root / "scene.excalidraw"
        scene.write_text(json.dumps({"type": "excalidraw", "version": 2, "elements": []}))
        self.assertIn("new --from", self.draw("push", scene, code=2))
        scene.write_text(json.dumps({"type": "excalidraw", "version": 1, "elements": []}))
        self.draw("new", "--title", "t", "--project", "p", "--from", scene, code=2)
        self.draw("push", self.root / "missing.excalidraw", code=2)
        self.draw("set", "some-board", code=2)
        self.draw("publish", code=2)
        self.assertEqual(self.site.requests, [])


if __name__ == "__main__":
    unittest.main()
