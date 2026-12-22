# Domácí bezpečnostní audit

*English: [README.md](README.md)*

Bezpečnostní kontrola na vyžádání pro věci, které provozujete sami: pár webů, několik repozitářů, malý server, router a NAS doma. Kliknete na **Spustit**, audit přečte, co se přečíst dá, a vypíše, kde chybí záplaty a kde je riziko.

Není to dohledový systém. Nic neběží na pozadí, nic se neinstaluje na servery a nikde se nic nemění: audit jen čte.

- jen standardní knihovna Pythonu 3.9+, žádné balíčky
- napsáno pro Windows, Linux i macOS; vyzkoušeno zatím jen na Windows
- lokální panel v prohlížeči, nebo příkazová řádka
- česky a anglicky; další jazyk je jeden soubor JSON

## Co to dělá a co ne

**Dělá:**

- projde vaše weby, repozitáře, server, počítač a domácí síť a hledá známé, časté chyby: chybějící záplaty, otevřené služby, slabé nastavení, zapomenutá hesla v kódu;
- každý nález vysvětlí běžnou řečí, přiřadí mu závažnost a poradí, co s ním;
- pamatuje si minulý běh a ukáže, co přibylo a co se vyřešilo;
- nakreslí mapu domácí sítě a upozorní na zařízení, které neznáte.

**Nedělá:**

