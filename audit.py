"""On-demand security check of privately run websites, code, servers and devices.

Usage (from this folder):
    python audit.py                    # everything except the home network listing
    python audit.py --only web code    # selected parts: web, code, server, local, devices, network
    python audit.py --lang en          # report language (default: the one in config.json)

Read-only: nothing is changed on servers, in repositories or on devices.
Secret values are never printed, only the place and the kind of finding.
Reads config.json, writes reports/audit-YYYY-MM-DD.md and reports/state.json, and compares the
findings with the previous run. Standard library only.
"""
import argparse
import datetime as dt
import glob
import hashlib
import http.client
import importlib.util
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

_spec = importlib.util.spec_from_file_location("netscan", Path(__file__).resolve().parent / "netscan.py")  # by path: works with python -I
netscan = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(netscan)

HERE = Path(__file__).resolve().parent
CONFIG_FILE = HERE / "config.json"
REPORTS = HERE / "reports"
STATE_FILE = REPORTS / "state.json"
HISTORY_FILE = REPORTS / "history.json"
NETWORK_FILE = REPORTS / "network.json"
UA = "Mozilla/5.0 (site-check)"

SEVERITIES = ["high", "medium", "low", "unknown"]
PARTS = ["web", "code", "server", "local", "devices", "network"]

DEFAULTS = {
    "language": "en",
    "root": "",
    "sites": [],
    "domains": [],
    "sensitive_paths": ["/.env", "/.git/HEAD", "/backup.sql", "/dump.sql", "/package.json"],
    "repos": [],
    "secret_exceptions": [],
    "servers": [],
    "os_support_until": {},
    "local": {"ssh_keys": [], "must_not_exist": [], "disabled_tasks": []},
    "devices_max_age_days": 180,
    "devices": [],
    "home_networks": [],  # empty: no scan, so that an unknown network is never scanned by default
    "known_devices": [],
    "wifi_networks": [],
    "oui": {},
    "accepted": [],
}
# End of standard security support. Defaults only: override or extend with "os_support_until" in config.json.
OS_SUPPORT = {
    "ubuntu 20.04": "2025-05-31", "ubuntu 22.04": "2027-04-30", "ubuntu 24.04": "2029-04-30", "ubuntu 26.04": "2031-04-30",
    "debian 11": "2026-08-31", "debian 12": "2028-06-30", "debian 13": "2030-06-30",
}

# Values that end up on a command line or in the remote shell script must match these.
RE_URL = r"https?://[^\s]+"
RE_DOMAIN = r"[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?"
RE_TARGET = r"([A-Za-z0-9_][A-Za-z0-9._-]*@)?[A-Za-z0-9][A-Za-z0-9._:-]*"
RE_SERVICE = r"[A-Za-z0-9][A-Za-z0-9@._:-]*"
RE_PORT = r"\d{1,5}"
RE_MAC = r"[0-9A-Fa-f]{1,2}([:-][0-9A-Fa-f]{1,2}){5}"

CFG, ROOT, TODAY, PART = {}, Path.home(), dt.date.today(), ""
SKIPPED = set()  # parts that could not run this time and keep their previous result
findings = []   # dicts: sev, part, subject, msg, params, key
ok = []         # dicts: part, subject, msg, params


# ------------------------------------------------------------------------------- config and texts
def load_config():
    """Read config.json over the defaults; a missing file means an empty configuration."""
    cfg = json.loads(json.dumps(DEFAULTS))
    if CONFIG_FILE.exists():
        for k, v in json.loads(CONFIG_FILE.read_text(encoding="utf-8")).items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return cfg


LANGS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "lang").glob("*.json"))}


class _Keep(dict):
    def __missing__(self, k):
        return "{" + k + "}"


def tr(lang, section, key, params=None):
    for code in (lang, "en"):
        s = LANGS.get(code, {}).get(section, {}).get(key)
        if s is not None:
            return s.format_map(_Keep(params or {}))
    return None


def add(sev, subject, msg, key="", **params):
    findings.append({"sev": sev, "part": PART, "subject": subject, "msg": msg, "params": params,
                     "key": f"{PART}|{subject}|{msg}|{key}"})


def good(subject, msg, **params):
    ok.append({"part": PART, "subject": subject, "msg": msg, "params": params})


def run(cmd, cwd=None, timeout=180, stdin=None):
    try:
        # Bytes in and out: text mode would turn "\n" into "\r\n" on Windows and break remote bash.
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout,
                           input=stdin.encode("utf-8") if stdin is not None else None,
                           stdin=None if stdin is not None else subprocess.DEVNULL)
        dec = lambda b: b.decode("utf-8", errors="replace").replace("\r\n", "\n")
        return r.returncode, dec(r.stdout), dec(r.stderr)
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except OSError as e:
        return 127, "", str(e)


def expand(p):
    return Path(os.path.expandvars(os.path.expanduser(p)))


