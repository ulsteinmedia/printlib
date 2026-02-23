# 🏠 PrintLib - Klar for Home Assistant Lokal Add-on

PrintLib er nå fullt konfigurert for å installeres som en lokal add-on i Home Assistant!

## ✅ Hva er gjort

### Add-on Konfigurasjon
- ✅ `addon/config.yaml` - Komplett add-on konfigurasjon
- ✅ `addon/Dockerfile` - Multi-stage build med frontend+backend
- ✅ `addon/build.yaml` - Multi-arkitektur support
- ✅ `addon/run.sh` - Oppstartsskript
- ✅ `addon/DOCS.md` - Dokumentasjon i Home Assistant
- ✅ `addon/README.md` - Installasjonsinstrukser
- ✅ `addon/CHANGELOG.md` - Versjonhistorikk
- ✅ `addon/.dockerignore` - Optimalisert bygging

### Bygg-prosess
- ✅ Frontend bygges automatisk i Docker container (npm build)
- ✅ Backend installeres med alle dependencies
- ✅ Ingen pre-build nødvendig på din maskin!

### Home Assistant Integrasjon
- ✅ Ingress support (tilgang via HA UI)
- ✅ Persistent storage (`/data`)
- ✅ Panel icon (mdi:printer-3d-nozzle)
- ✅ Sidebar integration
- ✅ Configuration options
- ✅ Health checks

### Dokumentasjon
- ✅ `LOCAL_ADDON_SETUP.md` - Steg-for-steg installasjon (norsk)
- ✅ Alle 3 installasjonsmetoder dokumentert
- ✅ Feilsøking guide
- ✅ Verifisering av mappestruktur

## 📦 Hvordan Installere

### Metode 1: Samba (Anbefalt - Enklest)

1. **Aktiver Samba add-on i Home Assistant**
2. **Koble til nettverksdeling**:
   - Windows: `\\homeassistant.local\addons`
   - Mac: `smb://homeassistant.local/addons`
3. **Kopier hele `printlib` mappen** til `addons` mappen
4. **I Home Assistant**:
   - Settings → Add-ons
   - ⋮ → Check for updates
   - PrintLib vises under "Local add-ons"
5. **Installer og start!**

### Metode 2: SSH/SCP

```bash
# Fra mappen som inneholder printlib
scp -r printlib root@homeassistant.local:/addons/

# Eller med rsync
rsync -av --progress printlib/ root@homeassistant.local:/addons/printlib/
```

Deretter reload add-ons i Home Assistant UI.

### Metode 3: File Editor

Bruk File Editor add-on til å opprette filer manuelt (tidkrevende).

## 📁 Korrekt Mappestruktur

Etter kopiering skal det se slik ut i Home Assistant:

```
/addons/printlib/
├── addon/
│   ├── config.yaml      ← Kritisk!
│   ├── Dockerfile       ← Kritisk!
│   ├── build.yaml       ← Kritisk!
│   ├── run.sh
│   └── [andre filer]
├── backend/
│   ├── app/
│   ├── requirements.txt ← Kritisk!
│   └── [andre filer]
├── frontend/
│   ├── src/
│   ├── package.json     ← Kritisk!
│   └── [andre filer]
└── [dokumentasjon]
```

## 🔨 Bygg-prosess

Når du klikker "Install" i Home Assistant:

1. **Docker bygger containeren** (5-10 min første gang)
2. **Installerer npm pakker** for frontend
3. **Bygger frontend** med Vite (`npm run build`)
4. **Installerer Python pakker** for backend
5. **Setter opp datamapper** (`/data/repos`, `/data/cache`)
6. **Klar til bruk!**

## ⚙️ Konfigurasjon

I add-on Configuration tab:

```yaml
log_level: info          # debug|info|warning|error
allow_standalone_auth: false  # Bruk HA auth (anbefalt)
```

## 💾 Persistent Data

Alt lagres i `/data`:
- `/data/db.sqlite` - Database
- `/data/repos/` - Git repositories
- `/data/cache/thumbs/` - Genererte thumbnails

