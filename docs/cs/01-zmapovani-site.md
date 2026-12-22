# 1. Zmapování sítě

Nelze chránit to, o čem nevíte. První krok je soupis: která zařízení v síti jsou, jak jsou připojená a kdo jim přiděluje adresy. U nás se ukázalo, že doma běží dvě oddělené sítě, o kterých jsme nevěděli, a že hlavní router je dostupný ze sítě poskytovatele.

## Co zjistit

- **Brána:** adresa routeru, přes který jdete do internetu.
- **Kdo přiděluje adresy (DHCP):** má to být jedno zařízení. Dvě znamenají dvě sítě nebo chybu.
- **Seznam zařízení:** adresa IP, adresa síťové karty (MAC), výrobce, k čemu slouží.
- **Jak je co připojené:** kabelem, nebo přes kterou Wi-Fi.
- **Sítě Wi-Fi:** název, kdo ji vysílá, pásmo, kanál, zabezpečení.

## Postup bez nástrojů

1. Zjistěte vlastní adresu a bránu:

   ```powershell
   ipconfig
   ```

   Řádek „Výchozí brána“ je adresa routeru.

2. Vypište zařízení, která počítač v síti vidí:

   ```powershell
   arp -a
   ```

   Seznam je neúplný: obsahuje jen zařízení, se kterými počítač nedávno mluvil. Úplnější je seznam přidělených adres (DHCP leases, DHCP Client List) ve správě routeru.

3. Projděte seznam v routeru a ke každé položce doplňte, co to je. Neznámou položku poznáte nejsnáze tak, že zařízení vypnete a podíváte se, co zmizelo.

4. Vypište okolní sítě Wi-Fi včetně kanálů:

   ```powershell
   netsh wlan show networks mode=bssid
   ```

5. Vše zapište do tabulky a nakreslete mapu: internet nahoře, pod ním router, pod ním vše, co je do něj zapojené. Hesla na mapu nepatří.

## Jak poznat, že máte dvě sítě

- Zařízení mají adresy ze dvou rozsahů, například `192.168.0.x` a `192.168.1.x`.
- Brána počítače není hlavní router, ale jiný router zapojený za ním.
- Počítač v jedné části domu nevidí tiskárnu nebo NAS ve druhé.

Typická příčina: druhý Wi-Fi router je zapojený portem WAN do prvního a pracuje jako router, ne jako přístupový bod. Řešení je v [kapitole 2](02-jedna-sit.md).

## Na co si dát pozor

- **Náhodné adresy MAC.** Telefony a nové notebooky hlásí v každé síti jinou, náhodně vytvořenou adresu. Poznáte ji podle druhého znaku: `2`, `6`, `A` nebo `E` (například `4A:…`). Výrobce z ní určit nelze.
- **Zařízení za bezdrátovým mostem.** Zesilovač signálu nebo router v režimu WDS přepisuje adresy zařízení za sebou. V seznamu pak vypadají podobně jako náhodné adresy a všechny začínají stejně.
- **Starý seznam Wi-Fi.** Příkaz `netsh` vrací seznam z mezipaměti. Před měřením Wi-Fi vypněte a zapněte, nebo otevřete seznam sítí v liště.
- **Počítač na kabelu Wi-Fi neslyší dobře.** Notebook s odpojenou Wi-Fi nám neukázal síť, která prokazatelně vysílala. Ověřte telefonem.
- **Vypnutá zařízení nejsou vidět.** Soupis opakujte v různou denní dobu.

## Co s mapou dál

- Zařízením, která tvoří síť (router, přístupové body, NAS), nastavte v routeru stálou adresu z DHCP. Příště je najdete na stejném místě.
- Mapu vytiskněte a uložte k routeru. Při výpadku ji budete potřebovat a počítač nemusí fungovat.
- Mapu nezveřejňujte: je to seznam vašich zařízení a jejich slabin.

## S nástrojem

`python audit.py --only network` nebo stránka Domácí síť v panelu udělá body 1–4 najednou, pojmenovaná zařízení si pamatuje a při dalším skenu ukáže, co přibylo. Mapu kreslí z nastavení.