def ssh_tool(name):
    """On Windows prefer ssh/ssh-keygen shipped with Git: they share its known_hosts and path handling."""
    git = shutil.which("git") if os.name == "nt" else None
    if git:
        for base in (Path(git).parent.parent, Path(git).parent.parent.parent):
            cand = base / "usr" / "bin" / (name + ".exe")
            if cand.exists():
                return str(cand)
    return shutil.which(name) or name


def short_hash(items):
    return hashlib.sha1(",".join(sorted(items)).encode("utf-8")).hexdigest()[:10]


# ------------------------------------------------------------------------------------------- web
def fetch(url, follow=0):
    u = urllib.parse.urlsplit(url)
    cls = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
    c = cls(u.netloc, timeout=20)
    path = urllib.parse.quote(u.path or "/", safe="/%") + ("?" + u.query if u.query else "")
    c.request("GET", path, headers={"User-Agent": UA})
    r = c.getresponse()
    body = r.read(200_000)
    c.close()
    headers = {k.lower(): v for k, v in r.getheaders()}
    if follow and 300 <= r.status < 400 and headers.get("location"):
        nxt = urllib.parse.urljoin(url, headers["location"])
        if urllib.parse.urlsplit(nxt).scheme in ("http", "https"):
            return fetch(nxt, follow - 1)
    return r.status, headers, body


def cert_days(host, port):
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=20) as s:
        with ctx.wrap_socket(s, server_hostname=host) as t:
            exp = ssl.cert_time_to_seconds(t.getpeercert()["notAfter"])
            return int((exp - dt.datetime.now().timestamp()) / 86400), t.version()


def check_sites():
    for w in CFG["sites"]:
        name, url = w["name"], w["url"]
        u = urllib.parse.urlsplit(url)
        if not re.fullmatch(RE_URL, url) or not u.hostname:
            add("unknown", name, "bad_url")
            continue
        try:
            try:
                st, h, _ = fetch(url, follow=3)
            except (OSError, http.client.HTTPException):
                st, h, _ = fetch(url, follow=3)  # one retry: cheap hosting sometimes drops the first request
        except Exception as e:
            add("unknown", name, "site_down", err=type(e).__name__)
            continue
        if st != 200:
            add("medium", name, "site_status", status=st)
        if u.scheme == "http":
            add("medium", name, "http_only")
        else:
            try:
                days, ver = cert_days(u.hostname, u.port or 443)
                if days < 10:
                    add("high", name, "cert_expiring_soon", days=days)
                elif days < 21:
                    add("medium", name, "cert_expiring", days=days)
                else:
                    good(name, "ok_cert", days=days, ver=ver)
            except Exception as e:
                add("high", name, "cert_unverified", err=type(e).__name__)
            if not u.port:
                try:
                    st2, h2, _ = fetch("http://" + u.hostname + "/")
                    if not (300 <= st2 < 400 and h2.get("location", "").startswith("https://")):
                        add("medium", name, "no_https_redirect")
                except Exception:
                    pass  # port 80 closed: nothing to redirect
            missing = [n for n, k in (("HSTS", "strict-transport-security"), ("X-Content-Type-Options", "x-content-type-options"))
                       if k not in h]
            if w.get("csp") and "content-security-policy" not in h:
                missing.append("CSP")
            if missing:
                add("low", name, "missing_headers", key=",".join(missing), headers=", ".join(missing))
        if re.search(r"\d+\.\d+", h.get("server", "")):
            add("low", name, "server_version", server=h["server"])
        try:
            _, _, base_body = fetch(url.rstrip("/") + "/zz-not-here-917")
            leaked = []
            for p in CFG["sensitive_paths"]:
                try:
                    s, _, b = fetch(url.rstrip("/") + p)
                except (http.client.HTTPException, OSError):
                    continue  # the host drops the connection for such paths: not served
                if s == 200 and b != base_body:
                    leaked.append(p)
            if leaked:
                add("high", name, "leaked_files", key=",".join(leaked), paths=", ".join(leaked))
            else:
                good(name, "ok_no_leaks")
        except Exception:
            add("unknown", name, "paths_untested")


def txt_records(name):
    rc, out, _ = run(["nslookup", "-type=TXT", name], timeout=20)
    if rc == 127:
        rc, out, _ = run(["dig", "+short", "TXT", name], timeout=20)
    return " ".join(re.findall(r'"([^"]*)"', out))


def check_domains():
    for d in CFG["domains"]:
        dom = d["domain"]
        if not re.fullmatch(RE_DOMAIN, dom):
            add("unknown", dom, "bad_domain")
            continue
        if d.get("mail"):
            m = re.search(r"\bp=(\w+)", txt_records("_dmarc." + dom))
            if not m:
                add("medium", dom, "dmarc_missing")
            elif m.group(1) == "none":
                add("medium", dom, "dmarc_none")
            else:
                good(dom, "ok_dmarc", policy=m.group(1))
        try:
            req = urllib.request.Request("https://rdap.org/domain/" + dom, headers={"User-Agent": UA, "Accept": "application/rdap+json"})
            data = json.load(urllib.request.urlopen(req, timeout=25))
            exp = next((e["eventDate"] for e in data.get("events", []) if e.get("eventAction") == "expiration"), None)
            if not exp:
                raise ValueError("no expiration")
            days = (dt.date.fromisoformat(exp[:10]) - TODAY).days
            if days < 60:
                add("high" if days < 30 else "medium", dom, "domain_expiring", days=days, date=exp[:10])
            else:
                good(dom, "ok_domain", date=exp[:10])
        except Exception:
            add("unknown", dom, "domain_unknown")


