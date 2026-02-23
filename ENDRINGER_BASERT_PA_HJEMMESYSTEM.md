# Endringer Basert På Hjemmesystem Add-on

## Hva Vi Lærte

Ved å se på `hjemmesystem` add-on fant vi:

### ✅ Riktig Struktur
```
hjemmesystem/
├── config.yaml       ← I root
├── Dockerfile        ← I root
├── backend/          ← I root
├── frontend/         ← I root
└── [andre mapper]
```

**Akkurat som vi har nå!** ✅

### ✅ Dockerfile Syntax

Hjemmesystem bruker:
```dockerfile
ARG BUILD_FROM=ghcr.io/home-assistant/amd64-base:3.19
FROM ${BUILD_FROM}
```

Vi hadde:
```dockerfile
ARG BUILD_FROM
FROM $BUILD_FROM   ← Feil syntax!
```

**Fikset til**:
```dockerfile
ARG BUILD_FROM
FROM ${BUILD_FROM}   ← Riktig syntax med krøllparenteser!
```

### ✅ COPY Kommandoer

Hjemmesystem bruker:
```dockerfile
COPY backend/package.json /app/package.json
COPY frontend/src /app/frontend/src
```

Vi bruker:
```dockerfile
COPY backend/requirements.txt /app/requirements.txt
COPY frontend /app/frontend/
```

**Dette er RIKTIG!** ✅

## Hva Vi Fikset

### 1. Dockerfile Syntax
- Endret `FROM $BUILD_FROM` til `FROM ${BUILD_FROM}`
- Dette eliminerer warning om "InvalidDefaultArgInFrom"

### 2. Struktur Er Korrekt
- `config.yaml` i root ✅
- `Dockerfile` i root ✅
- `build.yaml` i root ✅
- `backend/` og `frontend/` i root ✅

## Hva Som Er Forskjellig

### build.yaml

**Hjemmesystem**: HAR IKKE build.yaml
- Bruker hardkodet base image i Dockerfile

**PrintLib**: HAR build.yaml
- Definerer base image per arkitektur
- Mer fleksibelt for multi-arch support

**Dette er OK!** build.yaml er valgfritt.

### Base Images

**Hjemmesystem**: `ghcr.io/home-assistant/amd64-base:3.19`
- Node.js base

**PrintLib**: `ghcr.io/home-assistant/amd64-base-python:3.11-alpine3.18`
- Python base (riktig for oss!)

## Test Nå

Med disse endringene skal bygget fungere:

```bash
# På Home Assistant (via SSH)
cd /addons/printlib

# Sjekk at filene er der
ls -la backend/requirements.txt
ls -la frontend/package.json

# Reload add-ons
ha addons reload

# Rebuild
ha addons rebuild local_printlib

# Følg logs
ha addons logs local_printlib
```

## Forventet Output

**Skal se**:
```
Step 1/13 : ARG BUILD_FROM
Step 2/13 : FROM ${BUILD_FROM}
Step 3/13 : RUN apk add --no-cache python3 py3-pip git...
...
Step 4/13 : COPY frontend/package*.json /app/frontend/
Step 5/13 : RUN npm ci
...
Step 7/13 : COPY frontend /app/frontend/
Step 8/13 : RUN npm run build
...
Step 10/13 : COPY backend/requirements.txt /app/requirements.txt
Step 11/13 : RUN pip3 install --no-cache-dir -r requirements.txt
...
Step 12/13 : COPY backend/app /app/app
...
Successfully built [image-id]
Successfully tagged local/amd64-addon-printlib:1.0.0
```

**Skal IKKE se**:
```
ERROR: "/backend/app": not found
ERROR: "/frontend": not found
```

## Hvis Det Fortsatt Feiler

Da er problemet IKKE Dockerfile syntax, men build context.

### Debugging Steps

1. **Sjekk at filene faktisk er der**:
   ```bash
   ls -la /addons/printlib/backend/
   ls -la /addons/printlib/frontend/
   ```

2. **Sjekk at Docker kan se filene**:
   ```bash
   cd /addons/printlib
   docker run --rm -v $(pwd):/context alpine ls -la /context/backend/
   ```

3. **Test manuell build**:
   ```bash
   cd /addons/printlib
   docker build --progress=plain --no-cache -t test .
   ```

## Konklusjon

Etter å ha studert `hjemmesystem` add-on:

✅ Vår struktur er **RIKTIG**
✅ Dockerfile paths er **RIKTIGE**
✅ Dockerfile syntax er **FIKSET**

**Bygget skal nå fungere!**

---

**Prøv rebuild nå**: `ha addons rebuild local_printlib`
