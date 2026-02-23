# Test Docker Build Lokalt

Før du prøver i Home Assistant, test bygget lokalt:

## Test 1: Sjekk at filer eksisterer

```bash
# Fra printlib mappen
ls -la backend/requirements.txt
ls -la backend/app/main.py
ls -la frontend/package.json
ls -la config.yaml
ls -la Dockerfile
ls -la build.yaml

# Alle skal eksistere!
```

## Test 2: Bygg Docker image lokalt

```bash
# Fra printlib mappen
docker build \
  --build-arg BUILD_FROM=ghcr.io/home-assistant/amd64-base-python:3.11-alpine3.18 \
  -t printlib-test:latest \
  -f Dockerfile \
  .

# Hvis det feiler med "not found":
# - Sjekk at backend/ og frontend/ mappene eksisterer
# - Sjekk at du kjører fra RIKTIG mappe (printlib root)
# - Sjekk at ingen .dockerignore blokkerer filene
```

## Test 3: Kjør containeren

```bash
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/test-data:/data \
  --name printlib-test \
  printlib-test:latest

# Sjekk logs
docker logs -f printlib-test

# Skal se:
# "Starting PrintLib backend..."
# "Database initialized"
# "Job queue started"
# "Serving frontend from..." ELLER "Frontend dist directory not found"

# Test health endpoint
curl http://localhost:8000/health
# Skal returnere: {"status":"ok"}

# Stopp og fjern
docker stop printlib-test
docker rm printlib-test
```

## Debugging

### Hvis "COPY backend/" feiler:

```bash
# Sjekk build context
docker build --no-cache --progress=plain -t test .

# Skal vise:
# COPY backend/requirements.txt /app/requirements.txt
# (ikke "not found")
```

### Hvis filene ikke er der:

```bash
# Fra printlib mappen, sjekk struktur:
tree -L 2 .

# Skal se:
# .
# ├── backend/
# │   ├── app/
# │   └── requirements.txt
# ├── frontend/
# │   ├── src/
# │   └── package.json
# ├── config.yaml
# ├── Dockerfile
# └── build.yaml
```

### Hvis .dockerignore blokkerer:

```bash
# Sjekk om .dockerignore eksisterer
cat .dockerignore

# Hvis den blokkerer backend/ eller frontend/, slett den:
rm .dockerignore
```

## For Home Assistant

Når lokal test fungerer, kopier til Home Assistant:

```bash
# Kopier HELE printlib mappen
scp -r printlib root@homeassistant.local:/addons/

# Eller via Samba til \\homeassistant.local\addons\
```

## Verifiser i Home Assistant

```bash
# Via SSH til Home Assistant
ssh root@homeassistant.local

# Sjekk struktur
ls -la /addons/printlib/
# Skal vise: config.yaml, Dockerfile, build.yaml, backend/, frontend/

# Sjekk at filer er der
ls -la /addons/printlib/backend/requirements.txt
ls -la /addons/printlib/frontend/package.json

# Prøv å bygge
ha addons rebuild local_printlib

# Følg logs
ha addons logs local_printlib
```

## Hvis det fortsatt feiler

Home Assistant bruker en spesiell build-prosess. Hvis det feiler med "not found", kan det være:

1. **Caching problem**: Home Assistant cachet build context
   ```bash
   ha supervisor restart
   ```

2. **Permissions**: Filer ikke lesbare
   ```bash
   chmod -R 755 /addons/printlib
   ```

3. **Symlinks**: Ikke bruk symlinks, kopier faktiske filer

4. **Network share**: Hvis du bruker network share (Samba), kan det være I/O problemer
   - Prøv å kopiere via SSH i stedet
