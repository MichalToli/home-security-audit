# Příručka: jak zabezpečit domácí síť

*English: [../en/README.md](../en/README.md)*

Tato příručka popisuje, jak jsme prošli a zabezpečili jednu skutečnou domácí síť: dva domy, jeden hlavní router, několik starších Wi-Fi routerů, dva venkovní vysílače, NAS a televize. Žádný krok nevyžaduje nové vybavení ani placený software.

Není to učebnice. Je to záznam postupu, který fungoval, včetně slepých uliček a míst, kde jsme ztratili nejvíc času. Kde jsme něco neověřili, je to napsáno.

## Kapitoly

Kapitoly na sebe navazují, ale každou lze číst zvlášť.

1. [Zmapování sítě](01-zmapovani-site.md): zjistit, co v síti je a kdo přiděluje adresy
2. [Jedna síť místo dvou](02-jedna-sit.md): druhý router jako Access Point, pevné kanály Wi-Fi
3. [Firewall routeru](03-firewall-routeru.md): co má být zavřené směrem z internetu
4. [Zbytečné služby](04-zbytecne-sluzby.md): FTP, Telnet, TR-069, UPnP a další
5. [Aktualizace firmwaru](05-aktualizace-firmwaru.md): bezpečný postup a co dělat, když router nenaběhne
6. [Zařízení mimo podporu](06-zarizeni-mimo-podporu.md): starý NAS, stará televize
7. [Propojení dvou budov bez kabelu](07-propojeni-dvou-budov.md): venkovní vysílač a Range Extender
8. [UniFi AP bez controlleru](08-unifi-ap-bez-controlleru.md): nastavení přes SSH, bez účtu u výrobce

Nechcete číst vše? [Kontrolní seznam](kontrolni-seznam.md) má jednu stranu.

Jak vypadá hotová mapa sítě, ukazuje [vzorová mapa](../example-network-map.html) s vymyšlenými údaji (soubor stáhněte a otevřete v prohlížeči).

## Na čem to bylo vyzkoušeno

| Úloha | Zařízení |
|---|---|
| Hlavní router | MikroTik CRS125 (RouterOS 6) |
| Wi-Fi v domě | TP-Link Archer C20 v5 |
| Wi-Fi ve druhém domě | TP-Link Archer C50 |
| Vysílače v garáži a venku | Ubiquiti UniFi UAP-AC-Pro |
| Úložiště | Zyxel NSA310 |
| Počítač, ze kterého se pracovalo | Windows 11 bez práv správce |

Postupy jsou psané obecně a u jiných výrobců se budou lišit názvy položek, ne princip. Příkazy v příručce jsou pro Windows (PowerShell), pokud není uvedeno jinak.

## Tři pravidla, která platí všude

- **Před každou změnou záloha nastavení.** Router ji umí uložit do souboru jedním tlačítkem.
- **Po každé změně ověřit výsledek zvenčí**, ne podle toho, co ukazuje stránka nastavení. Zaškrtávací pole, které se neuložilo, vypadá stejně jako uložené.
- **Pracujte jen na vlastní síti.** Skenovat cizí síť bez svolení je v mnoha zemích protiprávní.

## Nástroj

Většinu zjišťování z kapitol 1 a 4 dělá nástroj z tohoto repozitáře sám: viz [README](../../README.cs.md), část Domácí síť. Příručka je použitelná i bez něj.
