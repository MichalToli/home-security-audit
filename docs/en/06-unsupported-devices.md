# 6. Unsupported devices

Every household has a device for which the manufacturer no longer releases fixes: an old NAS, a television, a camera, a printer. The flaws in it will stay forever. Throwing it away is not always sensible or necessary. But you do need to decide what it may and may not do.

## Our two devices

- **A NAS from 2011.** The last firmware is installed, but file sharing only supports the old SMB1 version and the web administration runs on software from 2008. This cannot be fixed.
- **A television from 2012.** It accepts commands from the home network without any authentication.

## The rules we set for ourselves

1. **Never make it reachable from the internet.** No port forwarding, no DMZ, no "remote management" from the manufacturer. No exceptions.
2. **No sensitive data.** The NAS is used only for films. Documents, accounts and computer backups do not belong on it.
3. **Switch off everything that can be switched off.** On the NAS, FTP and access without a password, except for one folder that the television reads.
4. **Switch it off when it is not in use.** A device that is switched off cannot be attacked. We switch the NAS on only for watching films.
5. **Write down the accepted risk.** What was left open, why, and when we will come back to it. Without a record, a deliberate decision turns into a forgotten hole.

We considered remote access to the NAS and rejected it: without a public address it would require our own server, and it would bring a device with unfixable flaws closer to the internet.

## What would be better

Separating the old devices into their own network (guest network, VLAN) from which they cannot see the computers and phones. Our router can do this, but we did not do it: the television needs to see the NAS and both are equally old. That is not a real obstacle: both can sit together in one separate network. If you have a router that offers a separate network for guests or for smart devices, use it.

## How to recognise an unsupported device

- On the manufacturer's support page, the last firmware is older than roughly three years.
- The manufacturer lists the model as End of Life or End of Support.
- The device supports only old protocols: SMB1, WEP or WPA, TLS 1.0.

## When to retire a device

- It has to be reachable from the internet to serve its purpose.
- It holds data that you must not lose or that must not leak.
- It is a router or another device at the edge of the network. Always replace an unsupported router.
