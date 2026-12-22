# Guide: how to secure a home network

*Česky: [../cs/README.md](../cs/README.md)*

This guide describes how we went through and secured one real home network: two houses, one main router, several older Wi-Fi routers, two outdoor access points, a NAS and televisions. No step requires new equipment or paid software.

It is not a textbook. It is a record of a procedure that worked, including the dead ends and the places where we lost the most time. Where we did not verify something, it says so.

## Chapters

The chapters build on each other, but each can be read on its own.

1. [Map your network](01-map-your-network.md): find out what is on the network and who assigns addresses
2. [One network instead of two](02-one-network.md): the second router as an Access Point, fixed Wi-Fi channels
3. [Router firewall](03-router-firewall.md): what should be closed in the direction from the internet
4. [Unneeded services](04-unneeded-services.md): FTP, Telnet, TR-069, UPnP and others
5. [Firmware updates](05-firmware-updates.md): a safe procedure and what to do when the router does not come back up
6. [Unsupported devices](06-unsupported-devices.md): an old NAS, an old television
7. [Linking two buildings without a cable](07-linking-two-buildings.md): an outdoor access point and a Range Extender
8. [UniFi AP without a controller](08-unifi-ap-without-controller.md): configuration over SSH, without an account with the manufacturer

Don't want to read everything? The [checklist](checklist.md) is one page long.

What a finished network map looks like is shown by the [example map](../example-network-map.html) with made-up data (download the file and open it in a browser).

## What it was tested on

| Role | Device |
|---|---|
| Main router | MikroTik CRS125 (RouterOS 6) |
| Wi-Fi in the house | TP-Link Archer C20 v5 |
| Wi-Fi in the second house | TP-Link Archer C50 |
| Access points in the garage and outdoors | Ubiquiti UniFi UAP-AC-Pro |
| Storage | Zyxel NSA310 |
| Computer the work was done from | Windows 11 without administrator rights |

The procedures are written in general terms; with other manufacturers the names of the settings will differ, not the principle. The commands in the guide are for Windows (PowerShell) unless stated otherwise.

## Three rules that apply everywhere

- **Back up the settings before every change.** The router can save them to a file with one button.
- **After every change, verify the result from the outside**, not by what the settings page shows. A checkbox that was not saved looks the same as one that was.
- **Work only on your own network.** Scanning someone else's network without permission is illegal in many countries.

## The tool

Most of the fact-finding in chapters 1 and 4 is done by the tool in this repository: see the [README](../../README.md), section Home network. The guide can be used without it too.
