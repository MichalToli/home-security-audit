# Home Security Audit

*Česky: [README.cs.md](README.cs.md)*

An on-demand security check for the things you run yourself: a few websites, some repositories, a small server, a router and a NAS at home. You click **Run**, it reads what it can, and it tells you where patches are missing and where the risks are.

It is not a monitoring system. Nothing runs in the background, nothing is installed on your servers, and nothing is changed anywhere: the audit only reads.

- Python 3.9+ standard library only, no packages to install
- written for Windows, Linux and macOS; tested on Windows only so far
- a local panel in the browser, or the command line
- Czech and English; a new language is one JSON file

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

## Start

```
git clone https://github.com/MichalToli/home-security-audit.git
cd home-security-audit
python panel.py
```

On Windows you can double-click `start-panel.bat`; on Linux and macOS run `./start-panel.sh`. The panel opens at `http://127.0.0.1:8777`. Keep the terminal window open while you use it.

On the first start the **Settings** tab asks what you run. Fill in only what applies. No passwords or keys are entered anywhere, only addresses and paths. Then go to **Overview** and run the audit.

Do not open `panel.html` directly; the buttons need the program behind them.

### Command line

```
python audit.py                     # everything
python audit.py --only web server   # selected parts: web, code, server, local, devices, network
python audit.py --lang en           # report language
```

The command line needs a `config.json`: create it in the panel, or copy `config.example.json` and edit it.

## Your data stays with you

`config.json` (what you run) and the `reports/` folder (what was found) are listed in `.gitignore`. Do not commit them, and do not paste them into public issues: together they are a map of your weak spots.

What leaves your computer during an audit:

- requests to **your own** sites and an SSH session to **your own** servers,
- DNS queries for your domains and a lookup of their expiry date at `rdap.org`,
- `npm audit`, which sends the names and versions of your dependencies to the npm registry.

Secret values are never printed or stored; the audit only reports the kind of secret and the file.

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
