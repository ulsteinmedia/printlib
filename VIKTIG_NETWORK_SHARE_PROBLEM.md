# ⚠️ VIKTIG: Network Share Problem

## Problemet Du Ser

```
ERROR: "/backend/app": not found
ERROR: "/frontend": not found
```

## Årsak

Du kopierer fra et **Windows network share** (`\\10.20.20.20\addons\printlib`) til Home Assistant.

Når Home Assistant prøver å bygge Docker image, kan Docker **ikke lese filer** fra network shares ordentlig under build-prosessen.

## 🎯 Løsning: Kopier Via SSH (IKKE Samba)

### Steg 1: Pakk printlib til en ZIP/TAR

**På Windows**:
```powershell
# Gå til mappen SOM INNEHOLDER printlib
cd \\10.20.20.20\addons

# Pakk printlib
tar -czf printlib.tar.gz printlib/
# ELLER bruk WinRAR/7-Zip til å lage printlib.zip
```

### Steg 2: Kopier til Home Assistant via SSH

```bash
# Fra din Windows maskin (PowerShell eller CMD)
scp printlib.tar.gz root@homeassistant.local:/tmp/

# Eller hvis du har printlib lokalt på din maskin:
scp -r C:\path\to\printlib root@homeassistant.local:/addons/
```

### Steg 3: Pakk ut på Home Assistant

```bash
# SSH til Home Assistant
ssh root@homeassistant.local

# Pakk ut
cd /tmp
tar -xzf printlib.tar.gz

# Flytt til addons
mv printlib /addons/

# ELLER hvis du kopierte direkte, skip dette steget
```

### Steg 4: Verifiser at filene er LOKALE på Home Assistant

```bash
# På Home Assistant via SSH
ls -la /addons/printlib/

# VIKTIG: Sjekk at dette IKKE er et network mount
df -h /addons

# Skal vise lokal disk, IKKE network share
```

### Steg 5: Bygg Add-on

Nå skal det fungere:

```bash
# Last inn add-ons
ha addons reload

# Installer
ha addons install local_printlib

# Følg med på logs
ha addons logs local_printlib
```

## Alternativ: Kopier Direkte Fra Lokal Maskin

Hvis du har printlib på din lokale Windows-maskin (ikke network share):

### Windows (PowerShell)

```powershell
# Installer WinSCP eller bruk scp kommando
# Gå til mappen med printlib
cd C:\Users\YourUser\Downloads  # Eller hvor printlib er

# Kopier via SCP
scp -r printlib root@homeassistant.local:/addons/
```

### Linux/Mac

```bash
# Gå til mappen med printlib
cd /path/to/parent/folder

# Kopier
rsync -av --progress printlib/ root@homeassistant.local:/addons/printlib/
```

## Hvorfor Samba Ikke Fungerer for Building

Samba (network shares) fungerer bra for:
- ✅ Redigere filer
- ✅ Kopiere filer
- ✅ Se på filer

Men IKKE for:
- ❌ Docker build (Docker kan ikke lese fra network mounts under build)
- ❌ Stor fil I/O
- ❌ Git operations

## Verifisering

Etter kopiering via SSH, sjekk:

```bash
# På Home Assistant
ssh root@homeassistant.local

# 1. Sjekk at mappen er lokal
df -h /addons
# Skal vise lokal disk (overlay eller /dev/...)

# 2. Sjekk at filene er lesbare
cat /addons/printlib/config.yaml
cat /addons/printlib/Dockerfile
ls -la /addons/printlib/backend/app/
ls -la /addons/printlib/frontend/src/

# 3. Sjekk permissions
ls -la /addons/printlib/
# Alle filer skal være lesbare (r--)

# 4. Prøv bygg
ha addons rebuild local_printlib
```

## Hvis Du MÅ Bruke Network Share

Hvis du ABSOLUTT må bruke Samba/network share:

### Workaround: Bygg på Din Maskin Først

```bash
# På din Windows maskin med Docker Desktop
cd \\10.20.20.20\addons\printlib

# Bygg image
docker build -t printlib:latest .

# Save image
docker save printlib:latest -o printlib-image.tar

# Kopier image til Home Assistant
scp printlib-image.tar root@homeassistant.local:/tmp/

# På Home Assistant
ssh root@homeassistant.local
docker load -i /tmp/printlib-image.tar
```

Dette er komplisert og ikke anbefalt!

## 📌 Anbefalt Workflow

1. **Utvikle** på din lokale maskin eller network share
2. **Kopier til Home Assistant via SSH** når klar for testing
3. **Bygg og test** på Home Assistant
4. **Gjenta** ved endringer

**IKKE prøv å bygge direkte fra network share!**

## Oppsummering

❌ **Dette fungerer IKKE**:
```
Windows → Samba mount → Home Assistant → Docker build → FEIL
```

✅ **Dette fungerer**:
```
Windows → SCP/SSH → Home Assistant local disk → Docker build → SUKSESS!
```

---

**Løs problemet ditt**:
1. Kopier printlib via SSH (ikke Samba)
2. Verifiser at filene er på lokal disk i Home Assistant
3. Bygg add-on
4. Profit! 🎉
