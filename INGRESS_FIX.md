# Ingress Asset Loading Fix

## Problem

Assets lastes fra feil URL:
- **Prøver**: `http://10.20.20.20:8123/assets/index-xxx.js`
- **Skal være**: Via Ingress proxy path

## Årsak

Home Assistant Ingress bruker en proxy URL som:
```
http://10.20.20.20:8123/api/hassio_ingress/[TOKEN]/
```

Men Vite bygger med relative paths som blir løst mot Home Assistant root URL.

## Løsning: HTML Base Tag

Index.html må ha en `<base>` tag som peker til Ingress path.

### Endre index.html

Erstatt [frontend/index.html](frontend/index.html):

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <base href="./">
    <link rel="icon" type="image/svg+xml" href="./vite.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>PrintLib - 3D Print Library</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="./src/main.tsx"></script>
  </body>
</html>
```

**Endringer**:
- Lagt til `<base href="./">`
- Endret alle paths til relative: `./vite.svg`, `./src/main.tsx`

### Rebuild

```bash
ha addons rebuild local_printlib
```

## Alternativ: Sjekk om Filer Eksisterer

Før rebuild, sjekk at dist-filene bygges riktig:

```bash
# SSH til HA
docker exec addon_local_printlib sh -c "ls -la /app/frontend/dist/"

# Skal vise:
# index.html
# vite.svg (eller annen favicon)
# assets/
#   index-[hash].js
#   index-[hash].css
```

Hvis `assets/` mappen er tom eller mangler, feiler Vite build.

## Debug: Sjekk Hva index.html Inneholder

```bash
docker exec addon_local_printlib cat /app/frontend/dist/index.html
```

**Skal vise relative paths**:
```html
<script type="module" src="./assets/index-abc.js">
<link rel="stylesheet" href="./assets/index-xyz.css">
```

**IKKE absolute paths**:
```html
<script type="module" src="/assets/index-abc.js">
```

## Hvis Det Fortsatt Ikke Fungerer

### Sjekk Network Tab

Åpne DevTools → Network tab og se hvilken URL som faktisk lastes:

**Hvis**: `http://10.20.20.20:8123/assets/...`
- Base tag mangler eller fungerer ikke

**Hvis**: `http://10.20.20.20:8123/api/hassio_ingress/[token]/assets/...` men 404
- Filene eksisterer ikke eller serveres ikke riktig

### Test Direkte Asset Load

Åpne i browser:
```
http://10.20.20.20:8123/api/hassio_ingress/[DIN_TOKEN]/assets/
```

Skal vise directory listing eller 404 hvis ikke tilgjengelig.

## Permanent Løsning

Home Assistant add-ons som bruker Ingress MÅ:
1. Bygge med relative paths (`base: './'`)
2. Ha `<base href="./">` i index.html
3. Servere alle assets fra samme sted som index.html

Vår setup gjør alt dette, men noe er fortsatt feil i path resolution.

## Test Uten Ingress

For å teste om problemet er Ingress-spesifikt, åpne direkte:
```
http://10.20.20.20:8000
```

Hvis dette fungerer, er problemet Ingress-konfigurasjonen.

## Quick Debug Command

Kjør dette for komplett diagnose:

```bash
echo "=== Frontend Dist Files ==="
docker exec addon_local_printlib ls -la /app/frontend/dist/

echo "=== Index.html Content ==="
docker exec addon_local_printlib cat /app/frontend/dist/index.html

echo "=== Assets Directory ==="
docker exec addon_local_printlib ls -la /app/frontend/dist/assets/

echo "=== Backend Serving ==="
docker exec addon_local_printlib sh -c "grep -r 'Serving frontend' /app/app/"
```

Send output!
