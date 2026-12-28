"""Create, read and write boards on a Draw Site.

Prints one JSON object. Exit codes: 0 ok, 2 usage, 3 not set up, 4 the Site refused or failed, 5 conflict.
"""

import argparse
import http.client
import ipaddress
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlencode, urlsplit

USAGE, NOT_SET_UP, FAILED, CONFLICT = 2, 3, 4, 5
CONFIG = "~/.config/draw/config.json"
BOARD = re.compile(r"(?:https?://[^\s?#]+/b/)?([A-Za-z0-9_-]+)/?")
STATES = ("draft", "saved")
# The deployed Site has no route for these yet (404 or 405). A missing board is also a 404, so a command
# leaves this set once the Site serves it.
NOT_YET_SERVED = {"list", "set", "trash", "selection", "revisions", "restore"}


class Failure(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def find_base_url():
    if os.environ.get("DRAW_BASE_URL"):
        return os.environ["DRAW_BASE_URL"], "DRAW_BASE_URL"
    try:
        return json.loads(Path(CONFIG).expanduser().read_text("utf-8")).get("base_url"), CONFIG
    except FileNotFoundError:
        return None, CONFIG
    except (OSError, ValueError, AttributeError) as error:
        raise Failure(NOT_SET_UP, "Draw is not set up: cannot read %s: %s" % (CONFIG, error))


def find_token():
    if os.environ.get("DRAW_TOKEN"):
        return os.environ["DRAW_TOKEN"].strip(), "DRAW_TOKEN"
    command = ["security", "find-generic-password", "-s", "draw-site", "-a", "service-token", "-w"]
    try:
        found = subprocess.run(command, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None, "Keychain"
    return (found.stdout.strip() if found.returncode == 0 else None), "Keychain"


def actor():
    home = os.environ.get("CODEX_HOME", "")
    default = "codex-jarvis" if "jarvis" in home else "codex-main" if home else "agent"
    return os.environ.get("DRAW_ACTOR") or default


def is_loopback(host):
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class Site:
    def __init__(self, command):
        self.command = command
        self.base_url, self.base_url_from = find_base_url()
        self.token, self.token_from = find_token()
        missing = []
        if not self.base_url:
            missing.append("the base URL (DRAW_BASE_URL or base_url in %s)" % CONFIG)
        if not self.token:
            missing.append("the token (DRAW_TOKEN or the draw-site Keychain item)")
        if missing:
            raise Failure(NOT_SET_UP, "Draw is not set up: missing " + " and ".join(missing))
        try:
            url = urlsplit(self.base_url)
            self.port = url.port
        except ValueError:
            url = urlsplit("")
        self.host, self.path, self.secure = url.hostname, url.path.rstrip("/") + "/api/v1", url.scheme == "https"
        if not self.host or not (self.secure or url.scheme == "http" and is_loopback(self.host)):
            raise Failure(NOT_SET_UP, "Draw is not set up: the base URL from %s must be a valid https URL "
                                      "(http only on loopback)" % self.base_url_from)
        if not re.fullmatch(r"[!-~]+", self.token):
            raise Failure(NOT_SET_UP, "Draw is not set up: the token from %s contains spaces "
                                      "or unprintable characters" % self.token_from)

    def call(self, method, path, body=None):
        headers = {"OAI-Sites-Authorization": "Bearer " + self.token, "X-Draw-Actor": actor(),
                   "User-Agent": "draw.py"}
        if body is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(body).encode()
        # http.client neither follows redirects nor reads proxy settings, so the token reaches only this host.
        kind = http.client.HTTPSConnection if self.secure else http.client.HTTPConnection
        try:
            # Without an explicit port, http.client reads the last group of an IPv6 address as one.
            connection = kind(self.host, self.port or kind.default_port, timeout=30)
            connection.request(method, self.path + path, body, headers)
            response = connection.getresponse()
            status, raw = response.status, response.read()
        except (OSError, http.client.HTTPException) as error:
            raise Failure(FAILED, "could not reach the Site: %s" % error)
        try:
            reply = json.loads(raw)
        except ValueError:
            reply = None
        if 200 <= status < 300 and isinstance(reply, dict):
            return reply
        raise self.failure_for(status, reply if isinstance(reply, dict) else {})

    def failure_for(self, status, reply):
        answer = "HTTP %d: %s" % (status, reply["error"]) if reply.get("error") else "HTTP %d" % status
        if status == 409 and "current_revision" in reply:
            return Failure(CONFLICT, "the board moved to revision %s, so nothing was written; "
                                     "pull again and reapply your edit (%s)" % (reply["current_revision"], answer))
        if 300 <= status < 400 or status in (401, 403):
            return Failure(FAILED, "the Site did not accept the token (%s)" % answer)
        if status in (404, 405) and self.command in NOT_YET_SERVED:
            return Failure(FAILED, "this Draw Site does not support %s yet (%s)" % (self.command, answer))
        if 200 <= status < 300:
            return Failure(FAILED, "the Site's reply was not a JSON object (%s)" % answer)
        return Failure(FAILED, "the request failed (%s)" % answer)


def board_id(text):
    match = BOARD.fullmatch(text)
    if not match:
        raise Failure(USAGE, "not a board id or board URL: %s" % text)
    return match.group(1)


def read_document(path):
    try:
        document = json.loads(Path(path).read_text("utf-8"))
    except (OSError, ValueError) as error:
        raise Failure(USAGE, "cannot read %s: %s" % (path, error))
    if not isinstance(document, dict):
        raise Failure(USAGE, "%s is not an Excalidraw scene" % path)
    return document


def write_document(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", "utf-8")


def scene_of(document, path):
    scene = {key: value for key, value in document.items() if key != "draw"}
    if (scene.get("type"), scene.get("version")) != ("excalidraw", 2) or not isinstance(scene.get("elements"), list):
        raise Failure(USAGE, '%s needs "type": "excalidraw", "version": 2 and an "elements" array' % path)
    scene.setdefault("appState", {})
    scene.setdefault("files", {})
    return scene


def status(site, args):
    try:
        if site.call("GET", "/health") != {"service": "draw", "api": 1}:
            raise Failure(FAILED, "the server at the base URL does not answer as Draw")
    except Failure as failure:
        raise Failure(failure.code, "%s; base URL from %s, token from %s"
                                    % (failure, site.base_url_from, site.token_from))
    return {"base_url": site.base_url, "base_url_from": site.base_url_from,
            "token_from": site.token_from, "answers_as_draw": True}


def list_boards(site, args):
    wanted = {"project": args.project, "q": args.query, "state": args.state, "limit": args.limit}
    query = urlencode({key: value for key, value in wanted.items() if value is not None})
    boards = site.call("GET", "/boards?" + query if query else "/boards")["boards"]
    return {"boards": [
        {**{key: board[key] for key in ("id", "title", "project", "state", "url")}, "updated": board["updated_at"]}
        for board in boards
    ]}


def pull_board(site, board, out=None):
    board = board_id(board)
    found = site.call("GET", "/boards/" + board)
    origin = {"board": board, **{key: found[key] for key in ("revision", "url", "title", "project")}}
    path = Path(out).resolve() if out else Path(tempfile.mkdtemp(prefix="draw-")) / (board + ".excalidraw")
    write_document(path, {**found["scene"], "draw": origin})
    live = sum(not element.get("isDeleted") for element in found["scene"]["elements"])
    return {"path": str(path), "board": board, "revision": found["revision"], "url": found["url"], "elements": live}


def new(site, args):
    body = {"title": args.title, "project": args.project}
    if args.state:
        body["state"] = args.state
    if args.source:
        body["scene"] = scene_of(read_document(args.source), args.source)
    created = site.call("POST", "/boards", body)
    try:
        return pull_board(site, created["id"])
    except (Failure, OSError, KeyError) as error:
        raise Failure(FAILED, "created %s but could not pull it, so pull it instead of running new again: %s"
                              % (created["url"], error))


def push(site, args):
    document = read_document(args.file)
    origin = document.get("draw")
    if not isinstance(origin, dict) or not origin.keys() >= {"board", "revision"}:
        raise Failure(USAGE, "%s was not pulled from Draw; use new --from to make a board from it" % args.file)
    board = board_id(str(origin["board"]))
    body = {"base_revision": origin["revision"], "scene": scene_of(document, args.file)}
    if args.summary:
        body["summary"] = args.summary
    reply = site.call("PUT", "/boards/%s/scene" % board, body)
    origin["revision"] = reply["revision"]
    write_document(Path(args.file), document)
    return {"board": board, "url": origin.get("url"), **reply}


def on_board(site, args, method, suffix="", body=None):
    board = board_id(args.board)
    return {"board": board, **site.call(method, "/boards/" + board + suffix, body)}


def set_board(site, args):
    names = ("title", "project", "state", "favourite")
    changes = {name: getattr(args, name) for name in names if getattr(args, name) is not None}
    if not changes:
        raise Failure(USAGE, "set needs --title, --project, --state, --favourite or --no-favourite")
    return on_board(site, args, "PATCH", body=changes)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Failure(USAGE, message)


def build_parser():
    root = Parser(prog="draw.py", description=__doc__)
    commands = root.add_subparsers(dest="command", metavar="command", required=True)

    def command(name, run, summary, board=False):
        added = commands.add_parser(name, help=summary, description=summary)
        added.set_defaults(run=run)
        if board:
            added.add_argument("board", help="board id or URL")
        return added

    command("status", status, "show where the settings come from and check the Site")

    listing = command("list", list_boards, "list boards")
    listing.add_argument("--project")
    listing.add_argument("--query")
    listing.add_argument("--state", choices=STATES)
    listing.add_argument("--limit", type=int)

    creating = command("new", new, "create a board and pull it")
    creating.add_argument("--title", required=True)
    creating.add_argument("--project", required=True)
    creating.add_argument("--state", choices=STATES)
    creating.add_argument("--from", dest="source", metavar="FILE")

    pulling = command("pull", lambda site, args: pull_board(site, args.board, args.out),
                      "write a board to a working file", board=True)
    pulling.add_argument("--out", metavar="FILE")

    pushing = command("push", push, "send a working file's scene back")
    pushing.add_argument("file")
    pushing.add_argument("--summary")

    setting = command("set", set_board, "change a board's title, project, state or favourite", board=True)
    setting.add_argument("--title")
    setting.add_argument("--project")
    setting.add_argument("--state", choices=STATES)
    favourite = setting.add_mutually_exclusive_group()
    favourite.add_argument("--favourite", action="store_const", const=True)
    favourite.add_argument("--no-favourite", dest="favourite", action="store_const", const=False)

    command("trash", lambda site, args: on_board(site, args, "DELETE"), "move a board to Trash", board=True)
    command("selection", lambda site, args: on_board(site, args, "GET", "/selection"),
            "show the elements selected in the tab", board=True)
    command("revisions", lambda site, args: on_board(site, args, "GET", "/revisions"),
            "list checkpoints", board=True)
    restoring = command("restore",
                        lambda site, args: on_board(site, args, "POST", "/restore", {"revision": args.revision}),
                        "restore a checkpoint as a new head", board=True)
    restoring.add_argument("revision", type=int)
    return root


def main(argv=None):
    site = None

    def say(stream, text):
        # A reply from the Site is quoted in output, so it could echo the token back.
        print(text.replace(site.token, "<token>") if site else text, file=stream)

    try:
        args = build_parser().parse_args(argv)
        site = Site(args.command)
        say(sys.stdout, json.dumps(args.run(site, args)))
        return 0
    except Failure as failure:
        code, message = failure.code, str(failure)
    except OSError as error:
        code, message = FAILED, str(error)
    except KeyError as error:
        code, message = FAILED, "the Site's reply has no %s" % error
    except Exception as error:
        # Only the type is printed, because an exception's text can quote request headers.
        code, message = FAILED, "unexpected %s while handling the request" % type(error).__name__
    say(sys.stderr, "draw: " + " ".join(message.split()))
    return code


if __name__ == "__main__":
    sys.exit(main())
