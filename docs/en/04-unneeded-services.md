# 4. Unneeded services

Every service listening on a device is a place through which someone can get in. Home devices come from the factory with more of them switched on than you need. The rule is simple: what you do not use, switch off.

## What to look for

| Service | Port | Why it is a problem | What to do with it |
|---|---|---|---|
| Telnet | 23 | the password and everything else travel over the network in readable form | always switch off |
| FTP | 21 | the same; access without a password is often allowed | switch off, transfer files another way |
| SMB1 | 445 | an old version of file sharing with known flaws | switch off; if the device cannot do that, see [chapter 6](06-unsupported-devices.md) |
| TR-069 | 7547 | remote management by the provider; repeatedly abused | switch off on your own device |
| UPnP | 1900 | devices open ports to the internet by themselves | switch off, unless you knowingly need it |
| Speed test (MikroTik) | 2000 | available to anyone who can reach the router | switch off |
| Web administration over HTTP | 80 | the administration password travels over the network in readable form | switch to HTTPS if the option exists |
| SSH with the factory password | 22 | factory passwords are publicly known | change the password, or switch SSH off |
| WPS | – | connecting to Wi-Fi with a numeric code that can be guessed | switch off |

Leave a device lent to you by the provider alone: the provider needs TR-069 on it.

## How to find them

You can check a single port from PowerShell:

```powershell
Test-NetConnection 192.168.1.1 -Port 21
```

`TcpTestSucceeded : True` means the service is listening. Replace the address with the address of your device.

Two exceptions: UPnP uses UDP and cannot be checked with this command; look in the router's management instead. An open port 445 only tells you that the device shares files, not which version it uses; find the version in the device's management or with the tool.

The tool in this repository goes through the monitored ports on all devices at once and names the finding straight away.

## What we found and did

- **Main router:** an open speed test. Switched off with one command.
- **NAS:** FTP switched on. Switched off; this stopped the manufacturer's file upload program from working, which we did not use.
- **NAS:** SMB1 cannot be switched off and the firmware is the last one released. Knowingly accepted, with the restrictions from chapter 6.
- **Wi-Fi router in Access Point mode:** an open TR-069 port and SSH. There is no switch for them in the settings. From outside they are covered by the main router's firewall; from the home network they remain reachable and we keep them on record as an open finding.
- **UniFi access points:** SSH on the factory password, see [chapter 8](08-unifi-ap-without-controller.md).

Not everything can be closed. What matters is to know about the rest and have it written down.

## What to watch out for

- **Verify the result, not the form.** In the NAS administration, after the option was unticked the page shrank and the save button moved out of sight. The option looked switched off, but it was not saved. After every change, try the port again.
- **Switching a service off can break something.** Work out beforehand what uses it. In our case the television reads a folder without a password on the NAS; we left that one.
- **After a firmware update or a change of mode, check the services again.** The settings may return to the defaults.
