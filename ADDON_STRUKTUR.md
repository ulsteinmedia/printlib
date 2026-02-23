# PrintLib Add-on Struktur

## ✅ RIKTIG: Struktur for Home Assistant Local Add-on

PrintLib bruker nå **flat struktur** for Home Assistant kompatibilitet:

```
/addons/printlib/              ← Hele denne mappen kopieres
├── config.yaml                ← Add-on konfigurasjon (ROOT)
├── Dockerfile                 ← Docker build fil (ROOT)
├── build.yaml                 ← Build konfigurasjon (ROOT)
├── backend/                   ← Backend kode
│   ├── app/
│   │   ├── main.py
│   │   └── [andre filer]
│   ├── requirements.txt
│   └── [andre filer]
├── frontend/                  ← Frontend kode
│   ├── src/
│   ├── package.json
│   └── [andre filer]
├── addon/                     ← Ekstra add-on filer
│   ├── DOCS.md
│   ├── README.md
│   ├── icon.png
│   └── logo.png
└── [dokumentasjon]
```

## Hvorfor Denne Strukturen?

Home Assistant local add-ons fungerer slik:

1. **Add-on mappen** (`/addons/printlib/`) blir Docker build context
2. **config.yaml** MÅ være i root av add-on mappen
3. **Dockerfile** MÅ være i root av add-on mappen
4. **build.yaml** MÅ være i root av add-on mappen

## Filer i Root (Kritisk!)

Disse filene MÅ være i root av printlib mappen:

✅ `config.yaml` - Home Assistant leser denne for add-on metadata
✅ `Dockerfile` - Docker bruker denne for å bygge
✅ `build.yaml` - Definerer base images per arkitektur

## Docker Build Context

Når Home Assistant bygger add-on:

```
BUILD CONTEXT: /addons/printlib/
DOCKERFILE:    /addons/printlib/Dockerfile

I Dockerfile:
COPY backend/   → Kopierer /addons/printlib/backend/
COPY frontend/  → Kopierer /addons/printlib/frontend/
```

## Kopiering til Home Assistant

### Via Samba
```
\\homeassistant.local\addons\
└── printlib\                  ← Kopier HELE mappen her
    ├── config.yaml            ← Må være her!
    ├── Dockerfile             ← Må være her!
    ├── build.yaml             ← Må være her!
    ├── backend\
    ├── frontend\
    └── [alt annet]
```

### Via SSH
```bash
# Fra mappen SOM INNEHOLDER printlib
scp -r printlib root@homeassistant.local:/addons/

# Resulterende struktur på Home Assistant:
# /addons/printlib/config.yaml  ✅
# /addons/printlib/Dockerfile   ✅
# /addons/printlib/build.yaml   ✅
```

## Verifisering

Etter kopiering, sjekk på Home Assistant:

```bash
# Via SSH
ls -la /addons/printlib/

# Skal se:
# config.yaml    ← Kritisk!
# Dockerfile     ← Kritisk!
# build.yaml     ← Kritisk!
# backend/
# frontend/
# [andre filer]
```

## Vanlige Feil

### ❌ Feil Struktur 1: Nested addon mappe

```
/addons/printlib/
└── addon/                     ← FEIL! For dyp nesting
    ├── config.yaml
    ├── Dockerfile
    └── build.yaml
```

**Problem**: Home Assistant finner ikke config.yaml

### ❌ Feil Struktur 2: Mangler filer i root

```
/addons/printlib/
├── backend/
├── frontend/
└── addon/
    ├── config.yaml            ← FEIL! Må være i root
    ├── Dockerfile             ← FEIL! Må være i root
    └── build.yaml             ← FEIL! Må være i root
```

**Problem**: Home Assistant kan ikke bygge

### ✅ Riktig Struktur: Flat

```
/addons/printlib/
├── config.yaml                ← ✅ I root!
├── Dockerfile                 ← ✅ I root!
├── build.yaml                 ← ✅ I root!
├── backend/
├── frontend/
└── addon/                     ← Ekstra filer (DOCS, icons)
```

**Resultat**: Fungerer perfekt!

## addon/ Mappen

`addon/` mappen inneholder nå kun:
- DOCS.md (vises i Home Assistant)
- README.md (add-on dokumentasjon)
- icon.png (add-on ikon)
- logo.png (add-on logo)
- CHANGELOG.md (versjonhistorikk)

Disse filene er **ikke kritiske** for bygging, men gir bedre UX i Home Assistant.

## Oppdatering av Add-on

Når du oppdaterer:

1. Kopier HELE printlib mappen på nytt
2. Home Assistant detekterer endringer i config.yaml
3. Rebuild add-on for å ta i bruk endringer

## Konklusjon

**TL;DR**:
- `config.yaml`, `Dockerfile`, `build.yaml` MÅ være i root av printlib/
- Hele printlib/ mappen kopieres til /addons/
- Docker build context er printlib/ mappen
- Alt fungerer! ✅

---

**Oppdatert**: 2026-02-11
**Struktur**: Flat (config i root)
**Status**: ✅ Fungerer med Home Assistant
