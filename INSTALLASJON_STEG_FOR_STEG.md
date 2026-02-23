# 📦 PrintLib - Installasjon Steg-for-Steg

## 🎯 Mål
Installere PrintLib som lokal add-on i Home Assistant

## ✅ Forutsetninger
- Home Assistant OS, Supervised eller Container
- Samba eller SSH tilgang
- Minimum 2GB ledig diskplass

---

## 📁 VIKTIG: Mappestruktur

PrintLib bruker **flat struktur**. Disse filene MÅ være i root:

```
printlib/
├── config.yaml       ← MÅ være her (ikke i addon/)!
├── Dockerfile        ← MÅ være her (ikke i addon/)!
├── build.yaml        ← MÅ være her (ikke i addon/)!
├── backend/
├── frontend/
├── addon/           ← Kun ekstra filer (DOCS, icons)
└── [dokumentasjon]
```

---

## 🚀 Metode 1: Samba (Anbefalt - Enklest)

### Steg 1: Aktiver Samba
1. Åpne Home Assistant
2. **Settings** → **Add-ons** → **Add-on Store**
3. Søk etter "Samba share"
4. Klikk **Install**
5. Klikk **Start**

### Steg 2: Koble til nettverksdeling

**Windows**:
- Åpne File Explorer
- Skriv i adressefeltet: `\\homeassistant.local\addons`
- Trykk Enter

**Mac**:
- Åpne Finder
- **Go** → **Connect to Server** (Cmd+K)
- Skriv: `smb://homeassistant.local/addons`
- Klikk **Connect**

**Linux**:
```bash
# Mount Samba share
sudo mkdir -p /mnt/ha-addons
sudo mount -t cifs //homeassistant.local/addons /mnt/ha-addons
```

### Steg 3: Kopier printlib mappen

1. Finn `printlib` mappen på din maskin
2. **Kopier HELE mappen** til `addons` deling
3. Resulterende struktur:

```
addons/
└── printlib/
    ├── config.yaml    ← Må finnes!
    ├── Dockerfile     ← Må finnes!
    ├── build.yaml     ← Må finnes!
    ├── backend/
    ├── frontend/
    └── [alt annet]
```

### Steg 4: Last inn add-on i Home Assistant

1. Gå til **Settings** → **Add-ons**
2. Klikk **⋮** (tre prikker øverst til høyre)
3. Velg **Check for updates**
4. Vent 5-10 sekunder
5. PrintLib skal nå vises under "Local add-ons"

### Steg 5: Installer

1. Klikk på **PrintLib**
2. Klikk **Install**
3. **VIKTIG**: Vent 5-10 minutter første gang!
   - Bygger frontend (npm install + build)
   - Installerer backend (pip install)
   - Setter opp container

4. Følg med i logs:
   - Klikk på **Log** tab
   - Skal se "Building..." meldinger
   - Skal IKKE se "Downloading docker image..."

### Steg 6: Konfigurer

1. Gå til **Configuration** tab
2. Sett innstillinger:
   ```yaml
   log_level: info
   allow_standalone_auth: false
   ```
3. Klikk **Save**

### Steg 7: Start

1. Gå til **Info** tab
2. Aktiver **"Start on boot"** (anbefalt)
3. Aktiver **"Show in sidebar"**
4. Klikk **Start**
5. Vent til status er "Running"

### Steg 8: Åpne UI

1. Klikk **"Open Web UI"** ELLER
2. Klikk på "PrintLib" i sidebar

**Gratulerer! PrintLib er installert!** 🎉

---

## 🔧 Metode 2: SSH

### Steg 1: Aktiver SSH

1. **Settings** → **Add-ons** → **Add-on Store**
2. Søk etter "Terminal & SSH"
3. Install og start

### Steg 2: Kopier filer

Fra din maskin:

```bash
# Gå til mappen SOM INNEHOLDER printlib
cd /path/to/parent/folder

# Kopier hele printlib mappen
scp -r printlib root@homeassistant.local:/addons/

# Alternativt med rsync (bedre for store filer):
rsync -av --progress printlib/ root@homeassistant.local:/addons/printlib/
```

### Steg 3: Verifiser på Home Assistant

```bash
# Koble til Home Assistant
ssh root@homeassistant.local

# Sjekk at filene er der
ls -la /addons/printlib/

# Skal se:
# config.yaml
# Dockerfile
# build.yaml
# backend/
# frontend/
# [andre filer]

# VELDIG VIKTIG: Sjekk at config.yaml er i root!
cat /addons/printlib/config.yaml

# Skal vise add-on konfigurasjon
```

### Steg 4: Last inn og installer

Følg Steg 4-8 fra Metode 1 ovenfor.

---

## ⚠️ Vanlige Problemer og Løsninger

### Problem 1: "PrintLib vises ikke i add-on listen"

**Årsak**: Home Assistant finner ikke config.yaml

**Løsning**:
```bash
# Via SSH, sjekk at config.yaml er i RIKTIG sted:
ls -la /addons/printlib/config.yaml

# Skal vise filen. Hvis IKKE:
# 1. Sjekk at mappen heter "printlib" (ikke "addon" eller annet)
# 2. Sjekk at config.yaml er i root av printlib/
# 3. Restart Supervisor:
ha supervisor restart
```

