# PrintLib Installation Guide

## Home Assistant Add-on Installation

### Prerequisites
- Home Assistant OS or Supervised
- Git server (Gitea, GitHub, GitLab, etc.) with repositories to connect

### Installation Steps

1. **Add Repository to Home Assistant**
   - Navigate to Settings → Add-ons → Add-on Store
   - Click the three dots menu (top right) → Repositories
   - Add this repository URL: `https://github.com/yourusername/printlib`
   - Click "Add"

2. **Install PrintLib Add-on**
   - Find "PrintLib" in the add-on store
   - Click on it
   - Click "Install"
   - Wait for installation to complete

3. **Configure Add-on**
   - Go to Configuration tab
   - Set your preferred log level (info recommended)
   - Click "Save"

4. **Start Add-on**
   - Go to Info tab
   - Toggle "Start on boot" if desired
   - Click "Start"
   - Wait for add-on to start (check logs for any errors)

5. **Access Web UI**
   - Enable "Show in sidebar" option
   - Click "Open Web UI" or access from sidebar
   - You should see the PrintLib interface

### Initial Setup

1. **Configure Your First Repository**
   - Click on "Repos" in the navigation
   - Click "Add Repository"
   - Fill in the details:
     - Name: My 3D Prints
     - URL: Your Git repository URL
     - Type: "My Repo" (if you want to upload) or "Import Repo" (read-only)
     - Auth: Select your authentication method
     - Enter token or SSH key if required
   - Click "Add Repository"
   - The repository will automatically sync

2. **Configure Printers (Optional)**
   - Click on "Printers" in the navigation
   - For OctoPrint:
     - Enter your OctoPrint URL (e.g., `http://octopi.local`)
     - Enter your API key (from OctoPrint Settings → API)
     - Click "Save & Test Connection"
   - For Bambu Connect:
     - The default URL scheme should work
     - Click "Save Configuration"

3. **Browse Library**
   - Click on "Library" in the navigation
   - You should see your items (after sync completes)
   - Click on any item to view details and 3D preview

## Standalone Installation

For development or non-Home Assistant deployments.

### Prerequisites
- Python 3.11 or higher
- Node.js 18 or higher
- Git installed
- Git LFS (optional, for large files)

### Backend Setup

```bash
# Clone repository
git clone https://github.com/yourusername/printlib.git
cd printlib/backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create environment file
cp .env.example .env

# Edit .env with your settings
# At minimum, set DATA_DIR to a writable location

# Initialize database and start server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend will be available at `http://localhost:8000`

### Frontend Setup (Development)

```bash
# In a new terminal
cd printlib/frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend dev server will be available at `http://localhost:5173`

### Frontend Build (Production)

```bash
cd printlib/frontend

# Build for production
npm run build

# Built files will be in frontend/dist/
# Backend will serve these automatically from /
```

### Running Both Together

For production, just run the backend - it will serve the built frontend:

```bash
cd printlib/backend
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Access the full application at `http://localhost:8000`

## Docker Installation

### Using Docker Compose

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  printlib:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/data
    environment:
      - DATABASE_URL=sqlite:////data/db.sqlite
      - DATA_DIR=/data
      - REPOS_DIR=/data/repos
      - CACHE_DIR=/data/cache
      - LOG_LEVEL=info
```

Build and run:

```bash
docker-compose up -d
```

### Using Docker

```bash
# Build image
docker build -t printlib -f addon/Dockerfile .

# Run container
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/data:/data \
  -e LOG_LEVEL=info \
  printlib
```

## Git Server Setup

### Gitea Example

1. **Install Gitea** (https://gitea.io)

2. **Create Repository**
   - Create new repository: "my-prints"
   - Initialize with README

3. **Set Up Repository Structure**
   ```bash
   git clone http://your-gitea/user/my-prints.git
   cd my-prints
   mkdir -p items/first-print
   ```

4. **Add an Item**
   Create `items/first-print/meta.json`:
   ```json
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
   ```

5. **Add STL File**
   ```bash
   # Copy your STL file
   cp /path/to/model.stl items/first-print/model.stl

   # Commit and push
   git add items/first-print/
   git commit -m "Add first print"
   git push
   ```

6. **Create Access Token**
   - In Gitea: Settings → Applications → Generate New Token
   - Give it a name: "PrintLib"
   - Select scopes: repo (all)
   - Copy the token

7. **Add to PrintLib**
   - In PrintLib, add repository with:
     - URL: http://your-gitea/user/my-prints.git
     - Auth Type: Token
     - Token: (paste token)

### Git LFS Setup (Optional)

For large STL/Gcode files:

```bash
# Enable LFS in repository
git lfs install
git lfs track "*.stl" "*.gcode"
git add .gitattributes
git commit -m "Enable Git LFS"
git push
```

In Gitea, enable LFS in app.ini:
```ini
[lfs]
ENABLED = true
```

## Verification

After installation:

1. Check that repositories sync successfully
2. Verify items appear in Library
3. Test 3D preview on an item
4. Try downloading an STL file
5. If configured, test printing to OctoPrint

## Troubleshooting

### Add-on won't start
- Check Home Assistant logs
- Verify configuration options
- Ensure sufficient disk space

### Repository sync fails
- Verify Git URL is correct
- Check authentication credentials
- Ensure network connectivity to Git server
- Check Jobs page for error details

### No items showing
- Verify repository structure matches spec
- Check that meta.json files are valid
- View Jobs page for indexing errors

### Thumbnail generation fails
- Check that STL files are valid
- Verify sufficient disk space
- Check Jobs page for error logs

### Can't connect to OctoPrint
- Verify OctoPrint URL is accessible
- Check API key is correct
- Ensure OctoPrint allows API access

## Next Steps

After installation:
- Read [Usage Guide](USAGE.md) for day-to-day operations
- Set up regular repository syncing
- Configure your printers
- Start organizing your print library!
