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
- UPnP je vypnuté, pokud ho vědomě nepotřebujete.

## MikroTik (RouterOS 6)

Příklad vychází z výchozího firewallu výrobce a je zkrácený. Názvy rozhraní (`ether1` pro přípojku, `bridge` pro domácí síť) upravte podle svého routeru. Pravidla nejprve porovnejte s tím, co už na routeru máte (`/ip firewall filter print`).

### Před úpravou

1. Uložte zálohu a čitelný výpis nastavení:

   ```
   /system backup save name=pred-upravou
   /export file=pred-upravou
   ```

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

### Služby routeru

```
/tool bandwidth-server set enabled=no
/tool mac-server set allowed-interface-list=LAN
/tool mac-server mac-winbox set allowed-interface-list=LAN
/ip neighbor discovery-settings set discover-interface-list=LAN
/ip service print
```

Ve výpisu služeb vypněte ty, které nepoužíváte (`/ip service disable telnet,ftp,www,api,api-ssl`). Nám stačí správa programem WinBox.

### Praktické poznámky

- Dlouhé výpisy se v terminálu zastavují po stránkách. Pro kopírování použijte `print terse without-paging`.
- Při sdílení výpisu nastavení používejte `/export hide-sensitive`, který vynechá hesla.
- Po úpravě změřte rychlost. Pravidlo FastTrack zajistí, že firewall starší router nezpomalí; u nás zůstala rychlost stejná.

## Ověření

Firewall nelze ověřit zevnitř. Možnosti:

- z telefonu přes mobilní data zkusit otevřít adresu, kterou router dostal od poskytovatele (jen pokud je veřejná);
- požádat někoho ve stejné síti poskytovatele;
- zkontrolovat čítače u zahazovacích pravidel: po několika hodinách nebývají nulové (`/ip firewall filter print stats`).