### Problem 2: "Build feiler med 'not found' error"

**Årsak**: Dockerfile kan ikke finne backend/ eller frontend/

**Løsning**:
```bash
# Via SSH, sjekk struktur:
ls -la /addons/printlib/

# Skal vise:
# config.yaml    ← I root!
# Dockerfile     ← I root!
# build.yaml     ← I root!
# backend/       ← Som subfolder
# frontend/      ← Som subfolder

# Hvis config.yaml er i addon/ subfolder:
cd /addons/printlib
mv addon/config.yaml ./
mv addon/Dockerfile ./
mv addon/build.yaml ./

# Rebuild:
ha addons rebuild local_printlib
```

### Problem 3: "Can't install ghcr.io..." error

**Årsak**: Gammel versjon cachet

**Løsning**:
```bash
# Via SSH:
ha addons uninstall local_printlib
ha supervisor restart
# Vent 30 sekunder
ha addons reload
# Installer på nytt via UI
```

### Problem 4: "Add-on starter ikke"

**Årsak**: Build feil eller konfigurasjonsfeil

**Løsning**:
1. Sjekk **Log** tab for feilmeldinger
2. Verifiser at alle filer er kopiert
3. Sjekk diskplass:
   ```bash
   df -h /data
   ```
4. Prøv rebuild:
   ```bash
   ha addons rebuild local_printlib
   ```

### Problem 5: "Frontend ikke tilgjengelig"

**Årsak**: Frontend build feiler

**Løsning**:
1. Sjekk build logs:
   - Skal se "npm ci" og "npm run build"
   - Skal se "Building frontend..."

2. Verifiser at frontend/package.json finnes:
   ```bash
   ls -la /addons/printlib/frontend/package.json
   ```

3. Rebuild hvis nødvendig

---

## ✅ Verifisering Etter Installasjon

### Sjekk 1: Add-on Status
```bash
# Via SSH
ha addons info local_printlib

# Skal vise:
# state: started
# version: 1.0.0
```

### Sjekk 2: Logs
```bash
ha addons logs local_printlib

# Skal se:
# "Starting PrintLib backend..."
# "Database initialized"
# "Job queue started"
# "Serving frontend from..."
```

### Sjekk 3: UI Tilgang
1. Åpne Home Assistant UI
2. Klikk på "PrintLib" i sidebar
3. Skal se PrintLib interface
4. Skal kunne navigere til Library, Repos, osv.

### Sjekk 4: API
```bash
# Via SSH eller curl fra annen maskin
curl http://homeassistant.local:8123/api/hassio_ingress/<token>/health

# Skal returnere:
# {"status": "ok"}
```

---

## 🎊 Første Gangs Oppsett

Etter vellykket installasjon:

### 1. Konfigurer ditt første repository

1. Klikk på **"Repos"** i navigasjonen
2. Klikk **"Add Repository"**
3. Fyll ut:
   - **Name**: "My 3D Prints" (eller annet navn)
   - **Repository URL**: Din Git repository URL
   - **Type**:
     - "My Repo" hvis du vil laste opp filer
     - "Import Repo" for read-only
   - **Auth Type**: "Token" eller "SSH"
   - **Token/SSH Key**: Din Git credentials
4. Klikk **"Add Repository"**
5. Vent på synkronisering (se Jobs page)

### 2. Utforsk biblioteket

1. Gå til **"Library"**
2. Se items fra repository
3. Klikk på en item for 3D preview
4. Test download av STL fil

### 3. Konfigurer skrivere (valgfritt)

**For OctoPrint**:
1. Gå til **"Printers"**
2. Skriv inn OctoPrint URL
3. Skriv inn API key
4. Klikk **"Save & Test Connection"**

**For Bambu Connect**:
1. Default URL scheme fungerer som regel
2. Klikk **"Save Configuration"**

---

## 📚 Neste Steg

- Les **[USAGE.md](docs/USAGE.md)** for fullstendig brukerveiledning
- Les **[QUICKSTART.md](QUICKSTART.md)** for rask oppstart
- Sjekk **[ADDON_STRUKTUR.md](ADDON_STRUKTUR.md)** for tekniske detaljer

---

## 💡 Tips

1. **Backup**: Ta backup før installasjon
2. **Diskplass**: Hold øye med diskbruk under bygging
3. **Logs**: Alltid sjekk logs ved problemer
4. **Updates**: For å oppdatere, kopier nye filer og rebuild

---

## 🆘 Trenger Hjelp?

1. Les dokumentasjonen nøye
2. Sjekk logs for feilmeldinger
3. Se [FIKSE_IMAGE_PROBLEM.md](FIKSE_IMAGE_PROBLEM.md) for vanlige feil
4. Åpne issue på GitHub med:
   - Home Assistant versjon
   - Feilmeldinger fra logs
   - Output fra `ha addons info local_printlib`

**Lykke til med PrintLib! 🚀**
