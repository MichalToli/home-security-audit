# 8. UniFi AP without a controller

Ubiquiti UniFi access points are normally configured through UniFi Network Server or a mobile app with an account with the manufacturer. If all you want is a plain Wi-Fi transmitter with no extra software and no registration, it can be configured directly over SSH by editing the configuration file.

> **Warning.** The manufacturer does not support this procedure. We verified it on the UAP-AC-Pro model with firmware 6.2.49; it may differ on other models and versions. An access point set up this way does not update itself. A factory reset with the button (about 10 seconds) restores the default state.
>
> **The access point keeps the factory SSH password.** Anyone who gets into the network can control it and read the Wi-Fi password from its settings. Until you change the password, do not use this procedure for an access point outdoors or in a network with other people's devices. The safer route is to run UniFi Network Server on your own computer for the setup, set your own SSH credentials for the devices in it and update the firmware. We have not tried this route ourselves.

## Connecting

The access point has no web interface. In the factory state, both the user name and the password are `ubnt`.

**The easier way:** plug it into the router, find its address in the list of assigned addresses and connect:

```
ssh ubnt@<address>
```

**Without a router, by cable straight into a laptop:** in the factory state the access point has the address `192.168.1.20`. If you cannot change your computer's address (for example because you do not have administrator rights), IPv6 works:

```powershell
Get-NetAdapter                              # find the ifIndex of the cable connection
ping -6 ff02::1%<ifIndex>
Get-NetNeighbor -AddressFamily IPv6 -InterfaceIndex <ifIndex>
ssh ubnt@<fe80::… address from the neighbour list>%<ifIndex>
```

On one of our two units, SSH over IPv6 did not respond, although ping did. The first way helped.

If the factory credentials are not accepted, the device is managed elsewhere and needs a factory reset. After the reset, delete the old fingerprint: `ssh-keygen -R <address>`.

## Changing the settings

The settings are in the file `/tmp/system.cfg`. The 2.4 GHz radio is already in access point mode from the factory, so only a few lines need changing. A helper function (the network name must not contain the characters `|`, `&` and `\`):

```sh
setk() { grep -q "^$1=" /tmp/system.cfg && sed -i "s|^$1=.*|$1=$2|" /tmp/system.cfg || echo "$1=$2" >> /tmp/system.cfg; }

setk aaa.1.ssid "NetworkName"
setk wireless.1.ssid "NetworkName"
setk wireless.1.hide_ssid false
setk netconf.3.up enabled
setk aaa.1.wpa 2
setk radio.1.channel 11
setk mgmt.is_default false
```

Enter the Wi-Fi password in such a way that it does not stay in the command history. Type it at the prompt and confirm with Enter; it is not displayed as you type:

```sh
read -s -p "Wi-Fi password: " P; echo
grep -v '^aaa.1.wpa.psk=' /tmp/system.cfg > /tmp/s.cfg && printf 'aaa.1.wpa.psk=%s\n' "$P" >> /tmp/s.cfg && mv /tmp/s.cfg /tmp/system.cfg
unset P
```

Check the settings before saving, hiding the password in the output:

```sh
grep -E 'ssid|wpa|channel|is_default|netconf.3.up' /tmp/system.cfg | sed 's/psk=.*/psk=***/'
```

Save and restart:

```sh
cfgmtd -w -p /etc/ && reboot
```

## Two traps that cost the most time

- **`mgmt.is_default=false` is required.** Without this line, the firmware overwrites the settings with the factory ones at startup.
- **Verify only after plugging it into the router.** Without a connection to a network with DHCP and a gateway, the access point goes into an isolated state and does not broadcast the Wi-Fi network, even when the settings are correct.

## Diagnostics

```sh
info
iwconfig ath0
grep -iE 'STATE|hostapd' /var/log/messages
```

The `logread` command returns nothing; the logs are in `/var/log/messages`.

## What remains open

- **SSH still has the factory password.** Anyone on the home network can log in to the access point. The password is changed by putting its hash into the `users.1.password` line; we have not verified this step. Until then it is an accepted risk, which makes sense only on a network where you do not let other people's devices in.
- **Firmware updates** are manual without a controller.
- **The 5 GHz radio** is in a different mode from the factory; we did not try converting it to an access point.

If these limitations bother you, use the official route: UniFi Network Server can be run on your own computer just for the duration of the setup.
