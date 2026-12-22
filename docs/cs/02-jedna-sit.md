# 2. Jedna síť místo dvou

Druhý Wi-Fi router zapojený za hlavním routerem často vytvoří vlastní síť s vlastními adresami. Funguje to, ale špatně se to hlídá: zařízení z obou částí se navzájem nevidí, dvojí překlad adres komplikuje hledání chyb a pravidla firewallu platí pokaždé jinak. Sjednocení je úprava jednoho nastavení.

## Cíl

- Adresy přiděluje jen hlavní router.
- Ostatní Wi-Fi routery pracují jako přístupové body (Access Point): jen předávají provoz mezi kabelem a Wi-Fi.
- Každý vysílač na 2,4 GHz má pevně jiný kanál.

## Postup

1. **Záloha nastavení** druhého routeru do souboru.
2. **Přepněte režim.** U routerů TP-Link: Operation Mode → Access Point → Save. Restart trvá asi minutu.
3. **Router bez režimu Access Point** nastavte ručně: vypněte jeho server DHCP, dejte mu adresu z rozsahu hlavního routeru a kabel od hlavního routeru zapojte do portu LAN, ne WAN.
4. **Najděte novou adresu správy.** Přístupový bod ji dostane od hlavního routeru; najdete ji v jeho seznamu přidělených adres. Nastavte ji tam jako stálou.
5. **Zkontrolujte Wi-Fi.** U nás přepnutí zachovalo názvy sítí i hesla, ale vrátilo kanál a šířku pásma na Auto.
6. **Ověřte**, že zařízení připojená přes přístupový bod mají adresu z rozsahu hlavního routeru (`ipconfig`).

## Co se stane se zařízeními

Zařízení si drží starou adresu, dokud jí nevyprší propůjčení; u nás až dvě hodiny. Do té doby vypadají jako bez internetu. Pomůže vypnout a zapnout Wi-Fi na zařízení, nebo ho restartovat.

## Doba propůjčení adres

Hlavní router měl výchozí dobu propůjčení 10 minut. Zařízení se tak neustále ptala znovu a seznam adres se rychle měnil. Pro domácnost stačí jeden den.

## Kanály Wi-Fi

V pásmu 2,4 GHz se nepřekrývají jen kanály 1, 6 a 11. Když si vysílače volí kanál samy, často skončí na stejném a ruší se navzájem. U nás v okolí nebyly žádné cizí sítě; rušily se pouze vlastní vysílače.

- Každému vysílači nastavte pevně jeden z kanálů 1, 6, 11.
- Šířku pásma na 2,4 GHz nastavte na 20 MHz.
- Nižší číslo kanálu dosah nezvětší.
- Zesilovač signálu (Range Extender) kanál nevolí, přebírá ho od sítě, ke které je připojený.

Výsledek u nás: odezva ze vzdálené části sítě k routeru klesla z 67 ms se špičkami přes sekundu na 2 ms a zmizely ztráty paketů.

## Na co si dát pozor

- Správa starších routerů TP-Link drží jen jedno přihlášení. Otevření v jiné záložce předchozí odhlásí.
- Prohlížeč může stažení zálohy z adresy `http://` zablokovat; stažení je potřeba výslovně povolit.
- Po přepnutí do režimu Access Point může na zařízení zůstat otevřená služba vzdálené správy, viz [kapitola 4](04-zbytecne-sluzby.md).
