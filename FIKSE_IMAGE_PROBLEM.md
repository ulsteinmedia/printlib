# Fikse "Can't install ghcr.io" Problem

## Problem
Home Assistant prøver å laste ned Docker image fra ghcr.io i stedet for å bygge lokalt.

## Årsak
Home Assistant har cachet en eldre versjon av `config.yaml` som hadde `image:` linje.

## Løsning

### Metode 1: Via Home Assistant UI (Enklest)

1. **Avinstaller eksisterende add-on** (hvis installert):
   - Settings → Add-ons → PrintLib
   - Klikk "Uninstall"
   - Vent til den er fullstendig avinstallert

2. **Restart Supervisor**:
   - Settings → System
   - Klikk "Restart" (velg "Restart Supervisor")
   - Vent ~30 sekunder

3. **Last inn add-ons på nytt**:
   - Settings → Add-ons
   - Klikk ⋮ (meny øverst til høyre)
   - Klikk "Check for updates"

4. **Installer på nytt**:
   - PrintLib skal vises under "Local add-ons"
   - Klikk på PrintLib
   - Klikk "Install"
   - Den skal nå bygge lokalt!

### Metode 2: Via SSH (Hvis UI ikke fungerer)

```bash
# Koble til Home Assistant via SSH
ssh root@homeassistant.local

# Stopp add-on (hvis den kjører)
ha addons stop local_printlib

# Avinstaller add-on
ha addons uninstall local_printlib

# Slett cache
rm -rf /data/addons/local/local_printlib

# Restart Supervisor
ha supervisor restart

# Vent 30 sekunder
sleep 30

# Last inn add-ons på nytt
ha addons reload

# Installer på nytt
ha addons install local_printlib
```

### Metode 3: Full Cache Clear (Siste utvei)

```bash
# Via SSH
ssh root@homeassistant.local

# Stopp Supervisor
ha supervisor stop

# Slett ALL add-on cache
rm -rf /data/addons/local/*

# Restart Supervisor
ha supervisor restart

# Kopier printlib på nytt til /addons/
# Deretter installer via UI
```

## Verifisering

Etter reinstallasjon, sjekk logs:

- Skal se: "Building locally..."
- Skal IKKE se: "Downloading docker image..."

I build logs skal du se:
```
Step 1/X : ARG BUILD_FROM
Step 2/X : FROM ghcr.io/home-assistant/amd64-base-python:3.11-alpine3.18
...
Step X/X : Installing npm packages
Step X/X : Building frontend
```

## Hvis det fortsatt ikke fungerer

### Sjekk config.yaml

```bash
# Via SSH
cat /addons/printlib/addon/config.yaml
```

Skal IKKE inneholde linjen:
```yaml
image: ghcr.io/yourusername/printlib-amd64
```

Hvis den gjør det:
1. Slett linjen fra filen
2. Restart Supervisor
3. Prøv igjen

### Sjekk at build.yaml eksisterer

```bash
ls -la /addons/printlib/addon/build.yaml
```

Skal eksistere og inneholde:
```yaml
build_from:
  amd64: ghcr.io/home-assistant/amd64-base-python:3.11-alpine3.18
  ...
```

### Sjekk Supervisor logs

```bash
ha supervisor logs
```

Skal vise:
- "Building addon local_printlib"
- IKKE "Pulling image..."

## Forebygging

For å unngå dette i fremtiden:

1. **Aldri** legg til `image:` i `config.yaml` for lokal add-on
2. Alltid ha `build.yaml` med `build_from:` definert
3. Restart Supervisor etter større endringer

## Ekstra Tips

### Rebuild uten å avinstallere

Hvis add-on allerede er installert og du vil rebuilde:

1. Settings → Add-ons → PrintLib
2. Klikk "Rebuild"
3. Vent på bygging

Dette fungerer bare hvis config.yaml er riktig!

### Sjekk add-on status

```bash
ha addons info local_printlib
```

Skal vise:
```
version: 1.0.0
state: stopped/started
```

IKKE:
```
image: ghcr.io/...
```

## Konklusjon

Etter å ha fulgt disse stegene skal PrintLib bygge lokalt uten å prøve å laste ned fra ghcr.io.

**Hvis problemet vedvarer**: Sjekk at hele printlib mappen er riktig kopiert til `/addons/printlib/` og at alle filer er der.
