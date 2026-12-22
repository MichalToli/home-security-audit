# Home Security Audit

*Česky: [README.cs.md](README.cs.md)*

An on-demand security check for the things you run yourself: a few websites, some repositories, a small server, a router and a NAS at home. You click **Run**, it reads what it can, and it tells you where patches are missing and where the risks are.

It is not a monitoring system. Nothing runs in the background, nothing is installed on your servers, and nothing is changed anywhere: the audit only reads.

- Python 3.9+ standard library only, no packages to install
- written for Windows, Linux and macOS; tested on Windows only so far
- a local panel in the browser, or the command line
- Czech and English; a new language is one JSON file

## What it does and what it does not

**It does:**

- go through your websites, repositories, server, computer and home network and look for known, common mistakes: missing patches, open services, weak settings, passwords forgotten in code;
- explain every finding in plain language, give it a severity and say what to do about it;
- remember the previous run and show what is new and what got resolved;
- draw a map of your home network and point out devices you do not know.

**It does not:**

- fix or change anything; it only reads;
- log in anywhere or try any passwords;
- run in the background or watch anything permanently;
- send your data to the author or anyone else, see [Nothing is sent anywhere](#nothing-is-sent-anywhere);
- replace a professional penetration test.

![Example home network map with made-up data](docs/img/example-network-map.png)

*An example network map with made-up data. The panel draws the same kind of map from your settings.*

## The guide

The tool comes with a [home network security guide](docs/en/README.md): eight chapters on how we went through and secured one real home network (mapping it, the router firewall, unneeded services, firmware updates, unsupported devices, linking two buildings). It works without the tool too. If you do not want to read it all, there is a [one-page checklist](docs/en/checklist.md).

## What it checks

| Part | Checks |
|---|---|
| Websites and domains | availability, certificate expiry, redirect to HTTPS, security headers, publicly reachable sensitive files (`/.env`, `/.git/HEAD`, …), DMARC, domain expiry |
| Code and libraries | secrets in the whole git history, sensitive files tracked in git, vulnerable npm packages (runtime and development separately) |
| Servers | over SSH: pending (security) updates, pending restart, automatic updates, end of OS support, services, failed systemd units, disk, SSH settings, firewall, listening ports, certbot, fail2ban, backup timer |
| This computer | SSH keys without a passphrase, files that should not exist (unencrypted dumps, password notes), scheduled tasks that should be disabled |
| Devices | whether the vendor still ships patches, when you last verified the firmware |
| Home network | a scan of your own network: unknown devices, Telnet, FTP, SMB1, TR-069 remote management, UPnP that opens ports, old software in web management and SSH, security and channel overlap of your own Wi-Fi, a foreign transmitter with your network name, a second DHCP server, a changed gateway or DNS servers, changes since the last scan |

The overview shows the number of open findings, their split by severity, how the count developed over the past runs, and how long each finding has been open.

Every finding has a severity (high, medium, low, unknown), a short advice, and is compared with the previous run, so you see what is new and what got resolved. A finding you decide to live with can be marked as an **accepted risk** with a note and an optional end date.

## How to use it

You need nothing but Python, and no account.

1. **Install Python 3.9 or newer** from [python.org](https://www.python.org/downloads/). On Windows tick "Add python.exe to PATH" during the installation. Linux and macOS usually have Python already.
2. **Download the project:** on the repository page use the green **Code → Download ZIP** button and unpack the archive. If you use git:

   ```
   git clone https://github.com/MichalToli/home-security-audit.git
   cd home-security-audit
   ```

3. **Start the panel:** on Windows double-click `start-panel.bat`; on Linux and macOS run `./start-panel.sh`. Or from anywhere, `python panel.py`. The browser opens `http://127.0.0.1:8777`. Keep the terminal window open while you use the panel.
4. **Fill in Settings.** On the first start it opens by itself. Enter only what applies to you; parts you leave empty are skipped. No passwords or keys are entered anywhere, only addresses and paths.
   - To check the home network, it is enough to fill in "Home network address prefixes", for example `192.168.1.`. The scan only runs in that network.
5. **Run the audit** with **Run the whole audit** on the Overview page. It takes minutes; the network scan alone about 20 seconds.
6. **Go through the findings**, most severe first. Click a finding to see what it means and what to do. Mark what you decide to live with as an accepted risk.
7. **Repeat in a month** or after every change. The panel shows what is new and what is gone.

Do not open `panel.html` directly; the buttons need the program behind them.

### Command line

```
python audit.py                     # everything
python audit.py --only web server   # selected parts: web, code, server, local, devices, network
python audit.py --lang en           # report language
```

The command line needs a `config.json`: create it in the panel, or copy `config.example.json` and edit it.

## Nothing is sent anywhere

The tool has no server, account, sign-up, telemetry or usage statistics. The author does not learn that you use it, or what it found.

- **The panel runs on your computer only** (`127.0.0.1`). It cannot be reached from another computer or from the internet.
- **Settings and results are plain files** in the project folder: `config.json` (what you run) and `reports/` (what was found). They are not uploaded anywhere. Delete the folder and everything is gone.
- **The panel loads nothing from the internet:** no fonts, scripts or images from other servers. It works offline.
- **The home network scan stays in the home network.** It only contacts devices in your own network.
- **Secret values are never printed or stored;** the audit only reports the kind of secret and the file.

What does leave your computer during an audit, and only for the parts you set up yourself:

- requests to **your own** sites and an SSH session to **your own** servers,
- DNS queries for your domains and a lookup of their expiry date at the public service `rdap.org` (only the domain name is sent),
- `npm audit`, which sends the names and versions of your dependencies to the npm registry.

If you only check the home network, nothing is sent outside it.

The code is open and has no dependencies, so you can verify this: it is three Python files and one HTML file.

`config.json` and `reports/` are listed in `.gitignore`. Do not commit them, and do not paste them into public issues: together they are a map of your weak spots.

## Requirements for the optional parts

- **Code:** `git`, and `npm` for the library check.
- **Servers:** an SSH client and key-based login. The server fingerprint must already be in `known_hosts`; the audit never accepts an unknown fingerprint by itself. Update checks support Debian and Ubuntu (apt). Some checks need root or passwordless `sudo`; without it they are reported as unknown, not as a problem. If the key has a passphrase, load it with `ssh-add` first.
- **Home network:** `ping` and `arp`; Wi-Fi networks and IPv6 neighbours are Windows only. The scan runs only while the computer has an address in one of the networks listed in `home_networks`; anywhere else it does not start and the last result stands. It only contacts devices and listens: it logs in nowhere and tries no passwords. It finds out who hands out addresses with a single DHCP query under a made-up client address and takes no address. For devices of known makers a finding also shows the exact steps in their settings, and "Print or PDF" prints the map, findings and inventory on white paper.

Only audit what is yours or what you are allowed to test.

## How the panel is protected

The panel listens on `127.0.0.1` only, refuses requests with a foreign `Host` header (DNS rebinding), and accepts changes only with a custom header that other websites cannot send. The settings are validated on the server; values that end up on a command line or in the remote script must match strict patterns.

## Adding a language

Copy `lang/en.json` to `lang/<code>.json`, translate the values and restart the panel. The language appears in the switch by itself.

## Limits

- It finds known, common mistakes. It is not a penetration test and a clean result is not a proof of security.
- Dates of end of OS support are built-in defaults; override them with `os_support_until` in `config.json`.
- Devices are a checklist: the audit cannot read the firmware version from your router. It reminds you to check.
- The network scan only sees what is switched on and answers. It judges Wi-Fi from where the computer stands, and devices behind a wireless bridge may appear under a rewritten address.
- Not tested yet: running on Linux and macOS, the server check without root, and actual printing of the Home network page.

## License

MIT, see [LICENSE](LICENSE).

## A TOLI. AI labs project

Other TOLI. AI labs projects:

- [Parťák](https://partak.online/): find company for trips, sport and culture (in Czech)
- [Finisht](https://finisht.app/): a shelf for your films, books, music and games
- [Kronika země České](https://partak.online/kronika/): an interactive map of Czech history (in Czech)

Contact: [toli@email.cz](mailto:toli@email.cz)
