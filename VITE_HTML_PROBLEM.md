# Vite HTML Processing Problem

## Problem

Built `index.html` har fortsatt source path:
```html
<script type="module" src="./src/main.tsx"></script>
```

Skal være:
```html
<script type="module" src="./assets/index-[hash].js"></script>
```

## Årsak

Vite prosesserer ikke `index.html` riktig under build. Dette kan skje hvis:

1. **index.html ikke er i root** - Vite forventer den i `frontend/` root
2. **Script tag syntax feil** - Mangler attributter Vite trenger
3. **Vite build config feil** - OutDir eller base path problemer

## Løsning 1: Sjekk at index.html Er i Root

```bash
ls -la /app/frontend/
```

Skal vise `index.html` i `frontend/` root (ikke i subdirectory).

## Løsning 2: Sjekk Built Files

SSH til HA og kjør:

```bash
# Sjekk hva som faktisk bygges
docker exec addon_local_printlib sh -c "cd /app/frontend && npm run build 2>&1"

# Eller sjekk hva som finnes
docker exec addon_local_printlib ls -la /app/frontend/dist/
docker exec addon_local_printlib ls -la /app/frontend/dist/assets/
docker exec addon_local_printlib cat /app/frontend/dist/index.html
```

## Løsning 3: Vite Build Logger

Legg til verbose logging i [vite.config.ts](frontend/vite.config.ts):

```typescript
export default defineConfig({
  base: './',
  plugins: [react()],
  // ... rest of config
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    emptyOutDir: true,  // Clear dist før build
    rollupOptions: {
      input: {
        main: path.resolve(__dirname, 'index.html'),  // Explicit entry point
      },
    },
  },
})
```

## Quick Fix: Manuell Test

Test Vite build lokalt (hvis du har Node.js):

```bash
cd \\10.20.20.20\addons\printlib\frontend
npm install
npm run build
cat dist/index.html
```

Skal vise prosessert HTML med `./assets/index-[hash].js`.

## Mest Sannsynlig Problem

**Vite ser ikke index.html**!

Dockerfile gjør:
```dockerfile
WORKDIR /app/frontend
COPY frontend /app/frontend/
RUN npm run build
```

Dette kopierer `frontend/index.html` til `/app/frontend/index.html` ✅

Men kanskje noe overskriver den, eller Vite bygger til feil sted?

## Debug: Sjekk Hva Dockerfile Faktisk Gjør

Legg til debug i Dockerfile:

```dockerfile
# Build frontend
COPY frontend/package*.json /app/frontend/
WORKDIR /app/frontend
RUN npm install --legacy-peer-deps

COPY frontend /app/frontend/
RUN ls -la /app/frontend/  # DEBUG: List files before build
RUN npm run build
RUN ls -la /app/frontend/dist/  # DEBUG: List built files
RUN cat /app/frontend/dist/index.html  # DEBUG: Show built HTML
```

Rebuild og se output!

## Alternativ: Force Rebuild

Kanskje caching problem. Force full rebuild:

```bash
ha addons rebuild local_printlib --no-cache
```

Wait, HA CLI støtter kanskje ikke `--no-cache`. Prøv:

```bash
ha addons uninstall local_printlib
ha addons reload
ha addons install local_printlib
```

## Test: Statisk HTML

For å teste om det er Vite-spesifikt, legg til en statisk test-fil:

Lag `frontend/test.html`:
```html
<!DOCTYPE html>
<html>
<head><title>Test</title></head>
<body><h1 style="color: white;">TEST PAGE</h1></body>
</html>
```

Rebuild, deretter åpne:
```
http://10.20.20.20:8123/api/hassio_ingress/[TOKEN]/test.html
```

Hvis test.html vises, serverer backend statiske filer riktig.

## Nuclear Option: Skip Vite Transform

Hvis alt feiler, bygg frontend manuelt og kopier:

På din PC (med Node.js):
```powershell
cd \\10.20.20.20\addons\printlib\frontend
npm install
npm run build
```

Sjekk `dist/index.html` - skal være prosessert.

Deretter rebuild add-on - det vil kopiere den allerede bygde dist-mappen.

Men dette er ikke en god permanent løsning.
