# Full Cleanup and Reinstall

## Problem

Home Assistant har installert `local_printlib` med gammel struktur (fra `addon/` subdirectory). Metadata er cachet i Home Assistant's interne data directory.

`ha supervisor repair` og `ha addons reload` renser **ikke** installert add-on metadata - kun repository metadata.

## Løsning: Uninstall og Reinstall

### SSH til Home Assistant

```bash
ssh root@10.20.20.20
```

### Steg 1: Uninstall Add-on Helt

```bash
# Stop add-on hvis den kjører
ha addons stop local_printlib 2>/dev/null

# Uninstall add-on (sletter installert metadata)
ha addons uninstall local_printlib 2>/dev/null
```

**Forventet output**:
```
Processing... Done.
```

Eller hvis ikke installert:
```
Add-on local_printlib is not installed
```

### Steg 2: Fjern All Cached Data

```bash
# Fjern add-on data cache (hvis den finnes)
rm -rf /data/addons/data/local_printlib 2>/dev/null
rm -rf /data/addons/git/local_printlib 2>/dev/null

# Fjern supervisor cache
rm -rf /data/supervisor/addons/local/printlib 2>/dev/null
```

### Steg 3: Restart Supervisor

```bash
ha supervisor restart
```

Vent 30 sekunder til supervisor starter opp igjen:

```bash
sleep 30
```

### Steg 4: Verifiser Filstruktur

Sjekk at filene er på riktig plass:

```bash
echo "=== Root Files ==="
ls -la /addons/printlib/ | grep -E "(config|Dockerfile|build|backend|frontend)"
```

**Skal vise**:
```
drwxr-xr-x  backend
-rw-r--r--  build.yaml
-rw-r--r--  config.yaml
-rw-r--r--  Dockerfile
drwxr-xr-x  frontend
```

**Sjekk at addon/ IKKE finnes**:
```bash
ls -la /addons/printlib/addon 2>&1
```

**Skal vise**:
```
ls: cannot access '/addons/printlib/addon': No such file or directory
```

### Steg 5: Reload Add-ons

```bash
ha addons reload
```

**Forventet output**:
```
Processing... Done.
```

### Steg 6: List Available Add-ons

```bash
ha addons
```

**Skal vise** `local_printlib` i listen:
```
SLUG                VERSION   INSTALLED  AVAILABLE
...
local_printlib      1.0.0     false      true
...
```

### Steg 7: Install Add-on Fresh

```bash
ha addons install local_printlib
```

**Forventet output**:
```
Processing... Done.
Installing addon local_printlib
Building addon local_printlib
Step 1/13 : ARG BUILD_FROM
Step 2/13 : FROM ${BUILD_FROM}
...
Successfully built [image-id]
Successfully tagged local/amd64-addon-printlib:1.0.0
Add-on local_printlib installed successfully
```

### Steg 8: Verifiser Installasjon

```bash
ha addons info local_printlib
```

**Skal vise**:
```
slug: printlib
name: PrintLib
version: "1.0.0"
...
state: stopped
```

### Steg 9: Start Add-on

```bash
ha addons start local_printlib
```

### Steg 10: Sjekk Logs

```bash
ha addons logs local_printlib
```

## Hvis Det Fortsatt Feiler Med "dockerfile is missing"

### Alternativ A: Sjekk Supervisor Logs

```bash
ha supervisor logs | grep -i printlib | tail -20
```

Se etter spesifikke feilmeldinger.

### Alternativ B: Full Supervisor Reset

```bash
ha supervisor reload
sleep 10
ha supervisor restart
sleep 30
ha addons reload
```

### Alternativ C: Reboot Hele Systemet

```bash
ha host reboot
```

Vent 2-3 minutter, deretter SSH tilbake og prøv install igjen.

## Hvis Build Starter Men Feiler

Hvis du ser:
```
Step 1/13 : ARG BUILD_FROM
Step 2/13 : FROM ${BUILD_FROM}
...
```

Men får feil senere, da har vi løst "dockerfile missing" problemet! 🎉

Send da full build log for videre debugging.

## Debug Info Å Samle

Hvis ingenting fungerer, kjør dette og send output:

```bash
echo "=== Files in /addons/printlib ==="
ls -la /addons/printlib/ | head -25

echo "=== Dockerfile exists? ==="
test -f /addons/printlib/Dockerfile && echo "YES" || echo "NO"

echo "=== addon/ exists? ==="
test -d /addons/printlib/addon && echo "YES - PROBLEM!" || echo "NO - correct"

echo "=== Config content ==="
head -10 /addons/printlib/config.yaml

echo "=== Supervisor info ==="
ha supervisor info

echo "=== Available addons ==="
ha addons

echo "=== Supervisor logs ==="
ha supervisor logs | grep -i printlib | tail -30
```

## Hvorfor Dette Er Nødvendig

Home Assistant lagrer add-on metadata i tre steder:

1. **/addons/printlib/** - kildefiler (dette har vi fikset ✅)
2. **/data/supervisor/addons/local/** - installert metadata (må renses)
3. **Supervisor memory cache** - i-minne cache (må restartes)

`ha addons reload` oppdaterer bare #1 (source).
`ha addons uninstall` renser #2 (installed metadata).
`ha supervisor restart` renser #3 (memory cache).

Vi må gjøre **alle tre** for full cleanup.
