# Debug: Grått UI

## Problem

Web UI er helt grått - ingen styling, ingen innhold.

## Mulige Årsaker

### 1. CSS Mangler (Mest Sannsynlig)

**Sjekk i browser**:
1. Åpne Web UI
2. Trykk `F12` (Developer Tools)
3. Gå til **Console** tab
4. Se etter errors som:
   ```
   Failed to load resource: /assets/index-[hash].css
   Failed to load resource: /assets/index-[hash].js
   ```

**Hvis du ser slike errors**: CSS/JS-filene lastes ikke.

**Årsak**: Vite bygger filene med absolutte paths (`/assets/...`), men under Home Assistant Ingress er base path annerledes.

### 2. API Feiler

**Sjekk i browser Console**:
```
Failed to fetch
CORS error
404 Not Found: /api/...
```

## Løsning 1: Sjekk at Frontend Bygges

SSH til Home Assistant:

```bash
# Sjekk om dist-filene eksisterer
ha addons logs local_printlib | grep -i "serving frontend"
```

**Skal vise**:
```
Serving frontend from /app/frontend/dist
```

**Hvis "not found"**: Rebuild!

## Løsning 2: Sjekk Built Files Inni Container

```bash
# List dist files
docker exec addon_local_printlib ls -la /app/frontend/dist/

# Skal vise:
# index.html
# assets/index-[hash].js
# assets/index-[hash].css
```

**Hvis mappen er tom eller mangler**: Vite build feilet.

## Løsning 3: Test API Direkte

Åpne browser Console, kjør:

```javascript
fetch('/api/repos').then(r => r.json()).then(console.log)
```

**Skal vise**: Liste over repos (eller tom array)

**Hvis CORS error**: Backend serverer ikke under riktig origin.

## Løsning 4: Sjekk Network Tab

1. Åpne **Network** tab i DevTools
2. Refresh siden
3. Se hvilke filer lastes:
   - ✅ `index.html` - 200 OK
   - ✅ `assets/index-[hash].js` - 200 OK
   - ✅ `assets/index-[hash].css` - 200 OK
   - ❌ Hvis noen er 404: Base path problem

## Quick Fix: Base Path

Hvis assets ikke lastes pga Ingress path, må Vite bygge med riktig base.

**Endre vite.config.ts**:

```typescript
export default defineConfig({
  base: './',  // Relative paths
  plugins: [react()],
  // ... rest of config
})
```

**Deretter rebuild**:

```bash
ha addons rebuild local_printlib
```

## Quick Fix: Sjekk HTML

SSH inn og sjekk hva index.html inneholder:

```bash
docker exec addon_local_printlib cat /app/frontend/dist/index.html
```

**Skal vise**:
```html
<!doctype html>
<html lang="en">
  <head>
    <script type="module" src="/assets/index-abc123.js"></script>
    <link rel="stylesheet" href="/assets/index-xyz789.css">
  </head>
  <body>
    <div id="root"></div>
  </body>
</html>
```

Hvis paths starter med `/assets/...` i stedet for `./assets/...`, er det et base path problem.

## Permanent Løsning

Legg til i [vite.config.ts](frontend/vite.config.ts):

```typescript
export default defineConfig({
  base: './',  // Use relative paths for Ingress compatibility
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    // Generate relative paths in index.html
    rollupOptions: {
      output: {
        manualChunks: undefined,
      },
    },
  },
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

## Test Steg-for-Steg

1. **Åpne DevTools** (F12)
2. Gå til **Console** - sjekk errors
3. Gå til **Network** - sjekk hvilke filer lastes
4. Gå til **Elements** - sjekk om `<div id="root">` har innhold
5. Send screenshots av errors!

## Forventet Output

**Fungerende app skal vise**:
- Mørk grå bakgrunn (`bg-gray-900`)
- Navigasjonsbar øverst med "PrintLib" logo
- "Library", "Jobs", "Repos", "Printers" linker
- Innholdområde med "Loading items..." eller item-grid

**Grått UI betyr**:
- React kjører (siden du ser grått, ikke helt blankt)
- Men CSS er ikke lastet ELLER
- API-data kommer ikke frem
