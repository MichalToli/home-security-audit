# 3. Firewall routeru

Hlavní router odděluje domácí síť od internetu. Má propouštět odpovědi na to, co si vyžádala zařízení zevnitř, a vše ostatní zvenčí zahodit. U běžných domácích routerů je to výchozí stav. U routerů, které se nastavují ručně (MikroTik, OpenWrt, pfSense), to výchozí stav být nemusí.

U nás měl router jediné pravidlo, takže jeho správa i domácí síť byly dostupné ze sítě poskytovatele. Nevěděli jsme o tom.

## Mylná jistota: „nemám veřejnou IP adresu“

Přípojka bez veřejné adresy vás chrání před internetem, ale ne před sítí poskytovatele. V ní jsou ostatní zákazníci a jejich napadená zařízení. Firewall na vlastním routeru potřebujete vždy.

## Co má firewall dělat

| Směr | Pravidlo |
|---|---|
| Zvenčí na router | povolit jen odpovědi na vlastní spojení a ping; vše ostatní zahodit |
| Z domácí sítě na router | povolit (správa, DNS, DHCP) |
| Zvenčí do domácí sítě | povolit jen odpovědi; nové spojení zahodit |
| Z domácí sítě ven | povolit |

## Běžný domácí router

Projděte správu a ověřte:

- firewall (SPI Firewall) je zapnutý;
- vzdálená správa (Remote Management, správa z WAN) je vypnutá;
- není nastavené žádné přesměrování portů (Port Forwarding, Virtual Server), o kterém nevíte;
- DMZ je vypnuté;
- UPnP je vypnuté, pokud ho vědomě nepotřebujete;
- pokud vám poskytovatel dává IPv6, firewall platí i pro něj a nová spojení zvenčí zahazuje.

## MikroTik (RouterOS 6)

Příklad vychází z výchozího firewallu výrobce a je zkrácený. Názvy rozhraní (`ether1` pro přípojku, `bridge` pro domácí síť) upravte podle svého routeru. Pravidla nejprve porovnejte s tím, co už na routeru máte (`/ip firewall filter print`).

### Nejdřív aktualizace

V roce 2026 bylo v RouterOS opraveno několik chyb. Jedna z nich dovolovala útočníkovi s přístupem na port SSH spouštět příkazy bez přihlášení a byla zneužívána ([oznámení MikroTiku](https://mikrotik.com/supportsec/september-2026-vulnerability/)). Používejte aspoň verzi 6.49.21, u verze 7 aspoň 7.23.6 (long-term) nebo 7.24.3. Verzi ukáže `/system resource print`. V logu zkontrolujte stav „Flagged“, kterým router hlásí, že byl napaden.

### Před úpravou

1. Uložte zálohu a čitelný výpis nastavení:

   ```
   /system backup save name=pred-upravou
   /export file=pred-upravou
   ```

   Oba soubory zkopírujte do počítače a z routeru smažte. Mohou obsahovat hesla, zacházejte s nimi jako s tajným údajem.

2. Zapněte **bezpečný režim**: v terminálu stiskněte `Ctrl+X`. Pokud se úpravou odříznete, router po ztrátě spojení změny sám vrátí. Po dokončení bezpečný režim stejnou zkratkou ukončete; dokud je zapnutý, router změny při ztrátě spojení vrátí.

### Pravidla

```
/interface list
add name=WAN
add name=LAN
/interface list member
add list=WAN interface=ether1
add list=LAN interface=bridge

/ip firewall filter
add chain=input action=accept connection-state=established,related,untracked comment="odpovedi"
add chain=input action=drop connection-state=invalid
add chain=input action=accept protocol=icmp comment="ping"
add chain=input action=drop in-interface-list=!LAN comment="vse ostatni mimo domaci sit"
add chain=forward action=fasttrack-connection connection-state=established,related
add chain=forward action=accept connection-state=established,related,untracked
add chain=forward action=drop connection-state=invalid
add chain=forward action=drop connection-state=new connection-nat-state=!dstnat in-interface-list=WAN comment="zvenci dovnitr"
```

Na pořadí pravidel záleží; zpracovávají se shora dolů.

**Pokud se připojujete přes PPPoE**, rozhraním do internetu není `ether1`, ale klient PPPoE. Bez něj v seznamu WAN poslední pravidlo spojení zvenčí nezachytí:

```
/interface list member add list=WAN interface=pppoe-out1
```

### IPv6

Pravidla v `/ip firewall` pro IPv6 neplatí. Zařízení v něm mívají veřejné adresy a žádný překlad adres jim nestojí v cestě. Pokud `/ipv6 address print` ukáže jen adresy začínající `fe80`, nebo příkaz neexistuje, router IPv6 nepoužívá. Jinak se podívejte na `/ipv6 firewall filter print` a doplňte aspoň:

```
/ipv6 firewall filter
add chain=input action=accept connection-state=established,related,untracked
add chain=input action=drop connection-state=invalid
add chain=input action=accept protocol=icmpv6
add chain=input action=accept protocol=udp dst-port=546 src-address=fe80::/10 comment="DHCPv6"
add chain=input action=drop in-interface-list=!LAN
add chain=forward action=accept connection-state=established,related,untracked
add chain=forward action=drop connection-state=invalid
add chain=forward action=accept protocol=icmpv6
add chain=forward action=drop in-interface-list=!LAN
```

Tato pravidla vycházejí z výchozího firewallu výrobce, na skutečném routeru jsme je ale nezkoušeli. Zadávejte je v bezpečném režimu a výsledek ověřte.

### Služby routeru

```
/tool bandwidth-server set enabled=no
/tool mac-server set allowed-interface-list=LAN
/tool mac-server mac-winbox set allowed-interface-list=LAN
/ip neighbor discovery-settings set discover-interface-list=LAN
/ip service print
```

Ve výpisu služeb vypněte ty, které nepoužíváte (`/ip service disable telnet,ftp,www,ssh,api,api-ssl`). Nám stačí správa programem WinBox. Povolte ji jen z domácí sítě (`/ip service set winbox address=192.168.1.0/24`, s vlastním rozsahem). Pokud potřebujete SSH, omezte ho stejně.

### Praktické poznámky

- Dlouhé výpisy se v terminálu zastavují po stránkách. Pro kopírování použijte `print terse without-paging`.
- Při sdílení výpisu nastavení používejte `/export hide-sensitive`, který vynechá hesla.
- Po úpravě změřte rychlost. Pravidlo FastTrack zajistí, že firewall starší router nezpomalí; u nás zůstala rychlost stejná.

## Ověření

Firewall nelze ověřit zevnitř. Možnosti:

- z telefonu přes mobilní data zkusit otevřít adresu, kterou router dostal od poskytovatele (jen pokud je veřejná);
- požádat někoho ve stejné síti poskytovatele;
- zkontrolovat čítače u zahazovacích pravidel: po několika hodinách nebývají nulové (`/ip firewall filter print stats`).
