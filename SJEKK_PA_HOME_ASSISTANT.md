# Sjekk På Home Assistant (10.20.20.20)

Siden Home Assistant kjører på 10.20.20.20, og du jobber direkte på network share, er filene allerede der!

## Verifiser Strukturen

Åpne Terminal & SSH add-on i Home Assistant, eller koble til via SSH:

```bash
ssh root@10.20.20.20
```

### Sjekk 1: Er printlib mappen der?

```bash
ls -la /addons/
```

Skal vise:
```
drwxr-xr-x  printlib/
```

### Sjekk 2: Er filene i riktig plass?

```bash
ls -la /addons/printlib/ | head -20
```

Skal vise:
```
-rw-r--r--  config.yaml       ← MÅ være her!
-rw-r--r--  Dockerfile        ← MÅ være her!
-rw-r--r--  build.yaml        ← MÅ være her!
drwxr-xr-x  backend/
drwxr-xr-x  frontend/
drwxr-xr-x  addon/
```

### Sjekk 3: Kan filene leses?

```bash
cat /addons/printlib/config.yaml
```

Skal vise config innhold.

```bash
ls -la /addons/printlib/backend/
```

Skal vise:
```
drwxr-xr-x  app/
-rw-r--r--  requirements.txt
```

```bash
ls -la /addons/printlib/frontend/
```

Skal vise:
```
drwxr-xr-x  src/
-rw-r--r--  package.json
```

### Sjekk 4: Test Docker build context

```bash
cd /addons/printlib
ls -la backend/requirements.txt
ls -la backend/app/main.py
ls -la frontend/package.json
```

Alle skal eksistere og kunne leses.

## Hvis Filene IKKE Er Der

### Alternativ A: Filene er faktisk andre steder

```bash
# Søk etter config.yaml
find /addons -name "config.yaml" 2>/dev/null

# Søk etter printlib
find /addons -type d -name "printlib" 2>/dev/null
```

### Alternativ B: Permissions problem

```bash
# Sjekk permissions
ls -la /addons/

# Fix permissions hvis nødvendig
chmod -R 755 /addons/printlib
chown -R root:root /addons/printlib
```

### Alternativ C: Network mount problem

```bash
# Sjekk om /addons er et network mount
df -h /addons
mount | grep addons

# Hvis det ER et network mount, kan det forårsake problemer
# Løsning: Kopier til lokal disk

mkdir -p /data/local-addons/printlib
cp -r /addons/printlib/* /data/local-addons/printlib/

# Endre symbolic link
rm /addons/printlib
ln -s /data/local-addons/printlib /addons/printlib
```

## Hvis Filene ER Der Men Build Feiler

### Problem: Docker kan ikke se filene under build

```bash
# Test Docker build manuelt
cd /addons/printlib
docker build --no-cache --progress=plain -t test-printlib .
```

Hvis dette OGSÅ feiler med "not found", sjekk:

### 1. Docker build context

```bash
# List files that Docker sees
docker run --rm -v /addons/printlib:/context alpine ls -la /context/

# Skal vise backend/, frontend/, osv.
```

### 2. Dockerfile syntax

```bash
cat /addons/printlib/Dockerfile | grep COPY
```

Skal vise:
```
COPY frontend/package*.json /app/frontend/
COPY frontend /app/frontend/
COPY backend/requirements.txt /app/requirements.txt
COPY backend/app /app/app
```

IKKE:
```
COPY ../frontend/...  ← FEIL!
COPY /backend/...     ← FEIL!
```

## Rebuild Add-on

Når du har verifisert at alt er OK:

```bash
# Reload add-ons
ha addons reload

# Prøv rebuild
ha addons rebuild local_printlib

# Følg logs
ha addons logs local_printlib
```

## Debug Output

Kjør disse kommandoene og kopier output:

```bash
echo "=== Structure ==="
ls -la /addons/printlib/ | head -20

echo "=== Config ==="
cat /addons/printlib/config.yaml

echo "=== Backend ==="
ls -la /addons/printlib/backend/

echo "=== Frontend ==="
ls -la /addons/printlib/frontend/

echo "=== Dockerfile ==="
cat /addons/printlib/Dockerfile | head -35

echo "=== Mount Info ==="
df -h /addons
mount | grep addons
```

Send denne outputen for videre debugging.
