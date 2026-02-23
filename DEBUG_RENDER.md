# Debug: Ingen Innhold Vises

## Scenario

- ✅ Mørk bakgrunn (CSS lastes)
- ✅ Ingen JavaScript errors
- ❌ Ingen navigasjon eller innhold vises

## Mulige Årsaker

### 1. React Rendrer, Men Innhold Er Usynlig

**Sjekk**:
1. Åpne DevTools → **Elements** tab
2. Finn `<div id="root">`
3. Ekspander den

**Hvis du ser**:
```html
<div id="root">
  <div class="min-h-screen bg-gray-900 text-gray-100">
    <nav class="bg-gray-800 ...">
      <!-- Navigasjon her -->
    </nav>
    <main class="container ...">
      <!-- Innhold her -->
    </main>
  </div>
</div>
```

Da **rendrer React**, men noe er galt med styling/layout.

**Hvis du ser**:
```html
<div id="root"></div>
```

Da **rendrer ikke React** i det hele tatt.

### 2. Tailwind CSS Mangler Klasser

Tailwind kan ha mislyktes i å generere klasser under build.

**Test**: Legg til inline style for debugging.

Åpne [frontend/src/App.tsx](frontend/src/App.tsx) og legg til inline style:

```tsx
<nav className="bg-gray-800 border-b border-gray-700" style={{backgroundColor: '#1f2937', padding: '1rem'}}>
```

Hvis navigasjonen vises MED inline style men IKKE uten, er det Tailwind-problemet.

### 3. Container Width Problem

`container mx-auto` kan være 0 width på små skjermer.

**Quick fix**: Endre [App.tsx](frontend/src/App.tsx):

```tsx
<div className="container mx-auto px-4">
```

Til:

```tsx
<div className="w-full max-w-7xl mx-auto px-4">
```

### 4. Height Problem

`min-h-screen` kan ikke fungere riktig.

**Sjekk**: Ser du noe hvis du scroller ned?

### 5. Text Color Problem

Hvis tekst er svart på svart bakgrunn...

**Test**: Legg til inline style:

```tsx
<span style={{color: 'white'}}>PrintLib</span>
```

## Quick Debug: Legg Til Border

Endre App.tsx midlertidig:

```tsx
<nav className="bg-gray-800 border-b border-gray-700" style={{border: '5px solid red'}}>
```

Hvis du ser en rød border, rendrer navigasjonen men innholdet er usynlig.

## Sjekk Computed Styles

1. Inspiser `<nav>` element i DevTools
2. Gå til **Computed** tab
3. Sjekk:
   - `display` - skal være `block`
   - `height` - skal være høyere enn 0
   - `background-color` - skal være mørk grå
   - `visibility` - skal være `visible`
   - `opacity` - skal være `1`

## Test Med Enkel HTML

Legg til helt øverst i App.tsx, før return:

```tsx
function App() {
  console.log('App rendering!');

  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <h1 style={{color: 'red', fontSize: '48px'}}>TEST</h1>
        <div className="min-h-screen bg-gray-900 text-gray-100">
```

Hvis du ser "TEST" i rødt, rendrer React. Hvis ikke, er det React-problem.

## Mest Sannsynlige Fix

Basert på symptomene (mørk bakgrunn men intet annet), er det sannsynligvis:

1. **Navigasjon rendrer men er 0px høy** - Height/layout problem
2. **Text er usynlig** - Color eller opacity problem
3. **Container er 0px bred** - Width problem

**Test i Console**:

```javascript
document.querySelector('nav')?.getBoundingClientRect()
// Skal vise height > 0

document.querySelector('.container')?.getBoundingClientRect()
// Skal vise width > 0
```

## Restart Add-on

Siden du endret App.tsx, må du rebuilde:

```bash
ha addons rebuild local_printlib
```

ELLER prøv bare restart først (raskere):

```bash
ha addons restart local_printlib
```

Restart kan fungere hvis bare App.tsx endret seg.