# ------------------------------------------------------------------------------------------ code
SECRETS = [(n, re.compile(p)) for n, p in [
    ("Anthropic/OpenAI key", r"sk-(ant-)?[A-Za-z0-9_-]{24,}"),
    ("Resend key", r"\bre_[A-Za-z0-9]{8,}_[A-Za-z0-9]{16,}"),
    ("GitHub token", r"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
    ("AWS key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("Google API key", r"AIza[0-9A-Za-z_-]{35}"),
    ("Stripe key", r"\b(sk|rk)_live_[A-Za-z0-9]{16,}"),
    ("Supabase secret", r"\bsb_secret_[A-Za-z0-9_-]{16,}"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("JWT", r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    ("Private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]]
SENSITIVE_NAME = re.compile(r"(^|/)(\.env|\.env\.(local|production|prod)|.*\.pem|.*\.key|id_(rsa|ed25519)[^/]*)$")
NPM_ORDER = {"critical": 0, "high": 1, "moderate": 2, "low": 3, "info": 4}


def check_secrets(name, repo):
    allowed = set(CFG["secret_exceptions"])
    rc, out, _ = run(["git", "-C", str(repo), "ls-files"], timeout=60)
    bad_names = [f for f in out.splitlines() if f and SENSITIVE_NAME.search(f) and not f.endswith(".pub")]
    if bad_names:
        add("high", name, "tracked_secrets", key=short_hash(bad_names), files=", ".join(bad_names[:5]))
    rc, log, _ = run(["git", "-C", str(repo), "log", "--all", "-p", "--no-color", "-U0"], timeout=300)
    if rc != 0:
        add("unknown", name, "history_unreadable")
        return
    hits, cur = set(), "?"
    for line in log.split("\n"):
        if line.startswith("+++ b/"):
            cur = line[6:]
        elif line.startswith("+") and "package-lock" not in cur:
            for n, rx in SECRETS:
                if rx.search(line) and f"{n}|{cur}" not in allowed:
                    hits.add(f"{n}|{cur}")
    if hits:
        add("high", name, "history_secrets", key=short_hash(hits), hits="; ".join(sorted(hits)[:6]))
    elif not bad_names:
        good(name, "ok_no_secrets")


def check_npm(name, repo, sub, production):
    d = repo / sub
    label = name if sub == "." else f"{name} ({sub})"
    npm = shutil.which("npm")
    if not npm:
        add("unknown", label, "npm_missing")
        return
    if not (d / "package-lock.json").exists():
        add("unknown", label, "npm_no_lock")
        return
    rc, out, _ = run([npm, "audit", "--package-lock-only", "--json"], cwd=str(d), timeout=240)
    try:
        vul = json.loads(out)["vulnerabilities"]
    except Exception:
        add("unknown", label, "npm_failed")
        return
    if not vul:
        good(label, "ok_npm")
        return
    # Split runtime and development packages with a second, production-only audit.
    rc, out2, _ = run([npm, "audit", "--package-lock-only", "--omit=dev", "--json"], cwd=str(d), timeout=240)
    try:
        prod = json.loads(out2)["vulnerabilities"]
    except Exception:
        prod = vul
    def names(v):
        return ", ".join(f"{k} ({x['severity']})" for k, x in sorted(v.items(), key=lambda kv: NPM_ORDER.get(kv[1]["severity"], 9))[:6])
    if prod and not production:
        add("low", label, "npm_build_tools", key=short_hash(prod), n=len(prod), names=names(prod))
    elif prod:
        worst = min((NPM_ORDER.get(x["severity"], 9) for x in prod.values()), default=9)
        add("high" if worst <= 1 else "medium", label, "npm_runtime", key=short_hash(prod), n=len(prod), names=names(prod))
    dev = {k: v for k, v in vul.items() if k not in prod}
    if dev:
        add("low", label, "npm_dev", key=short_hash(dev), n=len(dev), names=names(dev))


def check_code():
    for r in CFG["repos"]:
        repo = ROOT / expand(r["path"])
        if not repo.exists():
            add("unknown", r["name"], "repo_missing")
            continue
        if r.get("git", True) and (repo / ".git").exists():
            check_secrets(r["name"], repo)
        for sub in r.get("npm", []):
            check_npm(r["name"], repo, sub, sub in r.get("production", []))


# ---------------------------------------------------------------------------------------- server
REMOTE = r'''
export LC_ALL=C
SUDO=""
if [ "$(id -u)" != "0" ] && sudo -n true 2>/dev/null; then SUDO="sudo -n"; fi
echo "osid=$(. /etc/os-release; echo $ID)"
echo "os=$(. /etc/os-release; echo $VERSION_ID)"
echo "kernel=$(uname -r)"
echo "apt=$(command -v apt >/dev/null 2>&1 && echo yes || echo no)"
L=$(apt list --upgradable 2>/dev/null | grep -v '^Listing')
echo "upg=$(printf '%s\n' "$L" | grep -c . )"
echo "sec=$(printf '%s\n' "$L" | grep -c -- '-security')"
echo "reboot=$([ -f /var/run/reboot-required ] && echo yes || echo no)"
S=$(stat -c %Y /var/lib/apt/periodic/update-success-stamp 2>/dev/null || stat -c %Y /var/lib/apt/lists 2>/dev/null || echo 0)
echo "aptage=$(( ($(date +%s) - S) / 86400 ))"
echo "unattended=$(systemctl is-enabled unattended-upgrades 2>/dev/null || echo missing)"
echo "failed=$(systemctl --failed --no-legend 2>/dev/null | awk '{print $2}' | tr '\n' ' ')"
echo "disk=$(df --output=pcent / | tail -1 | tr -dc 0-9)"
$SUDO sshd -T 2>/dev/null | grep -E '^(permitrootlogin|passwordauthentication) ' | sed 's/ /=/;s/^/sshd_/'
echo "ufw=$($SUDO ufw status 2>/dev/null | head -1)"
echo "listen=$(ss -tlnH 2>/dev/null | awk '{print $4}' | grep -vE '^(127\.|\[::1\])' | sed -E 's/.*:([0-9]+)$/\1/' | sort -un | tr '\n' ' ')"
for s in __SERVICES__; do echo "svc_$s=$(systemctl is-active $s 2>/dev/null)"; done
echo "certbot=$(systemctl is-active certbot.timer 2>/dev/null)"
echo "fail2ban=$(systemctl is-active fail2ban 2>/dev/null)"
echo "authfail=$($SUDO journalctl -u ssh -u sshd --since '-7 days' --no-pager -q 2>/dev/null | grep -cE 'Failed password|Invalid user')"
echo "timers=$(systemctl list-timers --all --no-legend 2>/dev/null | grep -ciE 'backup|zaloh|restic|borg')"
echo "uptime_days=$(( $(cut -d. -f1 /proc/uptime) / 86400 ))"
'''


def check_server(s):
    n = s["name"]
    services = [x for x in s.get("services", []) if re.fullmatch(RE_SERVICE, x)]
    if not re.fullmatch(RE_TARGET, s.get("target", "")):
        add("unknown", n, "bad_target")
        return
    cmd = [ssh_tool("ssh"), "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "-o", "StrictHostKeyChecking=yes"]
    if s.get("key"):
        cmd += ["-o", "IdentitiesOnly=yes", "-i", expand(s["key"]).as_posix()]
    rc, out, err = run(cmd + [s["target"], "bash -s"], timeout=120, stdin=REMOTE.replace("__SERVICES__", " ".join(services)))
    v = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
    if rc != 0 or "os" not in v:
        msg = "ssh_denied" if "Permission denied" in err else "ssh_hostkey" if "Host key verification failed" in err else "ssh_failed"
        add("unknown", n, msg)
        return
    num = lambda k: int(v.get(k, "0") or 0)
    os_name = f"{v.get('osid', '?')} {v['os']}"
    if v.get("apt") != "yes":
        add("unknown", n, "no_apt", os=os_name)
    else:
        if num("sec"):
            add("high", n, "sec_updates", sec=num("sec"), total=num("upg"))
        elif num("upg"):
            add("low", n, "updates", total=num("upg"))
        else:
            good(n, "ok_updates")
        if num("aptage") > 7:
            add("medium", n, "apt_stale", days=num("aptage"))
        if v.get("unattended") != "enabled":
            add("medium", n, "no_unattended")
        else:
            good(n, "ok_unattended")
    if v.get("reboot") == "yes":
        add("medium", n, "reboot", days=num("uptime_days"), kernel=v.get("kernel"))
    eol = {**OS_SUPPORT, **CFG["os_support_until"]}.get(os_name)
    if not eol:
        add("unknown", n, "os_eol_unknown", os=os_name)
    else:
        days = (dt.date.fromisoformat(eol) - TODAY).days
        if days < 0:
            add("high", n, "os_eol_past", os=os_name, date=eol)
        elif days < 180:
            add("medium", n, "os_eol_soon", os=os_name, date=eol, days=days)
        else:
            good(n, "ok_os", os=os_name, date=eol)
    for svc in services:
        if v.get("svc_" + svc) != "active":
            add("high", n, "service_down", key=svc, svc=svc, state=v.get("svc_" + svc) or "?")
    if v.get("failed", "").strip():
        add("medium", n, "failed_units", key=v["failed"].strip(), units=v["failed"].strip())
    if num("disk") >= 85:
        add("medium", n, "disk", pct=num("disk"))
    if "sshd_passwordauthentication" not in v:
        add("unknown", n, "sshd_unreadable")
    else:
        if v["sshd_passwordauthentication"] == "yes":
            add("high", n, "ssh_password")
        else:
            good(n, "ok_ssh_password")
        if v.get("sshd_permitrootlogin") == "yes":
            add("high", n, "root_password")
        elif v.get("sshd_permitrootlogin") in ("without-password", "prohibit-password"):
            add("low", n, "root_key")
    if not v.get("ufw", "").strip():
        add("unknown", n, "firewall_unknown")
    elif "inactive" in v["ufw"]:
        add("medium", n, "no_firewall")
    extra = [p for p in v.get("listen", "").split() if p not in [str(x) for x in s.get("expected_ports", [])]]
    if extra:
        add("medium", n, "extra_ports", key=",".join(extra), ports=", ".join(extra))
    if s.get("certbot") and v.get("certbot") != "active":
        add("medium", n, "no_certbot")
    if v.get("fail2ban") != "active":
        add("low", n, "no_fail2ban", n=num("authfail"))
    if s.get("backups") and num("timers") == 0:
        add("high", n, "no_backup_timer")


def check_servers():
    for s in CFG["servers"]:
        check_server(s)


# ----------------------------------------------------------------------------------------- local
def check_local():
    L = CFG["local"]
    keys = [expand(k) for k in L["ssh_keys"]]
    if not keys:  # nothing listed: every private key in ~/.ssh
        keys = [p for p in sorted(expand("~/.ssh").glob("id_*")) if p.suffix != ".pub" and p.is_file()]
    kg = ssh_tool("ssh-keygen")
    for p in keys:
        if not p.exists():
            continue
        rc, _, _ = run([kg, "-y", "-P", "", "-f", p.as_posix()], timeout=20)
        if rc == 0:
            add("high", p.name, "key_no_passphrase")
        elif rc != 127:
            good(p.name, "ok_key")
    for item in L["must_not_exist"]:
        found = glob.glob(str(ROOT / expand(item["path"])))
        if found:
            sev = item.get("severity") if item.get("severity") in SEVERITIES else "medium"
            add(sev, item["path"], "must_not_exist", reason=item.get("reason", ""), n=len(found))
    if os.name == "nt":
        for task in L["disabled_tasks"]:
            # XML output does not depend on the language of Windows.
            rc, out, _ = run(["schtasks", "/Query", "/TN", task, "/XML"], timeout=30)
            if rc == 0 and "<Enabled>false</Enabled>" not in out.replace("\x00", ""):
                add("low", task, "task_active")


# --------------------------------------------------------------------------------------- devices
def norm_mac(m):
    return "-".join(x.zfill(2) for x in re.split(r"[:-]", m.lower()))


def check_devices():
    limit = CFG["devices_max_age_days"]
    for z in CFG["devices"]:
        n = f"{z['name']} ({z['model']})" if z.get("model") else z["name"]
        note = f" ({z['note']})" if z.get("note") else ""
        if z.get("support") == "no":
            add("medium", n, "dev_unsupported", note=note)
        elif z.get("support") != "yes":
            add("unknown", n, "dev_unknown", note=note)
        for r in z.get("risks", []):
            add("medium", n, "dev_risk", key=r, risk=r)
        if z.get("support") == "yes":
            if not z.get("verified"):
                add("unknown", n, "dev_never")
            else:
                age = (TODAY - dt.date.fromisoformat(z["verified"])).days
                if age > limit:
                    add("medium", n, "dev_old", fw=z.get("firmware") or "?", age=age)
                else:
                    good(n, "ok_dev", fw=z.get("firmware") or "?", age=age)


# --------------------------------------------------------------------------------------- network
def load_network():
    if NETWORK_FILE.exists():
        try:
            return json.loads(NETWORK_FILE.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return None


PREVIOUS_NET = None
OLD_SSH = re.compile(r"dropbear_(0\.|201[0-7])|OpenSSH_[1-6]\.", re.I)


def unknown_name(mac, hostname, vendor):
    """What to call a device nobody named: its own name if it gives one, else the address that does not change."""
    return (hostname or mac) + (f" ({vendor})" if vendor else "")


def confirmed_network(net, previous):
    """Gateway and DNS servers each home network is compared with, by subnet.

    A changed value is not taken over by itself, or the warning would vanish with the next scan. It becomes
    the new reference once its finding is accepted."""
    base = dict(previous.get("confirmed") or {})
    old = base.get(net["subnet"])
    if old is None:  # first scan, or a result saved before the reference existed
        src = previous if previous.get("subnet") == net["subnet"] else {}
        old = {"gateway": src.get("gateway") or {}, "dns": (src.get("system") or {}).get("dns") or []}
    acc = accepted_now(CFG)
    gw, dns = net.get("gateway") or {}, (net.get("system") or {}).get("dns") or []
    new, was = dict(old), old["gateway"]
    gw_changed = bool(gw.get("mac") and was.get("mac") and was.get("ip") == gw.get("ip") and was["mac"] != gw["mac"])
    dns_changed = bool(dns and old["dns"] and sorted(old["dns"]) != sorted(dns))
    if gw.get("mac") and (not gw_changed or f"network|@home_network|net_gw_changed|{gw['mac']}" in acc):
        new["gateway"] = gw
    if dns and (not dns_changed or f"network|@home_network|net_dns_changed|{','.join(sorted(dns))}" in acc):
        new["dns"] = dns
    base[net["subnet"]] = new
    return base, old, gw_changed, dns_changed


def check_network():
    """Scan the home network and judge what was seen. Away from home the previous result stays."""
    global PREVIOUS_NET
    PREVIOUS_NET = load_network()
    try:
        net = netscan.scan(CFG, PREVIOUS_NET)
    except netscan.NotHome:
        SKIPPED.add("network")
        return
    net["confirmed"], confirmed, gw_changed, dns_changed = confirmed_network(net, PREVIOUS_NET or {})
    REPORTS.mkdir(exist_ok=True)
    NETWORK_FILE.write_text(json.dumps(net, ensure_ascii=False, indent=1), encoding="utf-8")
    known = {norm_mac(d["mac"]): d for d in CFG["known_devices"] if re.fullmatch(RE_MAC, d.get("mac", ""))}
    unknown, present = 0, set()
    # An unknown device that is switched off for a while is still unknown: keep reporting it for a week,
    # so a phone that sleeps does not look resolved today and new tomorrow.
    limit = (dt.datetime.now() - dt.timedelta(days=7)).strftime("%Y-%m-%d %H:%M")
    here = {h["mac"] for h in net["hosts"]}
    for mac, e in sorted((net.get("seen") or {}).items()):
        if mac not in here and mac not in known and e.get("last", "") >= limit:
            unknown += 1
            add("medium", unknown_name(mac, e.get("name", ""), e.get("vendor", "")), "net_unknown_dev", key=mac, mac=mac,
                ip=e.get("ip") or "IPv6", vendor=e.get("vendor") or "?", last=e["last"])
    servers = [x["server"] for x in net.get("dhcp") or []]
    if len(servers) > 1:
        add("high", "@home_network", "net_dhcp_many", key=",".join(servers), servers=", ".join(servers))
    elif servers:
        good("@home_network", "ok_dhcp", server=servers[0])
    else:
        add("unknown", "@home_network", "net_dhcp_unknown")
    if gw_changed:
        old_gw, gw = confirmed["gateway"], net["gateway"]
        add("high", "@home_network", "net_gw_changed", key=gw["mac"], ip=gw["ip"], old=old_gw["mac"], new=gw["mac"])
    if dns_changed:
        old_dns, dns = confirmed["dns"], net["system"]["dns"]
        add("medium", "@home_network", "net_dns_changed", key=",".join(sorted(dns)), old=", ".join(old_dns), new=", ".join(dns))
    for h in net["hosts"]:
        mac, ip = h["mac"], h["ip"]
        d = known.get(mac)
        who = d["name"] if d else unknown_name(mac, h["hostname"], h["vendor"])
        hit = lambda sev, msg, key="", **kw: add(sev, who, msg, key=f"{mac}{key}", mac=mac, ip=ip, **{"maker": h["vendor"], **kw})
        if not d:
            unknown += 1
            hit("medium", "net_unknown_dev", vendor=h["vendor"] or "?", private="@" if h["private_mac"] else "", last=net["date"])
            present.add(mac)
        ports = set(h["ports"])
        if 23 in ports:
            hit("high", "net_telnet")
        if 21 in ports:
            hit("medium", "net_ftp")
        if 7547 in ports:
            hit("medium", "net_tr069")
        if h["smb1"]:
            hit("medium", "net_smb1")
        if 2000 in ports:
            hit("low", "net_btest")
        if 80 in ports and not ports & {443, 8443}:
            hit("low", "net_http_admin")
        if h.get("upnp") and h["upnp"]["igd"]:
            hit("medium", "net_upnp_igd")
        banner = h["banner"].get("22", "")
        if OLD_SSH.search(banner):
            hit("medium", "net_old_ssh", banner=banner[:40])
        for port, info in h["http"].items():
            m = re.search(r"Apache/(1\.|2\.[0-2]\.)|OpenSSL/0\.|lighttpd/1\.[0-3]\.|nginx/(0\.|1\.[0-9]\.)", info.get("server", ""))
            if m:
                hit("medium", "net_old_web", key=port, server=info["server"][:60])
    if net["hosts"] and not unknown:
        good("@home_network", "ok_net_known", n=len(net["hosts"]))
    mine = set(CFG["wifi_networks"])
    own = [w for w in net["wifi"] if w["ssid"] in mine]
    for w in own:
        if w["security"] == "open":
            add("high", w["ssid"], "wifi_open", key=w["bssid"])
        elif w["security"] in ("wep", "weak"):
            add("medium", w["ssid"], "wifi_weak", key=w["bssid"], auth=f"{w['auth']} / {w['enc']}")
    macs = [m.split("-") for m in known]
    for w in own if macs else []:
        # A transmitter of your own network name should be one of your devices: radios differ from the
        # device address by a byte or two, so four matching bytes are enough.
        b = w["bssid"].split("-")
        if not any(sum(x == y for x, y in zip(b, m)) >= 4 for m in macs):
            add("medium", w["ssid"], "wifi_twin", key=w["bssid"], bssid=w["bssid"], channel=w["channel"] or "?")
    g24 = sorted({(w["channel"], w["ssid"]) for w in own if w["band"].startswith("2.4") and w["channel"]})
    for i, (c1, s1) in enumerate(g24):
        for c2, s2 in g24[i + 1:]:
            if 0 < abs(c1 - c2) < 5:
                add("low", "@wifi", "wifi_overlap", key=f"{s1}|{s2}", a=s1, ca=c1, b=s2, cb=c2)
    if own and all(w["security"] == "ok" for w in own):
        good("@wifi", "ok_wifi", n=len({w["ssid"] for w in own}))
    if mine and not own:
        add("unknown", "@wifi", "wifi_not_seen" if net["wifi"] else "wifi_unknown")


# ---------------------------------------------------------------------------------------- report
STEPS = {"web": lambda scan: (check_sites(), check_domains()), "code": lambda scan: check_code(),
         "server": lambda scan: check_servers(), "local": lambda scan: check_local(),
         "devices": lambda scan: check_devices(), "network": lambda scan: check_network()}


def load_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return {"parts": {}}


def load_history():
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return []


def totals(state, cfg, stamp):
    """One history point: open findings by severity over all parts, as of the given run."""
    acc = accepted_now(cfg)
    rows = [f for st in state["parts"].values() for f in st["findings"]]
    out = {"date": stamp, **{s: sum(1 for f in rows if f["sev"] == s and f["key"] not in acc) for s in SEVERITIES}}
    out["accepted"] = sum(1 for f in rows if f["key"] in acc)
    out["ok"] = sum(len(st["ok"]) for st in state["parts"].values())
    return out


def run_audit(parts=None, scan=False, progress=None, lang=None):
    """Run the given parts, merge them into reports/state.json and return (state, markdown path)."""
    global CFG, ROOT, TODAY, PART
    parts = [p for p in (parts or PARTS) if p in PARTS]
    CFG = load_config()
    ROOT = expand(CFG["root"]) if CFG["root"] else Path.home()
    TODAY = dt.date.today()
    findings.clear()
    ok.clear()
    SKIPPED.clear()
    state = load_state()
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    for p in parts:
        PART = p
        if progress:
            progress(p)
        n0, k0 = len(findings), len(ok)
        try:
            STEPS[p](scan)
        except Exception as e:  # one broken part must not hide the others
            add("unknown", "@audit", "part_failed", err=f"{type(e).__name__}: {e}")
        if p in SKIPPED:
            continue
        cur = findings[n0:]
        prev = state["parts"].get(p)
        old = {f["key"]: f.get("first_seen") or prev["date"][:10] for f in prev["findings"]} if prev else None
        for f in cur:
            f["new"] = old is not None and f["key"] not in old
            f["first_seen"] = (old or {}).get(f["key"]) or TODAY.isoformat()
        now = {f["key"] for f in cur}
        cur.sort(key=lambda f: (SEVERITIES.index(f["sev"]), f["subject"]))
        state["parts"][p] = {
            "date": stamp, "previous": prev["date"] if prev else None, "findings": cur, "ok": ok[k0:],
            "resolved": [f for f in prev["findings"] if f["key"] not in now] if prev else [],
        }
    REPORTS.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    history = (load_history() + [totals(state, CFG, stamp)])[-200:]
    HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=1), encoding="utf-8")
    path = REPORTS / f"audit-{TODAY.isoformat()}.md"
    path.write_text(markdown(view(state, CFG, lang or CFG["language"]), parts, lang or CFG["language"]), encoding="utf-8")
    return state, path


def accepted_now(cfg):
    """Accepted risks that are still valid, by finding key."""
    today = dt.date.today().isoformat()
    return {a["key"]: a for a in cfg.get("accepted", []) if not a.get("until") or a["until"] >= today}


def view(state, cfg, lang):
    """The state with texts in the given language and accepted risks split from open findings."""
    acc = accepted_now(cfg)

    models = {d["name"]: d.get("model", "") for d in cfg.get("devices", [])}
    notes = {d["name"]: d.get("note", "") for d in cfg.get("known_devices", [])}

    def howto(f):
        hay = " ".join([str(f["params"].get("maker", "")), f["subject"], models.get(f["subject"], ""), notes.get(f["subject"], "")])
        for code in (lang, "en"):
            for rx, text in LANGS.get(code, {}).get("howto", {}).get(f["msg"], []):
                if re.search(rx, hay, re.I):
                    return text
        return ""

    def show(f):
        subject = f["subject"]
        if subject.startswith("@"):
            subject = tr(lang, "subjects", subject[1:]) or subject[1:]
        out = {"part": f["part"], "subject": subject, "msg": f["msg"],
               "text": (tr(lang, "msg", f["msg"], f["params"]) or f["msg"]).strip()}
        if "sev" in f:
            out.update(sev=f["sev"], key=f["key"], mac=f["params"].get("mac", ""), new=f.get("new", False), first_seen=f.get("first_seen", ""),
                       advice=tr(lang, "advice", f["msg"]) or "", how=howto(f), accepted=acc.get(f["key"]))
        return out

    parts = {}
    for p, st in state["parts"].items():
        rows = [show(f) for f in st["findings"]]
        parts[p] = {"date": st["date"], "previous": st["previous"],
                    "findings": [f for f in rows if not f["accepted"]],
                    "accepted": [f for f in rows if f["accepted"]],
                    "ok": [show(o) for o in st["ok"]], "resolved": [show(f) for f in st["resolved"]]}
    return {"parts": parts}


def markdown(v, parts, lang):
    t = lambda k, **kw: tr(lang, "report", k, kw) or k
    sev_name = lambda s: tr(lang, "sev", s) or s
    part_name = lambda p: tr(lang, "parts", p) or p
    parts = [p for p in parts if p in v["parts"]]
    rows = sorted((f for p in parts for f in v["parts"][p]["findings"]), key=lambda f: (SEVERITIES.index(f["sev"]), f["part"], f["subject"]))
    cell = lambda s: str(s).replace("|", "\\|")
    L = [f"# {t('title')} {TODAY.isoformat()}", "", t("scope", parts=", ".join(part_name(p) for p in parts)), "",
         f"| {t('severity')} | {t('count')} |", "|---|---|"]
    L += [f"| {sev_name(s)} | {sum(1 for f in rows if f['sev'] == s)} |" for s in SEVERITIES] + [""]
    if any(v["parts"][p]["previous"] for p in parts):
        L += [f"## {t('changes')}", ""]
        L += [f"- {t('new')}: {f['subject']} – {f['text']}" for f in rows if f["new"]] or [f"- {t('no_new')}"]
        L += [f"- {t('resolved')}: {f['subject']} – {f['text']}" for p in parts for f in v["parts"][p]["resolved"]] + [""]
    for s in SEVERITIES:
        sel = [f for f in rows if f["sev"] == s]
        if sel:
            L += [f"## {sev_name(s)}", "", f"| {t('part')} | {t('what')} | {t('finding')} | {t('advice')} |", "|---|---|---|---|"]
            L += [f"| {part_name(f['part'])} | {cell(f['subject'])} | {cell(f['text'])} | {cell((f['advice'] + ' ' + f.get('how', '')).strip())} |" for f in sel] + [""]
    acc = [f for p in parts for f in v["parts"][p]["accepted"]]
    if acc:
        L += [f"## {t('accepted')}", ""]
        L += [f"- {f['subject']} – {f['text']} ({f['accepted'].get('note', '')}"
              + (f"; {t('until')} {f['accepted']['until']}" if f["accepted"].get("until") else "") + ")" for f in acc] + [""]
    L += [f"## {t('ok')}", ""] + [f"- {o['subject']}: {o['text']}" for p in parts for o in v["parts"][p]["ok"]] + [""]
    net = load_network() if "network" in parts else None
    if net:
        names = {norm_mac(d["mac"]): d["name"] for d in CFG.get("known_devices", []) if re.fullmatch(RE_MAC, d.get("mac", ""))}
        L += [f"## {t('net_title')} ({net['date']}, {net['subnet']})", "",
              f"| {t('net_device')} | {t('net_address')} | MAC | {t('net_maker')} | {t('net_services')} |", "|---|---|---|---|---|"]
        L += [f"| {cell(names.get(h['mac']) or t('net_unknown'))} | {h['ip'] or '–'} | {h['mac']} | {cell(h['vendor'] or '–')} | "
              f"{', '.join(f'{p} {netscan.PORTS.get(p, chr(63))}' for p in h['ports']) or '–'} |" for h in net["hosts"]] + [""]
        if net["wifi"]:
            L += [f"| Wi-Fi | {t('net_channel')} | {t('net_security')} |", "|---|---|---|"]
            L += [f"| {cell(w['ssid'] or '–')} ({w['bssid']}) | {w['band']} / {w['channel'] or '–'} | {cell(w['auth'])} / {cell(w['enc'])} |" for w in net["wifi"]] + [""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="On-demand, read-only security audit of your own sites, code, servers and devices.")
    ap.add_argument("--only", nargs="+", choices=PARTS, metavar="PART", help="run only these parts: " + ", ".join(PARTS))
    ap.add_argument("--network", action="store_true", help=argparse.SUPPRESS)  # kept for old command lines; the network is a part now
    ap.add_argument("--lang", choices=sorted(LANGS), help="report language")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not CONFIG_FILE.exists():
        print("config.json not found: copy config.example.json to config.json, or set things up in the panel (panel.py).", file=sys.stderr)
        return 2
    parts = a.only or PARTS
    state, path = run_audit(parts, a.network, lambda p: print(f"... {p}", file=sys.stderr, flush=True), a.lang)
    lang = a.lang or CFG["language"]
    print(markdown(view(state, CFG, lang), parts, lang))
    print(f"\n{path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
