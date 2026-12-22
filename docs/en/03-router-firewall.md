# 3. Router firewall

The main router separates the home network from the internet. It should let through replies to what devices inside have requested and drop everything else coming from outside. On ordinary home routers this is the default state. On routers that are configured by hand (MikroTik, OpenWrt, pfSense), it does not have to be the default state.

In our case the router had a single rule, so its administration and the home network were reachable from the provider's network. We did not know about it.

## False confidence: "I don't have a public IP address"

A connection without a public address protects you from the internet, but not from the provider's network. That network contains the other customers and their compromised devices. You always need a firewall on your own router.

## What the firewall should do

| Direction | Rule |
|---|---|
| From outside to the router | allow only replies to your own connections and ping; drop everything else |
| From the home network to the router | allow (administration, DNS, DHCP) |
| From outside into the home network | allow only replies; drop new connections |
| From the home network out | allow |

## An ordinary home router

Go through the administration and verify that:

- the firewall (SPI Firewall) is on;
- remote management (Remote Management, management from WAN) is off;
- no port forwarding (Port Forwarding, Virtual Server) is set up that you do not know about;
- DMZ is off;
- UPnP is off, unless you knowingly need it.

## MikroTik (RouterOS 6)

The example is based on the manufacturer's default firewall and is shortened. Adjust the interface names (`ether1` for the uplink, `bridge` for the home network) to match your router. First compare the rules with what you already have on the router (`/ip firewall filter print`).

### Before the change

1. Save a backup and a readable export of the settings:

   ```
   /system backup save name=before-change
   /export file=before-change
   ```

2. Turn on **safe mode**: press `Ctrl+X` in the terminal. If a change cuts you off, the router reverts the changes by itself after losing the connection. When you are done, leave safe mode with the same shortcut; while it is on, the router reverts the changes when the connection is lost.

### Rules

```
/interface list
add name=WAN
add name=LAN
/interface list member
add list=WAN interface=ether1
add list=LAN interface=bridge

/ip firewall filter
add chain=input action=accept connection-state=established,related,untracked comment="replies"
add chain=input action=drop connection-state=invalid
add chain=input action=accept protocol=icmp comment="ping"
add chain=input action=drop in-interface-list=!LAN comment="everything else from outside the home network"
add chain=forward action=fasttrack-connection connection-state=established,related
add chain=forward action=accept connection-state=established,related,untracked
add chain=forward action=drop connection-state=invalid
add chain=forward action=drop connection-state=new connection-nat-state=!dstnat in-interface-list=WAN comment="from outside in"
```

The order of the rules matters; they are processed from top to bottom.

### Router services

```
/tool bandwidth-server set enabled=no
/tool mac-server set allowed-interface-list=LAN
/tool mac-server mac-winbox set allowed-interface-list=LAN
/ip neighbor discovery-settings set discover-interface-list=LAN
/ip service print
```

In the list of services, disable the ones you do not use (`/ip service disable telnet,ftp,www,api,api-ssl`). Administration with the WinBox program is enough for us.

### Practical notes

- Long listings pause page by page in the terminal. For copying, use `print terse without-paging`.
- When sharing an export of the settings, use `/export hide-sensitive`, which leaves out passwords.
- Measure the speed after the change. The FastTrack rule ensures that the firewall does not slow down an older router; in our case the speed stayed the same.

## Verification

A firewall cannot be verified from the inside. Options:

- from a phone on mobile data, try to open the address the router got from the provider (only if it is public);
- ask someone on the same provider's network;
- check the counters on the drop rules: after a few hours they are usually not zero (`/ip firewall filter print stats`).
