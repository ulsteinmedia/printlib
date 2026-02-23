# Fix "Dockerfile is Missing" Error

## Problem

Home Assistant sier:
```
Cannot build addon 'local_printlib' because dockerfile is missing.
```

Men vi kan se at `Dockerfile` **finnes** i `/addons/printlib/`.

## Årsak

Home Assistant har **cachet metadata** fra da `addon/` subdirectory eksisterte. Den tror fortsatt at Dockerfile skal være i `addon/` directory.

## Løsning

### Steg 1: Kjør Supervisor Repair

SSH til Home Assistant (10.20.20.20):

```bash
ssh root@10.20.20.20
```

Kjør repair kommando:

```bash
ha supervisor repair
```

Dette vil rense cache og re-scanne add-on directories.

### Steg 2: Reload Add-ons

```bash
ha addons reload
```

### Steg 3: Verifiser at HA Ser Filene

Sjekk at Home Assistant kan se filene:

```bash
# Sjekk fra HA's perspektiv
ls -la /addons/printlib/ | head -20
```

Skal vise:
```
-rw-r--r--  config.yaml
-rw-r--r--  Dockerfile
-rw-r--r--  build.yaml
drwxr-xr-x  backend/
drwxr-xr-x  frontend/
```

**VIKTIG**: Skal **IKKE** vise `addon/` directory!

### Steg 4: Prøv Rebuild Igjen

```bash
ha addons rebuild local_printlib
```

## Alternativ Løsning: Manuell Cache Clear

Hvis `ha supervisor repair` ikke fungerer:

```bash
# Stop supervisor midlertidig
ha supervisor stop

# Vent 5 sekunder
sleep 5

# Start supervisor
ha supervisor start

# Vent på at den starter opp (30 sek)
sleep 30

# Reload add-ons
ha addons reload

# Prøv rebuild
ha addons rebuild local_printlib
```

## Alternativ Løsning 2: Restart Home Assistant Host

Hvis alt annet feiler, restart hele systemet:

```bash
ha host reboot
```

Etter reboot:
```bash
# SSH tilbake inn
ssh root@10.20.20.20

# Prøv rebuild
ha addons rebuild local_printlib
```

## Debug: Sjekk Add-on Info

Sjekk hva Home Assistant ser:

```bash
ha addons info local_printlib
```

Output skal vise:
```
slug: printlib
name: PrintLib
version: "1.0.0"
...
```

Hvis det viser feil informasjon eller gammel versjon, er cache problemet.

## Debug: Sjekk Supervisor Logs

```bash
ha supervisor logs | tail -50
```

Se etter feilmeldinger om printlib eller dockerfile.

## Hvis Ingenting Fungerer: Fjern og Re-add Add-on

Som siste utvei:

```bash
# 1. Uninstall add-on (hvis installert)
ha addons uninstall local_printlib

# 2. Fjern cache helt
rm -rf /data/addons/local/printlib 2>/dev/null

# 3. Reload
ha addons reload

# 4. List add-ons for å se om den dukker opp
ha addons

# 5. Install fresh
ha addons install local_printlib

# 6. Rebuild
ha addons rebuild local_printlib
```

## Forventet Resultat

Etter repair/reload skal du se:

```bash
ha addons rebuild local_printlib
```

```
Processing... Done.
Building addon local_printlib
Step 1/13 : ARG BUILD_FROM
Step 2/13 : FROM ${BUILD_FROM}
...
```

**IKKE**:
```
Cannot build addon 'local_printlib' because dockerfile is missing.
```

## Network Share Problem?

Siden du jobber via network share (`\\10.20.20.20\addons\printlib`), kan det være at:

1. Home Assistant ser filene på en annen path internt
2. Filsystem-synkronisering tar tid
3. Cache må renses

**Løsning**: Vent 1-2 minutter etter å ha fjernet `addon/` directory, deretter kjør `ha supervisor repair`.

## Test Filene Er Synkronisert

Fra Windows/din maskin:
```powershell
dir \\10.20.20.20\addons\printlib\Dockerfile
dir \\10.20.20.20\addons\printlib\addon
```

Fra Home Assistant (SSH):
```bash
ls -la /addons/printlib/Dockerfile
ls -la /addons/printlib/addon 2>&1
```

Begge skal vise samme resultat:
- ✅ Dockerfile finnes
- ❌ addon/ finnes IKKE (skal gi "No such file or directory")
