"""Local clickable panel for the security audit.

Usage (from this folder):
    python panel.py               # starts http://127.0.0.1:8777 and opens the browser
    python panel.py --no-browser  # the same without opening the browser
    python panel.py --port 9000   # another port

Listens on 127.0.0.1 only. The audit itself is read-only; the only things the panel writes are
config.json (your settings) and the reports in reports/.
"""
import argparse
import datetime as dt
import importlib.util
import json
import re
import shutil
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Loaded by path so that the panel also starts in Python's isolated mode (-I).
spec = importlib.util.spec_from_file_location("audit", HERE / "audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

lock = threading.Lock()
cfg_lock = threading.Lock()
run_state = {"running": False, "plan": [], "part": None, "done": [], "error": None}


def F(k, t="text", **kw):
    return {"k": k, "t": t, **kw}


# One description of everything editable in the panel: the page builds its forms from it and
# the server validates against it. "col" marks fields shown in the tables.
KINDS = ["auto", "router", "switch", "ap", "nas", "tv", "phone", "pc", "laptop", "printer", "camera", "appliance", "iot", "other"]
LISTS = {
    "sites": [F("name", req=True, col=True), F("url", req=True, col=True, re=audit.RE_URL), F("csp", "bool", col=True)],
    "domains": [F("domain", req=True, col=True, re=audit.RE_DOMAIN), F("mail", "bool", col=True)],
    "repos": [F("name", req=True, col=True), F("path", req=True, col=True), F("git", "bool", default=True),
              F("npm", "list", col=True), F("production", "list")],
    "servers": [F("name", req=True, col=True), F("target", req=True, col=True, re=audit.RE_TARGET), F("key"),
                F("services", "list", col=True, re=audit.RE_SERVICE), F("expected_ports", "list", re=audit.RE_PORT, default=["22", "80", "443"]),
                F("certbot", "bool"), F("backups", "bool", default=True)],
    "local.must_not_exist": [F("path", req=True, col=True), F("reason", req=True, col=True),
                             F("severity", "select", opts=["high", "medium", "low"], default="medium", col=True)],
    "devices": [F("name", req=True, col=True),
                F("type", "select", opts=KINDS, default="auto"),
                F("model", col=True), F("firmware", col=True),
                F("support", "select", opts=["yes", "no", "unknown"], default="unknown", col=True),
                F("verified", "date", col=True), F("note"), F("risks", "list")],
    "known_devices": [F("mac", req=True, col=True, re=audit.RE_MAC), F("name", req=True, col=True),
                      F("type", "select", opts=KINDS, default="auto"), F("parent", col=True),
                      F("link", "select", opts=["cable", "wifi", "bridge", "unknown"], default="unknown", col=True),
                      F("link_note"), F("place", col=True), F("note")],
}
GENERAL = [F("language", "select", opts=sorted(audit.LANGS)), F("root"), F("sensitive_paths", "list", re=r"/\S*"),
           F("secret_exceptions", "list"), F("local.ssh_keys", "list"), F("local.disabled_tasks", "list"),
           F("devices_max_age_days", "int"), F("home_networks", "list", re=r"[0-9.]+"), F("wifi_networks", "list")]


class Invalid(ValueError):
    def __init__(self, code, field=""):
        super().__init__(code)
        self.code, self.field = code, field


def clean_value(f, v):
    t = f["t"]
    try:
        if t == "bool":
            v = bool(v)
        elif t == "int":
            v = int(v)
            if not 1 <= v <= 100000:
                raise ValueError
        elif t == "list":
            v = [str(x).strip()[:300] for x in (v if isinstance(v, list) else str(v).splitlines())]
            v = [x for x in v if x][:200]
        elif t == "select":
            v = str(v)
            if v not in f["opts"]:
                raise ValueError
        elif t == "date":
            v = str(v).strip()
            if v:
                dt.date.fromisoformat(v)
        else:
            v = str(v).strip()[:300]
    except (ValueError, TypeError):
        raise Invalid("invalid", f["k"])
    if f.get("req") and not v:
        raise Invalid("required", f["k"])
    if f.get("re") and any(not re.fullmatch(f["re"], x) for x in (v if isinstance(v, list) else [v] if v else [])):
        raise Invalid("invalid", f["k"])
    return v


def empty(f):
    return f.get("default", {"bool": False, "list": [], "int": 0}.get(f["t"], ""))


def clean_item(fields, data, base=None):
    if not isinstance(data, dict):
        raise Invalid("bad_request")
    out = dict(base or {})
    for f in fields:
        if f["k"] in data:
            out[f["k"]] = clean_value(f, data[f["k"]])
        elif f["k"] not in out:
            out[f["k"]] = empty(f)
    return out


def node(cfg, path):
    """Parent dict and key for a dotted path such as local.ssh_keys."""
    *head, last = path.split(".")
    for k in head:
        cfg = cfg[k]
    return cfg, last


def write_config(cfg):
    if audit.CONFIG_FILE.exists():
        shutil.copyfile(audit.CONFIG_FILE, HERE / "config.backup.json")  # the version before this change
    audit.CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def config_action(body):
    with cfg_lock:
        cfg = audit.load_config()
        act = body.get("action")
        if act == "set":
            values = body.get("values")
            if not isinstance(values, dict):
                raise Invalid("bad_request")
            for f in GENERAL:
                if f["k"] in values:
                    parent, key = node(cfg, f["k"])
                    parent[key] = clean_value(f, values[f["k"]])
        elif act in ("accept", "unaccept"):
            key = str(body.get("key", ""))[:600]
            if not key:
                raise Invalid("bad_request")
            cfg["accepted"] = [a for a in cfg["accepted"] if a.get("key") != key]
            if act == "accept":
                note = clean_value(F("accept_note", req=True), body.get("note", ""))
                until = clean_value(F("until", "date"), body.get("until", ""))
                cfg["accepted"].append({"key": key, "note": note, "date": dt.date.today().isoformat(), "until": until})
        else:
            fields = LISTS.get(body.get("list"))
            if not fields:
                raise Invalid("bad_request")
            parent, key = node(cfg, body["list"])
            items = parent.setdefault(key, [])
            if act == "add":
                items.append(clean_item(fields, body.get("item")))
            else:
                try:
                    i = int(body.get("index", -1))
                except (ValueError, TypeError):
                    raise Invalid("bad_request")
                if not 0 <= i < len(items):
                    raise Invalid("unknown_item")
                if act == "update":
                    items[i] = clean_item(fields, body.get("item"), items[i])
                elif act == "delete":
                    items.pop(i)
                elif act == "verified" and body["list"] == "devices":
                    items[i]["verified"] = dt.date.today().isoformat()
                    if str(body.get("firmware", "")).strip():
                        items[i]["firmware"] = str(body["firmware"]).strip()[:100]
                else:
                    raise Invalid("bad_request")
        write_config(cfg)


def worker(parts, scan):
    def progress(p):
        if run_state["part"]:
            run_state["done"].append(run_state["part"])
        run_state["part"] = p
    try:
        audit.run_audit(parts, scan, progress)
        if "network" in audit.SKIPPED:
            run_state["error"] = "@not_home"
    except Exception as e:
        run_state["error"] = f"{type(e).__name__}: {e}"
    finally:
        if run_state["part"]:
            run_state["done"].append(run_state["part"])
        run_state.update(running=False, part=None)
        lock.release()


def snapshot():
    cfg = audit.load_config()
    lang = cfg["language"] if cfg["language"] in audit.LANGS else "en"
    ui = {**audit.LANGS["en"]["ui"], **audit.LANGS[lang]["ui"]}
    names = lambda sec, keys: {k: audit.tr(lang, sec, k) or k for k in keys}
    state = audit.load_state()
    history = audit.load_history()
    if not history and state["parts"]:  # audits made before the history existed
        history = [audit.totals(state, cfg, max(st["date"] for st in state["parts"].values()))]
    return {
        "state": audit.view(state, cfg, lang), "history": history[-30:], "run": run_state, "config": cfg,
        "network": audit.load_network(), "port_names": {str(k): v for k, v in audit.netscan.PORTS.items()},
        "lists": LISTS, "general": GENERAL, "parts": audit.PARTS, "severities": audit.SEVERITIES,
        "part_names": names("parts", audit.PARTS), "sev_names": names("sev", audit.SEVERITIES),
        "ui": ui, "lang": lang, "langs": {k: v.get("name", k) for k, v in audit.LANGS.items()},
        "today": dt.date.today().isoformat(),
        "first_run": not any(cfg[k] for k in ("sites", "domains", "repos", "servers", "devices")),
    }


class Handler(BaseHTTPRequestHandler):
    allowed_hosts = set()

    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def guard(self):
        # Refuse other host names (DNS rebinding) so that no web page can drive the panel.
        if self.headers.get("Host") not in self.allowed_hosts:
            self.send_json({"error": "bad_request"}, 403)
            return False
        return True

    def do_GET(self):
        if not self.guard():
            return
        path = self.path.split("?")[0]
        if path == "/":
            data = (HERE / "panel.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)
        elif path == "/api/state":
            self.send_json(snapshot())
        else:
            self.send_json({"error": "bad_request"}, 404)

    def do_POST(self):
        if not self.guard():
            return
        # A custom header forces a CORS preflight, which this server never answers: only the panel's
        # own page can post.
        if self.headers.get("X-Panel") != "1":
            return self.send_json({"error": "bad_request"}, 403)
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", "0")), 50000)) or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return self.send_json({"error": "bad_request"}, 400)
        path = self.path.split("?")[0]
        if path == "/api/run":
            parts = [p for p in body.get("parts", audit.PARTS) if p in audit.PARTS]
            if not parts:
                return self.send_json({"error": "no_parts"}, 400)
            if not lock.acquire(blocking=False):
                return self.send_json({"error": "busy"}, 409)
            run_state.update(running=True, plan=parts, part=None, done=[], error=None)
            threading.Thread(target=worker, args=(parts, bool(body.get("network"))), daemon=True).start()
            self.send_json({"ok": True})
        elif path == "/api/config":
            try:
                config_action(body)
            except Invalid as e:
                return self.send_json({"error": e.code, "field": e.field}, 400)
            except (KeyError, TypeError, ValueError):
                return self.send_json({"error": "bad_request"}, 400)
            self.send_json({"ok": True})
        else:
            self.send_json({"error": "bad_request"}, 404)


def main():
    ap = argparse.ArgumentParser(description="Local panel for the security audit.")
    ap.add_argument("--port", type=int, default=8777)
    ap.add_argument("--no-browser", action="store_true", help="do not open the browser")
    a = ap.parse_args()
    Handler.allowed_hosts = {f"127.0.0.1:{a.port}", f"localhost:{a.port}"}
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = f"http://127.0.0.1:{a.port}/"
    print(f"Panel: {url}  (stop with Ctrl+C)", flush=True)
    if not a.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
