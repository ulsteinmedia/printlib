# PrintLib - Lokal Add-on Installasjon

Denne guiden viser hvordan du installerer PrintLib som en lokal add-on i Home Assistant.

## Forutsetninger

- Home Assistant OS, Supervised eller Container
- Tilgang til add-ons mappen via Samba, SSH eller File Editor
- Minst 2GB ledig diskplass

## Metode 1: Via Samba Share (Enklest)

### Steg 1: Aktiver Samba add-on

1. I Home Assistant: **Settings** → **Add-ons** → **Add-on Store**
2. Søk etter "Samba share"
3. Installer og start Samba add-on

### Steg 2: Koble til nettverksdeling

På Windows:
```
\\homeassistant.local\addons
```

På Mac:
```
smb://homeassistant.local/addons
```

### Steg 3: Kopier PrintLib mappen

1. Kopier hele `printlib` mappen til `addons` mappen
2. Strukturen skal være:
   ```
   addons/
   └── printlib/
       ├── addon/
       │   ├── config.yaml
       │   ├── Dockerfile
       │   ├── build.yaml
       │   └── [andre filer]
       ├── backend/
       ├── frontend/
       └── [andre filer]
   ```

### Steg 4: Last inn add-on

1. I Home Assistant: **Settings** → **Add-ons**
2. Klikk **⋮** (meny øverst til høyre)
3. Velg **Check for updates**
4. PrintLib skal nå vises under "Local add-ons"

### Steg 5: Installer

1. Klikk på **PrintLib**
2. Klikk **Install**
3. Vent mens den bygger (5-10 minutter første gang)

### Steg 6: Konfigurer og start

1. Gå til **Configuration** tab
2. Sett ønskede innstillinger
3. Klikk **Save**
4. Gå til **Info** tab
5. Aktiver "Start on boot"
6. Klikk **Start**

## Metode 2: Via SSH/Terminal

### Steg 1: Aktiver SSH

1. Installer "Terminal & SSH" add-on fra add-on store
2. Konfigurer og start den

### Steg 2: Koble til via SSH

```bash
ssh root@homeassistant.local
```

### Steg 3: Opprett addons mappe (hvis den ikke finnes)

```bash
mkdir -p /addons
```

### Steg 4: Kopier filer

Fra din maskin, kopier printlib mappen:

```bash
# Gå til mappen som inneholder printlib
cd /path/to/parent/folder

# Kopier til Home Assistant
scp -r printlib root@homeassistant.local:/addons/
```

Eller bruk SFTP/rsync:

```bash
rsync -av --progress printlib/ root@homeassistant.local:/addons/printlib/
```

### Steg 5: Verifiser

På Home Assistant (via SSH):

```bash
ls -la /addons/printlib/addon/
```

Du skal se:
- config.yaml
- Dockerfile
- build.yaml
- run.sh
- osv.

### Steg 6: Last inn add-on

I Home Assistant UI:
1. **Settings** → **Add-ons**
2. **⋮** → **Check for updates**
3. PrintLib vises under "Local add-ons"

### Steg 7: Installer og start

Se steg 5-6 i Metode 1.

## Metode 3: Via Home Assistant File Editor

### Steg 1: Installer File Editor add-on

1. **Settings** → **Add-ons** → **Add-on Store**
2. Søk etter "File editor"
3. Installer og start

### Steg 2: Opprett mappestruktur

Via File Editor, opprett:
```
/addons/printlib/addon/
/addons/printlib/backend/
/addons/printlib/frontend/
```

### Steg 3: Kopier filer

Dette er tidkrevende, men mulig:
1. Åpne hver fil i printlib på din maskin
2. Opprett tilsvarende fil i File Editor
3. Kopier innholdet

**Tips**: Dette er upraktisk for mange filer. Bruk Samba eller SSH i stedet.

## Verifisering

Etter kopiering, verifiser at strukturen er riktig:

```
/addons/printlib/
├── addon/
│   ├── config.yaml       ← Må finnes!
│   ├── Dockerfile        ← Må finnes!
│   ├── build.yaml        ← Må finnes!
│   ├── run.sh
│   ├── DOCS.md
│   ├── README.md
│   ├── CHANGELOG.md
│   ├── icon.png
│   └── logo.png
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── config.py
│   │   └── [andre filer]
│   ├── requirements.txt  ← Må finnes!
│   └── [andre filer]
├── frontend/
│   ├── src/
│   ├── package.json      ← Må finnes!
│   └── [andre filer]
└── [andre filer]
```

## Etter Installasjon

### 1. Første gangs oppsett

1. Åpne PrintLib fra sidebar
2. Gå til **Repos** settings
3. Legg til ditt første repository
4. Vent på synkronisering

### 2. Konfigurer skrivere (valgfritt)

1. Gå til **Printers** settings
2. Konfigurer OctoPrint eller Bambu Connect

### 3. Utforsk biblioteket

1. Gå til **Library**
2. Se på items i 3D
3. Last ned eller print!

## Feilsøking

### "PrintLib vises ikke i add-on listen"

**Løsning**:
1. Verifiser at mappen er `/addons/printlib/` (ikke `/addon/printlib/`)
2. Sjekk at `addon/config.yaml` finnes
3. Restart Home Assistant Supervisor:
   ```bash
   ha supervisor restart
   ```
4. Eller restart hele Home Assistant

### "Build feiler"

**Løsning**:
1. Sjekk build logs i add-on siden
2. Verifiser at alle nødvendige filer er kopiert
3. Sjekk diskplass: `df -h`
4. Prøv å bygge på nytt

### "Add-on starter ikke"

**Løsning**:
1. Sjekk logs i add-on siden
2. Verifiser konfigurasjon
3. Sjekk at port 8000 er ledig
4. Prøv å starte på nytt

### "Kan ikke få tilgang til UI"

**Løsning**:
1. Sjekk at add-on er startet
2. Aktiver "Show in sidebar"
3. Prøv "Open Web UI" knappen
4. Sjekk Ingress innstillinger

### "Disk full" under bygging

**Løsning**:
1. Slett unødvendige add-ons
2. Rydd i backup filer
3. Slett gamle logs
4. Vurder å utvide disk space

## Tips

1. **Backup**: Ta backup av Home Assistant før installasjon
2. **Updates**: For å oppdatere, kopier nye filer og rebuild
3. **Logs**: Sjekk alltid logs ved problemer
4. **Testing**: Test først med ett enkelt repository

## Neste Steg

Etter vellykket installasjon:
- Les [USAGE.md](docs/USAGE.md) for brukerveiledning
- Sjekk [QUICKSTART.md](QUICKSTART.md) for rask start
- Se [addon/DOCS.md](addon/DOCS.md) for add-on dokumentasjon

## Support

Trenger hjelp?
- Sjekk dokumentasjonen i `/docs`
- Se logs i Home Assistant
- Åpne issue på GitHub