Data overlever:
- Add-on restart
- Add-on oppdatering
- Home Assistant restart

## 🚀 Etter Installasjon

1. **Start add-on**
2. **Åpne fra sidebar** eller "Open Web UI"
3. **Legg til ditt første Git repository**:
   - Repos → Add Repository
   - Skriv inn Git URL
   - Legg til credentials (token eller SSH)
   - Sync!
4. **Bla i Library** - Se items i 3D
5. **Konfigurer skrivere** (valgfritt):
   - Printers → OctoPrint eller Bambu Connect

## 🔍 Verifisering

Før installasjon, sjekk at disse filene eksisterer:

**Må finnes**:
- ✅ `/addons/printlib/addon/config.yaml`
- ✅ `/addons/printlib/addon/Dockerfile`
- ✅ `/addons/printlib/addon/build.yaml`
- ✅ `/addons/printlib/backend/requirements.txt`
- ✅ `/addons/printlib/backend/app/main.py`
- ✅ `/addons/printlib/frontend/package.json`

Hvis noen av disse mangler, vil bygget feile!

## 🐛 Feilsøking

### "PrintLib vises ikke"
→ Sjekk at mappen er `/addons/printlib/` (ikke `/addon/printlib/`)
→ Restart Supervisor: `ha supervisor restart`

### "Build feiler"
→ Sjekk build logs i add-on siden
→ Verifiser at alle filer er kopiert
→ Sjekk diskplass: `df -h`

### "Add-on starter ikke"
→ Sjekk logs i add-on siden
→ Verifiser konfigurasjon
→ Prøv å starte på nytt

### "Kan ikke åpne UI"
→ Sjekk at add-on kjører
→ Aktiver "Show in sidebar"
→ Sjekk Ingress innstillinger

## 📖 Dokumentasjon

- **`LOCAL_ADDON_SETUP.md`** - Detaljert installasjonsveiledning (norsk)
- **`addon/README.md`** - Add-on spesifikk dokumentasjon
- **`addon/DOCS.md`** - Vises i Home Assistant
- **`QUICKSTART.md`** - Rask start guide
- **`docs/INSTALL.md`** - Generell installasjon
- **`docs/USAGE.md`** - Hvordan bruke PrintLib

## 🎯 Arkitekturer

Add-on støtter alle Home Assistant arkitekturer:
- ✅ aarch64 (Raspberry Pi 3/4/5, 64-bit)
- ✅ amd64 (Intel/AMD 64-bit)
- ✅ armhf (Raspberry Pi 32-bit)
- ✅ armv7 (ARM 32-bit)
- ✅ i386 (Intel 32-bit)

Byggeprosessen tilpasser seg automatisk!

## 🔐 Sikkerhet

- ✅ Ingen hardkodet credentials
- ✅ Git credentials lagres i `/data` (ikke i addon)
- ✅ Ingress bruker Home Assistant auth
- ✅ Ingen åpne porter (kun Ingress)
- ⚠️ **OBS**: Credentials bør krypteres i produksjon

## 📊 Ressurser

**Bygg tid**: 5-10 minutter første gang
**Disk space**: ~500 MB (ferdig bygget)
**RAM**: ~200-300 MB (kjørende)
**CPU**: Minimal (unntatt under sync/thumbnail-generering)

## ✨ Features

Når add-on er installert:
- 🔄 Git sync (manuell eller automatisk)
- 📁 Repository management (write/read-only)
- 🎨 3D STL preview (interaktiv)
- 🖼️ Auto thumbnail generation
- 🔍 Search og tag filtering
- 📥 Download STL/Gcode
- 🖨️ OctoPrint integration
- 🖨️ Bambu Connect launcher
- 📊 Job monitoring
- 🏠 Home Assistant Ingress

## 🎉 Ferdig!

PrintLib er nå **100% klar** for installasjon som lokal Home Assistant add-on!

**Følg**: `LOCAL_ADDON_SETUP.md` for steg-for-steg instruksjoner.

---

**Lykke til med 3D print biblioteket ditt! 🚀**
