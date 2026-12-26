# Home network checklist

One page. Go through all of it once, then twice a year. The details are in the [guide](README.md).

## Overview

- [ ] I have an inventory of all the devices on the network and I know what each one is.
- [ ] Addresses are assigned by a single device (the main router).
- [ ] I have a printed map of the network without passwords.

## Main router

- [ ] The administration password is not the factory one and is stored in a password manager.
- [ ] The firmware is up to date, or I know that no newer one exists.
- [ ] The administration is not reachable from the internet or from the provider's network.
- [ ] The firewall is on; new connections from outside are dropped.
- [ ] If I have IPv6, the firewall covers it too.
- [ ] I have no forwarded ports or DMZ that I do not know about.
- [ ] UPnP is off, or I know why it is on.
- [ ] I have a backup of the settings in a file.

## Wi-Fi

- [ ] All networks use WPA2 or WPA3; none is open.
- [ ] The password has at least 16 characters and is not the factory password from the label.
- [ ] WPS is off.
- [ ] Transmitters on 2.4 GHz have fixed, different channels (1, 6, 11).
- [ ] Visitors connect to the guest network, if the router offers one.
- [ ] Smart and unsupported devices are in a separate network, if the router offers one.

## Other devices

- [ ] Access points, repeaters and the NAS do not have a factory administration password.
- [ ] Telnet and FTP are not running anywhere.
- [ ] For every device I know whether the manufacturer still releases fixes for it.
- [ ] Unsupported devices are not reachable from the internet and hold no sensitive data.
- [ ] What I do not use is switched off or disconnected.

## Regularly

- [ ] Twice a year: firmware versions of all devices against the manufacturer's pages.
- [ ] Twice a year: a new inventory of devices and a comparison with the previous one.
- [ ] After every change: verify the result with a test, not by the settings page.
- [ ] What I have decided to leave open, I have written down together with the reason.
