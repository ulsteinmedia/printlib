# PrintLib Quick Start

Get up and running with PrintLib in 5 minutes.

## For Home Assistant Users

### 1. Install Add-on
```
Settings → Add-ons → Add-on Store →
Menu (⋮) → Repositories → Add this repo URL
Find "PrintLib" → Install → Start
```

### 2. Configure First Repository

1. Open PrintLib from sidebar
2. Go to "Repos"
3. Click "Add Repository"
4. Fill in:
   - Name: "My Prints"
   - URL: Your Git repository URL
   - Type: "My Repo" (if you want to upload) or "Import Repo"
   - Auth: Your Git credentials
5. Click "Add Repository"

### 3. Browse Library

1. Go to "Library"
2. Wait for sync to complete
3. Click any item to view in 3D
4. Download or print!

### 4. Configure Printers (Optional)

**OctoPrint:**
1. Go to "Printers"
2. Enter OctoPrint URL and API key
3. Test connection

**Bambu Connect:**
1. Enter URL scheme (default works)
2. Save

Done! You're ready to go.

## For Standalone Users

### Prerequisites
- Python 3.11+
- Node.js 18+
- Git

### 1. Clone and Install

```bash
# Clone repo
git clone https://github.com/yourusername/printlib.git
cd printlib

# Install backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Install frontend
cd ../frontend
npm install
```

### 2. Start Development Servers

Terminal 1 (Backend):
```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload
```

Terminal 2 (Frontend):
```bash
cd frontend
npm run dev
```

Open `http://localhost:5173`

### 3. Production Build

```bash
# Build frontend
cd frontend
npm run build

# Run backend (serves frontend)
cd ../backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`

## First Repository Setup

### Option 1: Use Existing Gitea/GitHub Repo

If you already have a repo:
1. Make sure it follows the structure (see below)
2. Add it in PrintLib with your credentials
3. Sync and browse!

### Option 2: Create New Repository

1. **Create repo in your Git provider**
   - GitHub, GitLab, Gitea, etc.
   - Name it something like "my-3d-prints"

2. **Clone locally**
   ```bash
   git clone https://your-git-server/user/my-3d-prints.git
   cd my-3d-prints
   ```

3. **Add your first item**
   ```bash
   mkdir -p items/first-print
   ```

4. **Create meta.json**
   ```bash
   cat > items/first-print/meta.json << 'EOF'
   {
     "id": "first-print",
     "title": "My First Print",
     "description": "A test print",
     "tags": ["test"],
     "files": {
       "stl": "model.stl"
     },
     "createdAt": "2026-02-11T10:00:00Z",
     "updatedAt": "2026-02-11T10:00:00Z"
   }
   EOF
   ```

5. **Add your STL file**
   ```bash
   cp /path/to/your/model.stl items/first-print/model.stl
   ```

6. **Commit and push**
   ```bash
   git add items/first-print/
   git commit -m "Add first print"
   git push
   ```

7. **Add repo to PrintLib**
   - Use the repo URL
   - Add your credentials
   - Sync
   - Item appears!

## Repository Structure

Your repo must follow this structure:

```
my-3d-prints/
├── items/
│   ├── item-one/
│   │   ├── model.stl       ← Required
│   │   ├── print.gcode     ← Optional
│   │   ├── meta.json       ← Required
│   │   └── thumb.png       ← Optional (auto-generated)
│   └── item-two/
│       ├── model.stl
│       └── meta.json
└── README.md               ← Optional
```

## What's Next?

- **Read [INSTALL.md](docs/INSTALL.md)** for detailed installation
- **Read [USAGE.md](docs/USAGE.md)** for full feature guide
- **Check [README.md](README.md)** for architecture details
- **Set up Git LFS** for large files
- **Configure automatic syncing** for your repos
- **Add more repositories** (read-only community libraries)

## Common Issues

**Items not showing?**
- Check Jobs page for sync errors
- Verify meta.json format
- Ensure model.stl exists

**Can't sync?**
- Verify Git URL
- Check credentials
- Test network connectivity

**Print not working?**
- Verify printer settings
- Check gcode file exists
- View job logs

## Getting Help

- GitHub Issues: Report bugs
- Discussions: Ask questions
- Docs: Full documentation in `/docs`

Happy printing! 🎉
