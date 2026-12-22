# 5. Aktualizace firmwaru

Router s několik let starým firmwarem obsahuje chyby, které jsou veřejně popsané. Aktualizace je nejúčinnější jednotlivý krok, a zároveň jediný, při kterém lze zařízení vyřadit z provozu. Proto postup.

Většina domácích routerů se sama neaktualizuje. Náš Wi-Fi router měl firmware z roku 2018; výrobce mezitím vydal šest let oprav.

## Postup

1. **Zjistěte přesný model a verzi hardwaru.** Je na štítku zespodu, například „Archer C20 Ver: 5.0“. Stejný model v jiné verzi hardwaru má jiný firmware.
2. **Stáhněte firmware jen ze stránek výrobce**, ze stránky podpory pro přesnou verzi hardwaru a vaši oblast (EU). Soubor bývá `.bin` uvnitř archivu ZIP.
3. **Připojte počítač kabelem** do portu LAN routeru. Aktualizace přes Wi-Fi se může přerušit uprostřed zápisu.
4. **Uložte zálohu nastavení** do souboru.
5. **Nahrajte firmware:** u TP-Link System Tools → Firmware Upgrade.
6. **Čekejte a nevypínejte.** Zápis a restart trvají několik minut.
7. **Ověřte verzi** ve správě a projděte nastavení: režim, Wi-Fi, kanály, otevřené služby ([kapitola 4](04-zbytecne-sluzby.md)).

## Když router nenaběhne

Náš router po zápisu přestal odpovídat a sám nenaběhl ani po 12 minutách; svítily skoro všechny kontrolky. Pomohlo odpojit napájení na 10 sekund a zapojit. Nastavení zůstalo zachováno.

Doporučený postup:

1. Počkejte aspoň 10 minut. Během zápisu napájení neodpojujte.
2. Teprve potom odpojte napájení na 10 sekund.
3. Pokud router naběhne s továrním nastavením, nahrajte zálohu z kroku 4.
4. Pokud nenaběhne vůbec, hledejte u výrobce postup obnovy (recovery, TFTP) pro svůj model.

Mějte po ruce náhradní cestu k internetu, například mobilní data, abyste mohli hledat radu.

## Co se může změnit

- Způsob přihlášení: u nás nová verze chtěla jen heslo, bez jména.
- Výchozí hodnoty některých voleb.
- Vzhled správy; položky mohou být jinde.

## Zařízení bez nové verze

Pokud výrobce poslední firmware vydal před lety, je zařízení mimo podporu. Aktualizace ho nezachrání; postup je v [kapitole 6](06-zarizeni-mimo-podporu.md).

## Jak na to nezapomenout

Firmware neumí zkontrolovat žádný obecný nástroj; verzi je třeba porovnat ručně se stránkou výrobce. Stačí jednou za půl roku. Nástroj z tohoto repozitáře eviduje u každého zařízení datum poslední ruční kontroly a připomene ji po 180 dnech.
