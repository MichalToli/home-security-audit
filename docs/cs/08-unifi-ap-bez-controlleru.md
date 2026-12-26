# 8. UniFi AP bez controlleru

Přístupové body Ubiquiti UniFi se běžně nastavují přes UniFi Network Server nebo mobilní aplikaci s účtem u výrobce. Pokud chcete jen obyčejný vysílač Wi-Fi bez dalšího softwaru a bez registrace, dá se nastavit přímo přes SSH úpravou konfiguračního souboru.

> **Upozornění.** Výrobce tento postup nepodporuje. Ověřili jsme ho na modelu UAP-AC-Pro s firmwarem 6.2.49; u jiných modelů a verzí se může lišit. Přístupový bod se takto sám neaktualizuje. Tovární reset tlačítkem (asi 10 sekund) vrací výchozí stav.
>
> **Přístupovému bodu zůstává tovární heslo SSH.** Kdo se dostane do sítě, může ho ovládnout a přečíst z nastavení heslo Wi-Fi. Dokud heslo nezměníte, nepoužívejte tento postup pro venkovní vysílač ani v síti s cizími zařízeními. Bezpečnější cesta je spustit na dobu nastavení UniFi Network Server na vlastním počítači, nastavit v něm zařízením vlastní přihlašovací údaje SSH a aktualizovat firmware. Tuto cestu jsme sami nezkoušeli.

## Připojení

Přístupový bod nemá webové rozhraní. V továrním stavu se přihlašuje jménem i heslem `ubnt`.

**Jednodušší cesta:** zapojte ho do routeru, adresu najděte v seznamu přidělených adres a připojte se:

```
ssh ubnt@<adresa>
```

**Bez routeru, kabelem přímo do notebooku:** přístupový bod má v továrním stavu adresu `192.168.1.20`. Pokud nemůžete změnit adresu svého počítače (například nemáte práva správce), funguje IPv6:

```powershell
Get-NetAdapter                              # zjistit ifIndex kabelového připojení
ping -6 ff02::1%<ifIndex>
Get-NetNeighbor -AddressFamily IPv6 -InterfaceIndex <ifIndex>
ssh ubnt@<adresa fe80::… ze seznamu sousedů>%<ifIndex>
```

U jednoho ze dvou kusů SSH přes IPv6 neodpovídalo, přestože ping ano. Pomohla první cesta.

Pokud tovární údaje neprojdou, je zařízení spravované jinde a potřebuje tovární reset. Po resetu smažte starý otisk: `ssh-keygen -R <adresa>`.

## Úprava nastavení

Nastavení je v souboru `/tmp/system.cfg`. Rádio pro 2,4 GHz je už z výroby v režimu přístupového bodu, stačí změnit několik řádků. Pomocná funkce (název sítě nesmí obsahovat znaky `|`, `&` a `\`):

```sh
setk() { grep -q "^$1=" /tmp/system.cfg && sed -i "s|^$1=.*|$1=$2|" /tmp/system.cfg || echo "$1=$2" >> /tmp/system.cfg; }

setk aaa.1.ssid "NazevSite"
setk wireless.1.ssid "NazevSite"
setk wireless.1.hide_ssid false
setk netconf.3.up enabled
setk aaa.1.wpa 2
setk radio.1.channel 11
setk mgmt.is_default false
```

Heslo Wi-Fi zadejte tak, aby nezůstalo v historii příkazů. Po výzvě ho napište a potvrďte klávesou Enter; při psaní se nezobrazuje:

```sh
read -s -p "Heslo Wi-Fi: " P; echo
grep -v '^aaa.1.wpa.psk=' /tmp/system.cfg > /tmp/s.cfg && printf 'aaa.1.wpa.psk=%s\n' "$P" >> /tmp/s.cfg && mv /tmp/s.cfg /tmp/system.cfg
unset P
```

Před uložením nastavení zkontrolujte, heslo ve výpisu skryjte:

```sh
grep -E 'ssid|wpa|channel|is_default|netconf.3.up' /tmp/system.cfg | sed 's/psk=.*/psk=***/'
```

Uložení a restart:

```sh
cfgmtd -w -p /etc/ && reboot
```

## Dvě pasti, které stály nejvíc času

- **`mgmt.is_default=false` je nutné.** Bez tohoto řádku firmware při startu nastavení přepíše na tovární.
- **Ověřujte až po zapojení do routeru.** Bez připojení k síti s DHCP a bránou přejde přístupový bod do izolovaného stavu a síť Wi-Fi nevysílá, i když je nastavení správné.

## Diagnostika

```sh
info
iwconfig ath0
grep -iE 'STATE|hostapd' /var/log/messages
```

Příkaz `logread` je prázdný; záznamy jsou v `/var/log/messages`.

## Co zůstává otevřené

- **SSH má dál tovární heslo.** Kdokoli v domácí síti se na přístupový bod přihlásí. Heslo se mění vložením jeho otisku do řádku `users.1.password`; tento krok jsme neověřili. Do té doby je to přijaté riziko, které má smysl jen v síti, kam nepouštíte cizí zařízení.
- **Aktualizace firmwaru** je bez controlleru ruční.
- **Rádio 5 GHz** je z výroby v jiném režimu; převod na přístupový bod jsme nezkoušeli.

Pokud vám tato omezení vadí, použijte oficiální cestu: UniFi Network Server lze spustit na vlastním počítači jen po dobu nastavení.
