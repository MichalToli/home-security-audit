# 7. Linking two buildings without a cable

The second house stands about 15 metres from the first, with a direct line of sight. A cable cannot be laid between them. This chapter is more about reliability than security, but the two are related: a network that keeps dropping out tempts you into quick fixes in which security gets switched off.

## What we tried

| Solution | Speed in the second house | Note |
|---|---|---|
| Two Wi-Fi routers inside the houses linked by a WDS bridge, each behind a window | 10–18 Mb/s | packet loss, response time 67 ms with spikes of over a second |
| The same after unifying the network and separating the channels | around 10 Mb/s | no loss, response time 2 ms; the speed did not improve |
| An outdoor access point on the first house, a router as a Range Extender in the second house | 30–36 Mb/s | no loss, response time 3 ms |

For comparison: 60–70 Mb/s by cable directly from the main router.

## What follows from this

- **The speed was limited by the glass, not the settings.** The signal passed through two windows with metal-coated glass. Changing the channels and the mode removed the dropouts, but the speed only went up once the transmitter was moved outside.
- **Replacing the router with a similar one does not help.** Two models of the same class perform the same on 2.4 GHz.
- **One transmitter outside is enough.** The other side can stay inside behind a single window.
- **A repeater gives roughly half the speed**, because it receives and transmits with one radio. Allow for that.

## Procedure

1. Place the outdoor access point on the first house facing the second and connect it by cable to the main router. Power over the data cable (PoE) saves you a socket outside.
2. Give it its own network name, WPA2 or WPA3 and a long password. This network can be heard from the street too.
3. Give it a fixed channel, different from those of the transmitters inside ([chapter 2](02-one-network.md)).
4. Reset the router in the second house to factory settings and switch it to Range Extender mode: Operation Mode → Range Extender, in the wizard select the network of the outdoor access point and enter its password.
5. Change the repeater's administration password and give its own Wi-Fi networks a strong password as well.
6. Measure the speed and the loss.

## Factory reset

Hold the Reset button for 10–15 seconds, until all the lights go out. A short press changes nothing, even if it looks as though it does. You can tell that the reset did not take place by the fact that the computer behind the router still gets an address from the main router instead of the repeater's default address.

## How to measure

- **Always over one connection only.** A laptop connected by cable and Wi-Fi to the same network at once behaves unpredictably; ours did not get an address on Wi-Fi and it looked like a network fault.
- If both connections have to be active, bind the measurement to one of them:

  ```powershell
  ping -S <address of the cable connection> <address of the router>
  curl.exe --interface <address of the cable connection> -o NUL <address of a large file>
  ```

- Measure several times at different times. A single measurement tells you nothing.
- Watch packet loss as well (`ping -n 100`), not just speed.

## What to watch out for

- Devices behind the repeater appear on the network under a rewritten MAC address ([chapter 1](01-map-your-network.md)).
- In this mode the repeater does not assign addresses; it gets them from the main router. That is how it should be.
- Just after being switched on, the transmitter may briefly look like an open network and lose packets. It settles after a minute.
- A link on 5 GHz would be faster. We did not try it.
