# Debug Frontend Serving

## Problem

Web UI viser kun:
```json
{"message":"PrintLib API","version":"1.0.0","docs":"/docs"}
```

Dette er backend `/` endpoint - frontend React-appen serveres ikke.

## Hvorfor Det Skjer

Backend [main.py:87-95](backend/app/main.py:87-95) sjekker:
```python
frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"
# /app/app/main.py -> /app/app/.. -> /app/ + frontend/dist = /app/frontend/dist

if frontend_dist.exists() and (frontend_dist / "index.html").exists():
    app.mount("/", StaticFiles(...), name="frontend")  # Serverer React
else:
    logger.warning("Frontend dist directory not found")  # API-only mode
```

## Sjekk 1: Les Add-on Logs

SSH til Home Assistant:

```bash
ha addons logs local_printlib
```

**Ser du**:
- ✅ `"Serving frontend from /app/frontend/dist"` - Frontend funnet!
- ❌ `"Frontend dist directory not found, serving API only"` - Problem!

## Hvis "not found"

### Årsak

Dockerfile bygger frontend, men filene er ikke der backend forventer dem.

**Dockerfile gjør**:
```dockerfile
# Steg 1: Build frontend
COPY frontend /app/frontend/
WORKDIR /app/frontend
RUN npm run build  # Lager /app/frontend/dist/

# Steg 2: Copy backend
COPY backend/app /app/app  # /app/app/ eksisterer nå

# Frontend dist er allerede på /app/frontend/dist
```

### Løsning

Rebuild add-on:

```bash
ha addons rebuild local_printlib
```

Frontend-filene skal nå være der.

## Hvis Frontend Funnet Men Fortsatt Ikke Fungerer

### Problem: FastAPI Routing Prioritet

FastAPI monterer routes i rekkefølge. Hvis `/` endpoint er definert ETTER StaticFiles mount, vil `/` route overstyre frontend.

**Sjekk main.py rekkefølge**:

```python
# FEIL rekkefølge:
@app.get("/")  # Definert først
def root():
    return {"message": "API"}

app.mount("/", StaticFiles(...))  # Kommer for sent!
```

```python
# RIKTIG rekkefølge:
app.mount("/", StaticFiles(...))  # Mount først

@app.get("/")  # Dette blir ignorert pga StaticFiles catch-all
def root():
    return {"message": "API"}
```

### Løsning: Fjern `/` Endpoint

Backend [main.py:71-78](backend/app/main.py:71-78) har en `/` route som MÅ fjernes:

```python
@app.get("/")
def root():
    return {
        "message": "PrintLib API",
        "version": "1.0.0",
        "docs": "/docs"
    }
```

**Endre til**:

```python
@app.get("/api")
def api_root():
    return {
        "message": "PrintLib API",
        "version": "1.0.0",
        "docs": "/docs"
    }
```

**OG flytt StaticFiles mount til SLUTT** av main.py:

```python
# 1. Definer API routes først
@app.get("/api")
def api_root(): ...

@app.get("/health")
def health(): ...

app.include_router(repos.router)
app.include_router(items.router)
# ...osv

# 2. Mount StaticFiles SIST (catch-all)
frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"
if frontend_dist.exists() and (frontend_dist / "index.html").exists():
    logger.info(f"Serving frontend from {frontend_dist}")
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
```

Denne rekkefølgen sikrer:
- API routes (under `/api/...`) fungerer
- Frontend (på `/`) fungerer
- Ingen route-konflikter

## Test

Etter rebuild/restart:

1. Åpne Web UI
2. Skal se React-appen (ikke JSON)
3. Åpne browser console - se etter errors

## Quick Fix Nå

Mest sannsynlig årsak: **Route-konflikt**.

Endre [backend/app/main.py](backend/app/main.py):

1. Endre `@app.get("/")` til `@app.get("/api")`
2. Flytt StaticFiles mount til slutten av filen
3. Restart add-on: `ha addons restart local_printlib`

Ingen rebuild nødvendig hvis filene allerede er bygget!
