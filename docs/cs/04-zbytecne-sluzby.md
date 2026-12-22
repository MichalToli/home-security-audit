# 4. Zbytečné služby

Každá služba, která na zařízení naslouchá, je místo, kudy se dá dovnitř. Domácí zařízení jich mají z výroby zapnuto víc, než potřebujete. Pravidlo je jednoduché: co nepoužíváte, vypněte.

## Co hledat

| Služba | Port | Proč vadí | Co s ní |
|---|---|---|---|
| Telnet | 23 | heslo i vše ostatní jde sítí čitelně | vypnout vždy |
| FTP | 21 | totéž; často povolený přístup bez hesla | vypnout, soubory přenášet jinak |
| SMB1 | 445 | stará verze sdílení souborů se známými chybami | vypnout; pokud to zařízení neumí, viz [kapitola 6](06-zarizeni-mimo-podporu.md) |
| TR-069 | 7547 | vzdálená správa poskytovatelem; opakovaně zneužitá | na vlastním zařízení vypnout |
| UPnP | 1900 | zařízení si sama otevírají porty do internetu | vypnout, pokud ho vědomě nepotřebujete |
| Test rychlosti (MikroTik) | 2000 | dostupný komukoli, kdo na router dosáhne | vypnout |
| Webová správa přes HTTP | 80 | heslo správy jde sítí čitelně | přepnout na HTTPS, je-li možnost |
| SSH s továrním heslem | 22 | tovární hesla jsou veřejně známá | změnit heslo, nebo SSH vypnout |
| WPS | – | připojení k Wi-Fi číselným kódem, který lze uhodnout | vypnout |

Zařízení, které vám zapůjčil poskytovatel, nechte být: TR-069 na něm poskytovatel potřebuje.

## Jak je najít

Jednotlivý port ověříte z PowerShellu:

```powershell
Test-NetConnection 192.168.1.1 -Port 21
```

`TcpTestSucceeded : True` znamená, že služba naslouchá. Adresu nahraďte adresou svého zařízení.

Dvě výjimky: UPnP používá protokol UDP a tímto příkazem ho neověříte; podívejte se do správy routeru. Otevřený port 445 říká jen to, že zařízení sdílí soubory, ne kterou verzí; verzi zjistíte ve správě zařízení nebo nástrojem.

Nástroj z tohoto repozitáře projde sledované porty na všech zařízeních najednou a nález rovnou pojmenuje.

## Co jsme našli a udělali

- **Hlavní router:** otevřený test rychlosti. Vypnuto jedním příkazem.
- **NAS:** zapnuté FTP. Vypnuto; přestal tím fungovat program výrobce pro nahrávání souborů, který jsme nepoužívali.
- **NAS:** SMB1 vypnout nelze a firmware je poslední vydaný. Vědomě přijato, s omezeními z kapitoly 6.
- **Wi-Fi router v režimu Access Point:** otevřený port TR-069 a SSH. V nastavení pro ně není vypínač. Zvenčí je kryje firewall hlavního routeru; z domácí sítě zůstávají dostupné a vedeme je jako otevřený nález.
- **Vysílače UniFi:** SSH na továrním hesle, viz [kapitola 8](08-unifi-ap-bez-controlleru.md).

Ne vše se podaří zavřít. Důležité je o zbytku vědět a mít ho zapsaný.

## Na co si dát pozor

- **Ověřujte výsledek, ne formulář.** Ve správě NAS se po odškrtnutí volby stránka zmenšila a tlačítko pro uložení se posunulo mimo dohled. Volba vypadala vypnutá, ale uložená nebyla. Po každé změně zkuste port znovu.
- **Vypnutí služby může něco rozbít.** Předem si ujasněte, co ji používá. U nás složku bez hesla na NAS čte televize; tu jsme nechali.
- **Po aktualizaci firmwaru nebo změně režimu zkontrolujte služby znovu.** Nastavení se může vrátit na výchozí.
