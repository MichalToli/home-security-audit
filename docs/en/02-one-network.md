# 2. One network instead of two

A second Wi-Fi router connected behind the main router often creates its own network with its own addresses. It works, but it is hard to keep an eye on: devices in the two parts cannot see each other, double address translation complicates troubleshooting and the firewall rules apply differently each time. Unifying the network is a change to a single setting.

## Goal

- Only the main router assigns addresses.
- The other Wi-Fi routers work as access points (Access Point): they only pass traffic between the cable and Wi-Fi.
- Each transmitter on 2.4 GHz has a different, fixed channel.

## Procedure

1. **Back up the settings** of the second router to a file.
2. **Switch the mode.** On TP-Link routers: Operation Mode → Access Point → Save. The restart takes about a minute.
3. **A router without an Access Point mode** has to be set up by hand: turn off its DHCP server, give it an address from the main router's range and plug the cable from the main router into a LAN port, not the WAN port.
4. **Find the new management address.** The access point gets it from the main router; you will find it in the main router's list of assigned addresses. Set it there as fixed.
5. **Check the Wi-Fi.** In our case the switch kept the network names and passwords, but reset the channel and channel width to Auto.
6. **Verify** that devices connected through the access point have an address from the main router's range (`ipconfig`).

## What happens to the devices

A device keeps its old address until its lease expires; in our case up to two hours. Until then it looks as if it has no internet. Turning Wi-Fi off and on on the device, or restarting it, helps.

## Address lease time

The main router had a default lease time of 10 minutes. Devices therefore kept asking again and the address list changed quickly. For a household, one day is enough.

## Wi-Fi channels

In the 2.4 GHz band, only channels 1, 6 and 11 do not overlap. When transmitters choose their channel themselves, they often end up on the same one and interfere with each other. There were no foreign networks around us; only our own transmitters interfered with each other.

- Set each transmitter to a fixed channel, one of 1, 6, 11.
- Set the channel width on 2.4 GHz to 20 MHz.
- A lower channel number does not increase the range.
- A signal repeater (Range Extender) does not choose a channel; it takes it from the network it is connected to.

The result in our case: the response time from the far part of the network to the router dropped from 67 ms with spikes of over a second to 2 ms, and the packet loss disappeared.

## What to watch out for

- The administration of older TP-Link routers holds only one login. Opening it in another tab logs the previous one out.
- The browser may block the download of the backup from an `http://` address; the download has to be explicitly allowed.
- After switching to Access Point mode, a remote management service may remain open on the device, see [chapter 4](04-unneeded-services.md).
