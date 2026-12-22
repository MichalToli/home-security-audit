"""Scan of the home network for the security audit.

Finds the devices in the local /24, their open management and sharing ports, what they announce
over UPnP and, on Windows, the Wi-Fi networks in range. Read-only: it connects and listens, it
never logs in anywhere and never tries a password. It refuses to run outside the networks listed
as "home_networks" in config.json. Standard library only.
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import socket
import struct
import subprocess
import time

PORTS = {21: "ftp", 22: "ssh", 23: "telnet", 53: "dns", 80: "http", 139: "netbios", 443: "https", 445: "smb",
         515: "lpd", 554: "rtsp", 631: "ipp", 2000: "bandwidth-test", 5000: "upnp", 7547: "tr-069",
         8001: "http-alt", 8080: "http-alt", 8291: "winbox", 8443: "https-alt", 9001: "media",
         9100: "raw-print", 37777: "dvr"}
HTTP_PORTS = (80, 8080, 8001, 5000)

# A few common makers by the first three bytes of the address. Extend with "oui" in config.json.
OUI = {
    "ubiquiti": "80-2a-a8 44-d9-e7 f0-9f-c2 fc-ec-da 74-83-c2 78-8a-20 24-a4-3c 04-18-d6 b4-fb-e4",
    "MikroTik": "e4-8d-8c 4c-5e-0c 64-d1-54 cc-2d-e0 6c-3b-6b d4-ca-6d 00-0c-42",
    "Raspberry Pi": "b8-27-eb dc-a6-32 e4-5f-01",
    "Synology": "00-11-32",
    "Espressif": "24-0a-c4 30-ae-a4 5c-cf-7f a0-20-a6 ec-fa-bc",
    "Philips Hue": "00-17-88",
    "Zyxel": "50-67-f0",
    "TP-Link": "60-32-b1 48-22-54 50-c7-bf f4-f2-6d 14-cc-20",
    "LG": "40-2f-86",
}
OUI = {p: ("Ubiquiti" if k == "ubiquiti" else k) for k, v in OUI.items() for p in v.split()}
RE_MAC = re.compile(r"\b[0-9a-f]{1,2}(?:[:-][0-9a-f]{1,2}){5}\b")
NOWIN = {"creationflags": 0x08000000} if os.name == "nt" else {}


class NotHome(Exception):
    """This computer has no address in any of the home networks."""


def norm_mac(m):
    return "-".join(x.zfill(2) for x in re.split(r"[:-]", m.strip().lower()))


def run(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL, **NOWIN)
        return r.stdout.decode("utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return ""


def local_addresses(prefixes):
    """IPv4 addresses of this computer that lie in a home network."""
    ips = set()
    try:
        ips.update(i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET))
    except OSError:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("192.0.2.1", 9))  # no packet is sent: this only asks the system for the outgoing address
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    return sorted(ip for ip in ips if any(ip.startswith(p) for p in prefixes))


def ping(ip):
    cmd = ["ping", "-n", "1", "-w", "800", ip] if os.name == "nt" else ["ping", "-c", "1", "-W", "1", ip]
    try:
        subprocess.run(cmd, capture_output=True, timeout=4, stdin=subprocess.DEVNULL, **NOWIN)
    except (OSError, subprocess.TimeoutExpired):
        pass


def arp_table(prefix):
    out = {}
    for line in run(["arp", "-a"]).lower().splitlines():
        ip = re.search(r"\b(\d+\.\d+\.\d+\.\d+)\b", line)
        mac = RE_MAC.search(line.replace(ip.group(1), "") if ip else "")
        if ip and mac and ip.group(1).startswith(prefix) and not ip.group(1).endswith(".255"):
            m = norm_mac(mac.group())
            if not m.startswith(("ff-ff", "01-00", "00-00-00-00")):
                out[m] = ip.group(1)
    return out


def ipv6_neighbours():
    """Link-local neighbours on Windows: devices behind a wireless bridge often show up only here."""
    if os.name != "nt":
        return set()
    macs = set()
    for line in run(["netsh", "interface", "ipv6", "show", "neighbors"]).lower().splitlines():
        mac = RE_MAC.search(line.split()[-2] if len(line.split()) >= 3 else "")
        if line.strip().startswith("fe80") and mac:
            m = norm_mac(mac.group())
            if not m.startswith(("33-33", "00-00-00")):
                macs.add(m)
    return macs


def is_open(ip, port, timeout=0.5):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        return s.connect_ex((ip, port)) == 0
    except OSError:
        return False
    finally:
        s.close()


def talk(ip, port, send=None, size=4096, timeout=2.0):
    try:
        with socket.create_connection((ip, port), timeout=timeout) as s:
            s.settimeout(timeout)
            if send:
                s.sendall(send)
            data = b""
            try:
                while len(data) < size:
                    chunk = s.recv(size - len(data))
                    if not chunk:
                        break
                    data += chunk
                    if not send:
                        break
            except OSError:  # a server that keeps the connection open: what came so far is the answer
                pass
            return data
    except OSError:
        return b""


def clean(text, limit=80):
    return re.sub(r"[^\x20-\x7e\u00a0-\u024f]", "", text).strip()[:limit]


def http_info(ip, port):
    raw = talk(ip, port, f"GET / HTTP/1.0\r\nHost: {ip}\r\nUser-Agent: home-audit\r\n\r\n".encode()).decode("utf-8", errors="replace")
    server = re.search(r"(?im)^server:\s*(.+)$", raw)
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw)
    return {"server": clean(server.group(1)) if server else "", "title": clean(title.group(1)) if title else ""}


def netbios_name(ip, timeout=1.0):
    """The name a Windows computer, NAS or TV gives itself (NetBIOS node status), or ""."""
    query = os.urandom(2) + b"\x00\x00\x00\x01" + b"\0" * 6 + b"\x20CK" + b"A" * 30 + b"\x00\x00\x21\x00\x01"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(timeout)
            s.sendto(query, (ip, 137))
            data = s.recvfrom(1024)[0]
    except OSError:
        return ""
    if len(data) < 57 or data[:2] != query[:2]:
        return ""
    for i in range(data[56]):
        e = data[57 + i * 18:75 + i * 18]
        if len(e) == 18 and e[15] == 0 and not e[16] & 0x80:  # the unique workstation name, not a group
            return clean(e[:15].decode("ascii", errors="replace").strip())
    return ""


def smb1(ip):
    """True if the device still accepts the old SMB1 dialect (negotiation only, no login)."""
    head = b"\xffSMB\x72" + b"\0" * 4 + b"\x18" + b"\x01\x28" + b"\0" * 12 + b"\0\0" + b"\xfe\xff" + b"\0\0" + b"\0\0"
    dialect = b"\x02NT LM 0.12\x00"
    msg = head + b"\x00" + struct.pack("<H", len(dialect)) + dialect
    data = talk(ip, 445, b"\0" + struct.pack(">I", len(msg))[1:] + msg, size=256)
    return len(data) >= 39 and data[4:8] == b"\xffSMB" and data[36] >= 1 and data[37:39] != b"\xff\xff"


def ssdp(local_ip, wait=3.0):
    """What answers a UPnP search: {ip: {"server": text, "igd": bool}}."""
    found = {}
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind((local_ip, 0))
        s.settimeout(0.5)
        for st in ("upnp:rootdevice", "urn:schemas-upnp-org:device:InternetGatewayDevice:1"):
            s.sendto(("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\n"
                      f"ST: {st}\r\n\r\n").encode(), ("239.255.255.250", 1900))
        end = time.time() + wait
        while time.time() < end:
            try:
                data, addr = s.recvfrom(2048)
            except socket.timeout:
                continue
            text = data.decode("utf-8", errors="replace")
            d = found.setdefault(addr[0], {"server": "", "igd": False})
            m = re.search(r"(?im)^server:\s*(.+)$", text)
            if m and not d["server"]:
                d["server"] = clean(m.group(1))
            if "InternetGatewayDevice" in text:
                d["igd"] = True
        s.close()
    except OSError:
        pass
    return found


def system_network(local_ip):
    """Gateway, DNS and DHCP server this computer uses on the home adapter (Windows only)."""
    if os.name != "nt":
        return {}
    out = run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
               "Get-CimInstance Win32_NetworkAdapterConfiguration -Filter 'IPEnabled=true' | "
               "Select-Object IPAddress,DefaultIPGateway,DNSServerSearchOrder,DHCPServer | ConvertTo-Json -Compress"], timeout=40)
    try:
        rows = json.loads(out)
    except ValueError:
        return {}
    for r in rows if isinstance(rows, list) else [rows]:
        if local_ip in (r.get("IPAddress") or []):
            v4 = lambda xs: [x for x in (xs or []) if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", x)]
            return {"gateway": (v4(r.get("DefaultIPGateway")) or [""])[0], "dns": v4(r.get("DNSServerSearchOrder")), "dhcp": r.get("DHCPServer") or ""}
    return {}


def dhcp_probe(local_ip, wait=4.0):
    """Ask who hands out addresses: one DISCOVER with a made-up client address, no address is taken.

    Returns the answering servers, or None where the system does not let us listen for the answers."""
    xid = os.urandom(4)
    mac = bytes([0x02]) + os.urandom(5)  # locally administered: it cannot collide with a real device
    msg = (b"\x01\x01\x06\x00" + xid + b"\x00\x00\x80\x00" + b"\0" * 16 + mac + b"\0" * 10 + b"\0" * 192
           + b"\x63\x82\x53\x63" + b"\x35\x01\x01" + b"\x37\x03\x01\x03\x06" + b"\xff")
    servers = {}
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.bind((local_ip if os.name == "nt" else "", 68))
        s.settimeout(0.5)
        s.sendto(msg, ("255.255.255.255", 67))
    except OSError:
        return None
    end = time.time() + wait
    while time.time() < end:
        try:
            data, addr = s.recvfrom(2048)
        except socket.timeout:
            continue
        except OSError:
            break
        if len(data) < 244 or data[0] != 2 or data[4:8] != xid:
            continue
        opt, i = {}, 240
        while i + 1 < len(data) and data[i] != 255:
            if data[i] == 0:
                i += 1
                continue
            opt[data[i]] = data[i + 2:i + 2 + data[i + 1]]
            i += 2 + data[i + 1]
        ips = lambda b: [socket.inet_ntoa(b[k:k + 4]) for k in range(0, len(b) - 3, 4)]
        sid = (ips(opt.get(54, b"")) or [addr[0]])[0]
        servers[sid] = {"server": sid, "router": (ips(opt.get(3, b"")) or [""])[0], "dns": ips(opt.get(6, b""))}
    s.close()
    return sorted(servers.values(), key=lambda x: x["server"])


def wifi_rescan():
    """Ask Windows for a fresh Wi-Fi scan; without it netsh returns a cached list."""
    try:
        import ctypes
        from ctypes import wintypes
        api = ctypes.WinDLL("wlanapi.dll")
        handle, ver, lst = wintypes.HANDLE(), wintypes.DWORD(), ctypes.c_void_p()
        if api.WlanOpenHandle(2, None, ctypes.byref(ver), ctypes.byref(handle)):
            return
        if api.WlanEnumInterfaces(handle, None, ctypes.byref(lst)) == 0 and lst.value:
            count = ctypes.cast(lst, ctypes.POINTER(wintypes.DWORD))[0]
            if count:
                guid = ctypes.c_void_p(lst.value + 8)  # header is two DWORDs, then the first interface GUID
                api.WlanScan(handle, guid, None, None, None)
            api.WlanFreeMemory(lst)
        api.WlanCloseHandle(handle, None)
        time.sleep(5)
    except Exception:
        pass


def wifi_networks():
    """Networks in range as Windows sees them. Parsed by line position and value shape, not by label language."""
    if os.name != "nt":
        return []
    wifi_rescan()
    nets, ssid, after = [], None, 0
    for line in run(["netsh", "wlan", "show", "networks", "mode=bssid"]).splitlines():
        if ":" not in line:
            continue
        key, val = (x.strip() for x in line.split(":", 1))
        if re.fullmatch(r"SSID \d+", key):
            ssid, after = {"ssid": val, "auth": "", "enc": ""}, 0
            continue
        if ssid is None:
            continue
        after += 1
        if re.fullmatch(r"BSSID \d+", key):
            nets.append({**ssid, "bssid": norm_mac(val), "signal": None, "band": "", "channel": None})
            after = 99
        elif after == 2:
            ssid["auth"] = val
        elif after == 3:
            ssid["enc"] = val
        elif nets and nets[-1]["ssid"] == ssid["ssid"]:
            cur = nets[-1]
            if val.endswith("%") and cur["signal"] is None:
                cur["signal"] = int(val[:-1])
            elif "GHz" in val and not cur["band"]:
                cur["band"] = val.replace(" ", "")
            elif key.lower().startswith(("channel", "kan")) and val.isdigit() and cur["channel"] is None:
                cur["channel"] = int(val)
    for n in nets:  # the SSID block is filled in after its first BSSID line was copied
        src = next((x for x in nets if x["ssid"] == n["ssid"] and x["auth"]), n)
        n["auth"], n["enc"] = src["auth"], src["enc"]
        a, e = n["auth"].lower(), n["enc"].lower()
        n["security"] = ("open" if a.startswith(("open", "otev")) and "wep" not in e else "wep" if "wep" in e
                         else "weak" if "tkip" in e or a.startswith("wpa-") else "ok")
    return nets


def scan(cfg, previous=None):
    """Scan the home network this computer is in. Raises NotHome anywhere else."""
    mine = local_addresses(cfg.get("home_networks") or [])
    if not mine:
        raise NotHome()
    local = mine[0]
    prefix = local.rsplit(".", 1)[0] + "."
    targets = [prefix + str(i) for i in range(1, 255) if prefix + str(i) != local]
    with cf.ThreadPoolExecutor(64) as pool:
        list(pool.map(ping, targets))
    dhcp = dhcp_probe(local)
    table = arp_table(prefix)
    # One device can answer under two addresses for one IP (a range extender shows its own and a rewritten one):
    # keep the one you named, else the factory one, and remember the other as an alias.
    named = {norm_mac(d.get("mac", "")) for d in cfg.get("known_devices") or [] if d.get("mac")}
    aliases, by_ip = {}, {}
    for mac, ip in table.items():
        by_ip.setdefault(ip, []).append(mac)
    for ip, macs in by_ip.items():
        if len(macs) > 1:
            macs.sort(key=lambda m: (m not in named, m[1] in "26ae", m))
            aliases[macs[0]] = macs[1:]
            for m in macs[1:]:
                del table[m]
    v6 = ipv6_neighbours() - set(table) - {m for ms in aliases.values() for m in ms}
    upnp = ssdp(local)

    ips = sorted(table.values(), key=lambda ip: int(ip.rsplit(".", 1)[1]))
    with cf.ThreadPoolExecutor(128) as pool:
        probes = [(ip, p) for ip in ips for p in PORTS]
        opened = [x for x, yes in zip(probes, pool.map(lambda x: is_open(*x), probes)) if yes]
    ports = {ip: sorted(p for i, p in opened if i == ip) for ip in ips}

    def names(ip):
        try:
            name = socket.gethostbyaddr(ip)[0]
        except OSError:
            name = ""
        return name if name and name != ip else netbios_name(ip)
    pool = cf.ThreadPoolExecutor(32)
    futures = {ip: pool.submit(names, ip) for ip in ips}
    cf.wait(futures.values(), timeout=6)
    pool.shutdown(wait=False)

    vendors = {**OUI, **{norm_mac(k + "-00-00-00")[:8]: v for k, v in (cfg.get("oui") or {}).items()}}
    hosts = []
    for mac, ip in sorted(table.items(), key=lambda kv: int(kv[1].rsplit(".", 1)[1])):
        f = futures[ip]
        h = {"ip": ip, "mac": mac, "vendor": vendors.get(mac[:8], ""), "private_mac": mac[1] in "26ae",
             "hostname": f.result() if f.done() else "", "ports": ports[ip], "http": {}, "banner": {},
             "smb1": False, "upnp": upnp.get(ip), "aliases": aliases.get(mac, [])}
        for p in HTTP_PORTS:
            if p in h["ports"]:
                h["http"][str(p)] = http_info(ip, p)
        for p in (21, 22):
            if p in h["ports"]:
                h["banner"][str(p)] = clean(talk(ip, p, size=120).decode("utf-8", errors="replace").split("\n")[0])
        if 445 in h["ports"]:
            h["smb1"] = smb1(ip)
        hosts.append(h)
    hosts += [{"ip": "", "mac": m, "vendor": vendors.get(m[:8], ""), "private_mac": m[1] in "26ae", "hostname": "",
               "ports": [], "http": {}, "banner": {}, "smb1": False, "upnp": None} for m in sorted(v6)]

    result = {"date": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "local_ip": local, "subnet": prefix + "0/24",
              "hosts": hosts, "wifi": wifi_networks(), "previous": None, "changes": None,
              "seen": dict((previous or {}).get("seen") or {}), "dhcp": dhcp, "system": system_network(local)}
    gw = result["system"].get("gateway") or (dhcp[0]["router"] if dhcp else "")
    result["gateway"] = {"ip": gw, "mac": next((m for m, ip in table.items() if ip == gw), "")}
    for ms in aliases.values():  # a second address of a device already listed is not a device of its own
        for m in ms:
            result["seen"].pop(m, None)
    for h in hosts:  # when each address was first and last seen, kept across scans
        e = result["seen"].setdefault(h["mac"], {"first": result["date"]})
        e["last"] = result["date"]
        if h["ip"]:
            e["ip"] = h["ip"]
        if h["hostname"]:
            e["name"] = h["hostname"]
        if h["vendor"]:
            e["vendor"] = h["vendor"]
    if previous and previous.get("hosts") is not None:
        old = {h["mac"]: h for h in previous["hosts"]}
        new = {h["mac"]: h for h in hosts}
        result["previous"] = previous.get("date")
        result["changes"] = {
            "new": [m for m in new if m not in old],
            "gone": [{"mac": m, "ip": old[m].get("ip", "")} for m in old if m not in new],
            "ports_opened": [{"mac": m, "ports": sorted(set(new[m]["ports"]) - set(old[m]["ports"]))}
                             for m in new if m in old and set(new[m]["ports"]) - set(old[m]["ports"])],
            "ports_closed": [{"mac": m, "ports": sorted(set(old[m]["ports"]) - set(new[m]["ports"]))}
                             for m in new if m in old and old[m].get("ip") and new[m].get("ip") and set(old[m]["ports"]) - set(new[m]["ports"])],
        }
    return result
