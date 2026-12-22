# 1. Map your network

You cannot protect what you do not know about. The first step is an inventory: which devices are on the network, how they are connected and who assigns their addresses. In our case it turned out that two separate networks were running at home without our knowing, and that the main router was reachable from the provider's network.

## What to find out

- **Gateway:** the address of the router through which you reach the internet.
- **Who assigns addresses (DHCP):** it should be one device. Two mean two networks or a fault.
- **List of devices:** IP address, network card address (MAC), manufacturer, what it is used for.
- **How each one is connected:** by cable, or through which Wi-Fi.
- **Wi-Fi networks:** name, who broadcasts it, band, channel, security.

## Procedure without tools

1. Find your own address and gateway:

   ```powershell
   ipconfig
   ```

   The "Default Gateway" line is the address of the router.

2. List the devices your computer sees on the network:

   ```powershell
   arp -a
   ```

   The list is incomplete: it contains only the devices your computer has talked to recently. The list of assigned addresses (DHCP leases, DHCP Client List) in the router's administration is more complete.

3. Go through the list in the router and note next to each entry what it is. The easiest way to identify an unknown entry is to switch a device off and see what disappeared.

4. List the surrounding Wi-Fi networks including their channels:

   ```powershell
   netsh wlan show networks mode=bssid
   ```

5. Write everything down in a table and draw a map: the internet at the top, the router below it, and below that everything plugged into it. Passwords do not belong on the map.

## How to tell that you have two networks

- Devices have addresses from two ranges, for example `192.168.0.x` and `192.168.1.x`.
- The computer's gateway is not the main router but another router connected behind it.
- A computer in one part of the house cannot see the printer or NAS in the other.

The typical cause: the second Wi-Fi router is connected to the first by its WAN port and works as a router, not as an access point. The solution is in [chapter 2](02-one-network.md).

## What to watch out for

- **Random MAC addresses.** Phones and new laptops report a different, randomly generated address on each network. You can recognise it by the second character: `2`, `6`, `A` or `E` (for example `4A:…`). The manufacturer cannot be determined from it.
- **Devices behind a wireless bridge.** A signal repeater or a router in WDS mode rewrites the addresses of the devices behind it. In the list they then look similar to random addresses and all begin the same way.
- **A stale Wi-Fi list.** The `netsh` command returns a list from the cache. Before measuring, turn Wi-Fi off and on, or open the list of networks in the taskbar.
- **A computer on a cable does not hear Wi-Fi well.** A laptop with Wi-Fi disconnected did not show us a network that was demonstrably broadcasting. Verify with a phone.
- **Devices that are switched off are not visible.** Repeat the inventory at different times of day.

## What to do with the map next

- For the devices that make up the network (router, access points, NAS), set a fixed DHCP address in the router. Next time you will find them in the same place.
- Print the map and keep it by the router. You will need it during an outage, and the computer may not be working.
- Do not publish the map: it is a list of your devices and their weaknesses.

## With the tool

`python audit.py --only network` or the Home network page in the panel does items 1–4 in one go, remembers the devices you have named and on the next scan shows what has been added. It draws the map from the settings.
