# At styre dronen fra et program

Slået op 2026-12-25.

## Hvem gør hvad

PX4 er autopiloten. Den holder dronen i luften, læser GPS og kompas og flyver fra punkt til punkt. Vores program siger, hvor den skal hen, og holder øje med, hvordan det går. De to taler et sprog, der hedder MAVLink, og MAVSDK er et bibliotek, der taler det for os.

## MAVSDK 4.7.0

Udgivet 22. december 2026, BSD-3 [1]. Biblioteket får ofte nye udgaver, så den låses fast. Fra version 4 slutter filerne på `.hpp`. Mange eksempler på nettet er til version 3 med `.h` og passer ikke. Brug eksemplerne i `cpp/examples/fly_mission` på mærket v4.7.0.

Forbindelsen til simulatoren er `udpin://0.0.0.0:14540`. Meld programmet som `ComponentType::GroundStation`. PX4 forventer, at en jordstation er forbundet, og vil ellers ikke lette.

## Ruten lægges op på forhånd

Der er to måder. **Mission:** Hele ruten sendes op, og PX4 flyver den selv. **Offboard:** Programmet sender en ny ordre flere gange i sekundet, og stopper det, går PX4 i nødprocedure. Vi bruger Mission, fordi søgeruten er kendt, før dronen letter. Offboard bliver først nødvendigt, hvis dronen skal ændre plan undervejs.

Farten sættes til 4 m/s på hvert punkt. Med 4 billeder i sekundet er der ét billede pr. meter.

## Når noget går galt

PX4 har egne regler, og dem prøver vi i fase 7 [2]:

| Hændelse | Indstilling | Sådan prøves det |
|---|---|---|
| Mistet forbindelse | `NAV_DLL_ACT` | stop vores program midt i turen |
| Lavt batteri | `COM_LOW_BAT_ACT`, `BAT_LOW_THR`, `BAT_CRIT_THR` | sæt `SIM_BAT_DRAIN` (sekunder til tomt) og `SIM_BAT_MIN_PCT` |
| Mistet GPS | | `failure gps off`, når `SYS_FAILURE_EN` er slået til |

Det simulerede batteri stopper som standard ved 50 %, så lavt batteri sker aldrig af sig selv. Hvad PX4 skal gøre, vælges og skrives ned, før det prøves: ved lavt batteri flyver den hjem og lander, ved mistet forbindelse gør den turen færdig og lander.

## Loggen

PX4 gemmer en `.ulg` for hver tur. I simulatoren har den både det, dronen tror (`vehicle_local_position`, `vehicle_attitude`), og det sande (`vehicle_local_position_groundtruth`, `vehicle_attitude_groundtruth`) [3]. Det er grunden til, at vi kan måle, hvor meget dronens egen fejl betyder. Den læses i Python med `pyulog`.

De to positioner behøver ikke have samme nulpunkt. Det sande regnes fra verdenens midte, dronens eget fra der, hvor den fik GPS. Træk forskellen ved start fra, eller regn begge om til bredde og længde.

## Kilder

1. https://github.com/mavlink/MAVSDK/releases/tag/v4.7.0 og https://mavsdk.mavlink.io/main/en/cpp/
2. https://docs.px4.io/v1.18/en/config/safety og https://docs.px4.io/v1.18/en/debug/failure_injection
3. https://github.com/PX4/PX4-Autopilot/blob/v1.18.0/src/modules/logger/logged_topics.cpp
