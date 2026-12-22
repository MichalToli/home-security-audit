# 7. Propojení dvou budov bez kabelu

Druhý dům stojí asi 15 metrů od prvního, s přímou viditelností. Kabel mezi nimi položit nejde. Tato kapitola je spíš o spolehlivosti než o bezpečnosti, ale souvisí s ní: síť, která vypadává, svádí k rychlým opravám, při kterých se zabezpečení vypíná.

## Co jsme zkoušeli

| Řešení | Rychlost ve druhém domě | Poznámka |
|---|---|---|
| Dva Wi-Fi routery uvnitř domů spojené mostem WDS, každý za oknem | 10–18 Mb/s | ztráty paketů, odezva 67 ms se špičkami přes sekundu |
| Totéž po sjednocení sítě a rozdělení kanálů | kolem 10 Mb/s | bez ztrát, odezva 2 ms; rychlost se nezlepšila |
| Venkovní vysílač na prvním domě, ve druhém domě router jako Range Extender | 30–36 Mb/s | bez ztrát, odezva 3 ms |

Pro srovnání: po kabelu přímo z hlavního routeru 60–70 Mb/s.

## Co z toho plyne

- **Rychlost omezovala skla, ne nastavení.** Signál procházel dvěma okny s pokovenými skly. Změna kanálů a režimu odstranila výpadky, ale rychlost zvedlo až přemístění vysílače ven.
- **Výměna routeru za podobný nepomůže.** Dva modely stejné třídy mají na 2,4 GHz stejný výkon.
- **Jeden vysílač venku stačí.** Druhá strana může zůstat uvnitř za jedním oknem.
- **Zesilovač dá přibližně polovinu rychlosti**, protože jedním rádiem přijímá i vysílá. Počítejte s tím.

## Postup

1. Venkovní přístupový bod umístěte na první dům čelem ke druhému a připojte ho kabelem k hlavnímu routeru. Napájení po datovém kabelu (PoE) ušetří zásuvku venku.
2. Nastavte mu vlastní název sítě, WPA2 nebo WPA3 a dlouhé heslo. Tato síť je slyšet i z ulice.
3. Dejte mu pevný kanál, jiný než mají vysílače uvnitř ([kapitola 2](02-jedna-sit.md)).
4. Router ve druhém domě vraťte do továrního nastavení a přepněte do režimu Range Extender: Operation Mode → Range Extender, v průvodci vyberte síť venkovního vysílače a zadejte její heslo.
5. Změňte heslo správy zesilovače a jeho vlastním sítím Wi-Fi dejte také silné heslo.
6. Změřte rychlost a ztráty.

## Tovární reset

Tlačítko Reset držte 10–15 sekund, dokud nezhasnou všechny kontrolky. Krátký stisk nic nezmění, i když to tak vypadá. Že reset neproběhl, poznáte podle toho, že počítač za routerem dál dostává adresu od hlavního routeru místo výchozí adresy zesilovače.

## Jak měřit

- **Vždy jen jedním připojením.** Notebook připojený zároveň kabelem a Wi-Fi do téže sítě se chová nepředvídatelně; na Wi-Fi nám nedostal adresu a vypadalo to jako závada sítě.
- Pokud musí být obě připojení aktivní, svažte měření s jedním z nich:

  ```powershell
  ping -S <adresa kabelového připojení> <adresa routeru>
  curl.exe --interface <adresa kabelového připojení> -o NUL <adresa velkého souboru>
  ```

- Měřte několikrát v různou dobu. Jedno měření neříká nic.
- Sledujte i ztráty paketů (`ping -n 100`), ne jen rychlost.

## Na co si dát pozor

- Zařízení za zesilovačem vystupují v síti pod přepsanou adresou MAC ([kapitola 1](01-zmapovani-site.md)).
- Zesilovač v tomto režimu adresy nepřiděluje; dostává je od hlavního routeru. Tak to má být.
- Těsně po zapnutí může vysílač krátce vypadat jako otevřená síť a ztrácet pakety. Po minutě se ustálí.
- Spoj na 5 GHz by byl rychlejší. Nezkoušeli jsme ho.