- nic neopravuje ani nemění, jen čte;
- nikam se nepřihlašuje a nezkouší žádná hesla;
- neběží na pozadí a nic trvale nesleduje;
- neposílá vaše data autorovi ani nikomu jinému, viz [Nic nikam neposílá](#nic-nikam-neposílá);
- nenahradí odborný penetrační test.

![Vzorová mapa domácí sítě s vymyšlenými údaji](docs/img/example-network-map.png)

*Vzorová mapa sítě s vymyšlenými údaji. Stejnou mapu panel nakreslí z vašeho nastavení.*

## Příručka

K nástroji patří [příručka zabezpečení domácí sítě](docs/cs/README.md): osm kapitol o tom, jak jsme prošli a zabezpečili jednu skutečnou domácí síť (zmapování, firewall routeru, zbytečné služby, aktualizace firmwaru, zařízení mimo podporu, propojení dvou budov). Lze ji použít i bez nástroje. Kdo nechce číst vše, má [kontrolní seznam na jednu stranu](docs/cs/kontrolni-seznam.md).

## Co kontroluje

| Část | Kontroly |
|---|---|
| Weby a domény | dostupnost, platnost certifikátu, přesměrování na HTTPS, bezpečnostní hlavičky, veřejně dostupné citlivé soubory (`/.env`, `/.git/HEAD`, …), DMARC, expirace domény |
| Kód a knihovny | tajné údaje v celé historii gitu, citlivé soubory sledované v gitu, zranitelné balíčky npm (zvlášť běhové a vývojové) |
| Servery | přes SSH: čekající (bezpečnostní) aktualizace, čekající restart, automatické aktualizace, konec podpory systému, služby, selhané jednotky systemd, disk, nastavení SSH, firewall, naslouchající porty, certbot, fail2ban, časovač záloh |
| Tento počítač | klíče SSH bez heslové fráze, soubory, které nemají existovat (nešifrované zálohy, poznámky s hesly), naplánované úlohy, které mají být vypnuté |
| Zařízení | zda výrobce ještě vydává záplaty, kdy jste naposledy ověřili firmware |
| Domácí síť | sken vlastní sítě: neznámá zařízení, Telnet, FTP, SMB1, vzdálená správa TR-069, UPnP otevírající porty, starý software ve webové správě a SSH, zabezpečení a překryv kanálů vlastních Wi-Fi, cizí vysílač s názvem vaší sítě, druhý server DHCP, změna brány nebo serverů DNS, změny od minulého skenu |

Přehled ukazuje počet otevřených nálezů, jejich rozdělení podle závažnosti, vývoj počtu za poslední běhy a jak dlouho je každý nález otevřený.

Každý nález má závažnost (vysoká, střední, nízká, nezjištěno), krátké doporučení a porovnává se s minulým během, takže vidíte, co je nové a co se vyřešilo. Nález, se kterým jste se rozhodli žít, lze označit jako **přijaté riziko** s poznámkou a volitelným datem konce platnosti.

## Jak to použít

Není potřeba nic instalovat kromě Pythonu a není potřeba žádný účet.

1. **Nainstalujte Python 3.9 nebo novější** z [python.org](https://www.python.org/downloads/). Na Windows při instalaci zaškrtněte „Add python.exe to PATH“. Na Linuxu a macOS už Python většinou je.
2. **Stáhněte projekt:** na stránce repozitáře zelené tlačítko **Code → Download ZIP** a archiv rozbalte. Kdo používá git, může místo toho použít `git clone`.
3. **Spusťte panel:** na Windows poklepejte na `start-panel.bat`, na Linuxu a macOS spusťte `./start-panel.sh`. Jinak odkudkoli `python panel.py`. V prohlížeči se otevře `http://127.0.0.1:8777`. Okno s příkazovým řádkem nechte otevřené, dokud panel používáte.
4. **Vyplňte Nastavení.** Při prvním spuštění se otevře samo. Zadejte jen to, co se vás týká; části, které necháte prázdné, se přeskočí. Hesla ani klíče se nikam nezadávají, jen adresy a cesty.
   - Pro kontrolu domácí sítě stačí vyplnit „Začátky adres domácí sítě“, například `192.168.1.`. Sken se spustí jen v této síti.
5. **Spusťte audit** tlačítkem **Spustit celý audit** na stránce Přehled. Trvá řádově minuty; samotný sken sítě asi 20 sekund.
6. **Projděte nálezy** od nejzávažnějších. Kliknutí na nález ukáže, co znamená a co s ním. Co jste se rozhodli nechat být, označte jako přijaté riziko.
7. **Zopakujte za měsíc** nebo po každé změně. Panel ukáže, co je nové a co zmizelo.

Soubor `panel.html` neotvírejte přímo; tlačítka potřebují běžící program.

### Práce s panelem

- **Spustit celý audit** projde vše (řádově minuty), **Spustit tuto část** jen jednu oblast.
- **Dlaždice nahoře** filtrují nálezy podle závažnosti.
- **Kliknutí na nález** rozbalí doporučení a tlačítko **Přijmout riziko**.
- **Přijatá rizika** se nepočítají mezi otevřené nálezy. Zůstávají vidět u své části a přijetí lze kdykoli zrušit; po uplynutí data se nález vrátí sám.
- **Zařízení:** tlačítko „Ověřeno dnes“ zapíše datum kontroly firmwaru.
- **Domácí síť:** mapa kreslí známá zařízení podle toho, přes co jsou připojená. Kliknutí na zařízení ukáže adresu, otevřené služby a nálezy. Neznámá zařízení jsou pod mapou a tlačítkem „Pojmenovat zařízení“ je zařadíte. U zařízení známých výrobců nález ukáže i přesný postup v jejich nastavení. Tlačítko „Tisk nebo PDF“ vytiskne mapu, nálezy a soupis na bílý papír.
- **Jazyk** se přepíná vpravo nahoře a platí i pro zprávy.

### Příkazová řádka

```
python audit.py                     # vše
python audit.py --only web server   # vybrané části: web, code, server, local, devices, network
python audit.py --lang cs           # jazyk zprávy
```

Příkazová řádka potřebuje `config.json`: vytvořte ho v panelu, nebo zkopírujte a upravte `config.example.json`.

## Nic nikam neposílá

Nástroj nemá žádný server, účet, registraci, telemetrii ani statistiky použití. Autor se nedozví, že ho používáte, ani co našel.

- **Panel běží jen na vašem počítači** (`127.0.0.1`). Z jiného počítače ani z internetu dostupný není.
- **Nastavení a výsledky jsou obyčejné soubory** ve složce projektu: `config.json` (co provozujete) a `reports/` (co se našlo). Nikam se nenahrávají. Smazáním složky zmizí vše.
- **Panel nenačítá nic z internetu:** žádná písma, skripty ani obrázky z cizích serverů. Funguje i bez připojení.
- **Sken domácí sítě zůstává v domácí síti.** Oslovuje jen zařízení ve vaší síti.
- **Hodnoty tajných údajů se nikdy nevypisují ani neukládají;** audit hlásí jen typ údaje a soubor.

Co během auditu váš počítač opouští, a to jen u částí, které si sami nastavíte:

- požadavky na **vaše vlastní** weby a spojení SSH na **vaše vlastní** servery,
- dotazy DNS na vaše domény a dotaz na datum jejich expirace u veřejné služby `rdap.org` (odchází jen název domény),
- `npm audit`, který posílá názvy a verze vašich závislostí do registru npm.

Kdo kontroluje jen domácí síť, neposílá mimo ni nic.

Protože je kód otevřený a nemá žádné závislosti, lze to ověřit: jsou to tři soubory v Pythonu a jeden soubor HTML.

`config.json` a `reports/` jsou v `.gitignore`. Necommitujte je a nevkládejte je do veřejných hlášení chyb: dohromady jsou mapou vašich slabých míst.

## Požadavky volitelných částí

- **Kód:** `git` a pro kontrolu knihoven `npm`.
- **Servery:** klient SSH a přihlášení klíčem. Otisk serveru už musí být v `known_hosts`; audit sám neznámý otisk nikdy nepřijme. Kontrola aktualizací umí Debian a Ubuntu (apt). Některé kontroly potřebují roota nebo `sudo` bez hesla; bez něj se hlásí jako nezjištěné, ne jako problém. Má-li klíč heslovou frázi, načtěte ho nejdřív příkazem `ssh-add`.
- **Domácí síť:** `ping` a `arp`; sítě Wi-Fi a sousedy IPv6 umí jen Windows. Sken běží jen tehdy, má-li počítač adresu v některé ze sítí uvedených v `home_networks`; jinde se nespustí a zůstane poslední výsledek. Zařízení jen oslovuje a poslouchá: nikam se nepřihlašuje a nezkouší žádná hesla. Kdo přiděluje adresy, zjišťuje jedním dotazem DHCP s vymyšlenou adresou klienta; žádnou adresu si při tom nebere.

Kontrolujte jen to, co je vaše nebo co smíte testovat.

## Jak je panel chráněný

Panel naslouchá jen na `127.0.0.1`, odmítá požadavky s cizí hlavičkou `Host` (DNS rebinding) a změny přijímá jen s vlastní hlavičkou, kterou cizí weby poslat nemohou. Nastavení se ověřuje na serveru; hodnoty, které končí na příkazové řádce nebo ve vzdáleném skriptu, musí odpovídat přísným vzorům.

## Přidání jazyka

Zkopírujte `lang/en.json` do `lang/<kód>.json`, přeložte hodnoty a restartujte panel. Jazyk se v přepínači objeví sám.

## Omezení

- Hledá známé, časté chyby. Není to penetrační test a čistý výsledek není důkaz bezpečnosti.
- Data konce podpory systémů jsou vestavěné výchozí hodnoty; přepíšete je položkou `os_support_until` v `config.json`.
- Zařízení jsou kontrolní seznam: audit neumí přečíst verzi firmwaru z routeru. Připomíná, abyste ji ověřili.
- Sken sítě vidí jen to, co je zapnuté a odpovídá. Wi-Fi hodnotí z místa, kde počítač stojí, a zařízení za bezdrátovým mostem mohou vystupovat pod přepsanou adresou.
- Neznámé zařízení, které je právě vypnuté, se hlásí ještě týden od posledního výskytu, aby nález nemizel a nevracel se. Název zařízení se zjišťuje z DNS a NetBIOS; telefony ho většinou neprozradí.
- Výrobce zařízení se určuje z krátké vestavěné tabulky; doplníte ji položkou `oui` v `config.json`.
- Po úpravě `audit.py`, `netscan.py` nebo `panel.py` panel restartujte.
- Zatím nevyzkoušeno: běh na Linuxu a macOS, kontrola serveru bez roota a skutečný tisk stránky Domácí síť.

## Licence

MIT, viz [LICENSE](LICENSE).

## Projekt TOLI. AI labs

Další projekty TOLI. AI labs:

- [Parťák](https://partak.online/) – parťáci na výlety, sport a kulturu
- [Finisht](https://finisht.app/) – polička filmů, knih, hudby a her
- [Kronika země České](https://partak.online/kronika/) – interaktivní mapa českých dějin

Kontakt: [toli@email.cz](mailto:toli@email.cz)
