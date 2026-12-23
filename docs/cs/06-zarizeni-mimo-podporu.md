# 6. Zařízení mimo podporu

V každé domácnosti je zařízení, pro které už výrobce opravy nevydává: starý NAS, televize, kamera, tiskárna. Chyby v něm zůstanou navždy. Vyhodit ho není vždy rozumné ani nutné. Je ale potřeba rozhodnout, co smí dělat a co ne.

## Naše dvě zařízení

- **NAS z roku 2011.** Poslední firmware je nainstalovaný, ale sdílení souborů umí jen starou verzi SMB1 a webová správa běží na softwaru z roku 2008. Opravit to nejde.
- **Televize z roku 2012.** Přijímá příkazy z domácí sítě bez jakéhokoli ověření.

## Pravidla, která jsme si stanovili

1. **Nikdy nezpřístupňovat z internetu.** Žádné přesměrování portů, žádné DMZ, žádná „vzdálená správa“ výrobce. Platí bez výjimek.
2. **Žádná citlivá data.** NAS slouží jen pro filmy. Doklady, účetnictví ani zálohy počítačů na něj nepatří.
3. **Vypnout vše, co vypnout jde.** U NAS FTP a přístup bez hesla, kromě jedné složky, kterou čte televize.
4. **Vypínat, když se nepoužívá.** Vypnuté zařízení nelze napadnout. NAS zapínáme jen na promítání.
5. **Zapsat přijaté riziko.** Co zůstalo otevřené, proč, a kdy se k tomu vrátíme. Bez zápisu se z vědomého rozhodnutí stane zapomenutá díra.

Vzdálený přístup na NAS jsme zvažovali a zamítli: bez veřejné adresy by vyžadoval vlastní server a zařízení s neopravitelnými chybami by se tím dostalo blíž k internetu.

## Co by bylo lepší

Oddělit stará zařízení do vlastní sítě (síť pro hosty, VLAN), ze které nevidí na počítače a telefony. Náš router to umí, ale neudělali jsme to: televize potřebuje vidět na NAS a oba jsou stejně staré. Skutečná překážka to není: obě zařízení mohou být spolu v jedné oddělené síti. Pokud máte router, který nabízí oddělenou síť pro hosty nebo pro chytrá zařízení, použijte ji.

## Jak poznat zařízení mimo podporu

- Na stránce podpory výrobce je poslední firmware starší než zhruba tři roky.
- Výrobce model uvádí jako End of Life nebo End of Support.
- Zařízení umí jen staré protokoly: SMB1, WEP nebo WPA, TLS 1.0.

## Kdy zařízení vyřadit

- Musí být dostupné z internetu, aby plnilo svůj účel.
- Jsou na něm data, o která nesmíte přijít nebo která nesmí uniknout.
- Je to router nebo jiné zařízení na hranici sítě. Router mimo podporu nahraďte vždy.
