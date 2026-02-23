# PrintLib - Git-backed 3D Print Library

PrintLib is a web application for managing 3D print files using Git as the storage backend. It's designed to be deployed as a Home Assistant add-on but can also run standalone.

## 🏠 Home Assistant Local Add-on - READY!

**PrintLib is ready to install as a local Home Assistant add-on!**

👉 **Quick Install Guide**: See [HOME_ASSISTANT_READY.md](HOME_ASSISTANT_READY.md)

👉 **Detailed Instructions**: See [LOCAL_ADDON_SETUP.md](LOCAL_ADDON_SETUP.md) (Norwegian)

### Quick Steps:
1. Copy `printlib` folder to `/addons/` in Home Assistant (via Samba or SSH)
2. Reload add-ons in Home Assistant UI
3. Install PrintLib from "Local add-ons"
4. Start and configure!

**No pre-build required** - Everything builds automatically in Home Assistant! 🎉

---

## Features

- **Git-backed Storage**: All models stored in Git repositories
- **Two Repository Types**:
  - **My Repo (Write)**: Upload and manage your own models
  - **Import Repos (Read-only)**: Browse and print from external libraries
- **3D Preview**: Interactive STL viewer using Three.js
- **Print Integration**:
  - OctoPrint: Upload and start prints
  - Bambu Connect: Launch via URL scheme
- **Automatic Sync**: Scheduled repository synchronization
- **Thumbnail Generation**: Automatic thumbnail creation for STL files
- **Tag-based Organization**: Filter and search by tags
- **Background Jobs**: Track sync and print operations

## Architecture

### Backend (Python FastAPI)
- FastAPI REST API
- SQLite database for indexing
- Git CLI for repository operations
- APScheduler for background jobs
- Trimesh for STL thumbnail generation

### Frontend (React)
- React 18 with TypeScript
- Vite for bundling
- TanStack Query for data fetching
- React Three Fiber for 3D rendering
- Tailwind CSS for styling

## Installation

### As Home Assistant Add-on

1. Add this repository to your Home Assistant add-on store
2. Install the PrintLib add-on
3. Start the add-on
4. Access via the sidebar

### Standalone Deployment

#### Requirements
- Python 3.11+
- Node.js 18+
- Git

#### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Run server
uvicorn app.main:app --reload
```

#### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend dev server will proxy API requests to `http://localhost:8000`.

#### Production Build

```bash
# Build frontend
cd frontend
npm run build

# The backend will serve the built frontend from /
cd ../backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Configuration

### Environment Variables

- `DATABASE_URL`: SQLite database path (default: `sqlite:///./printlib.db`)
- `DATA_DIR`: Data directory (default: `/data`)
- `REPOS_DIR`: Repository storage (default: `/data/repos`)
- `CACHE_DIR`: Cache directory (default: `/data/cache`)
- `LOG_LEVEL`: Logging level (default: `INFO`)
- `ALLOW_STANDALONE_AUTH`: Enable auth for standalone mode (default: `false`)

### Repository Setup

Repositories must follow this structure:

```
repo/
└── items/
    └── <item-id>/
        ├── model.stl       # Required
        ├── print.gcode     # Optional
        ├── meta.json       # Required
        └── thumb.png       # Optional (auto-generated if missing)
```

### meta.json Schema

```json
{
  "id": "item-id",
  "title": "Item Title",
  "description": "Item description",
  "tags": ["tag1", "tag2"],
  "files": {
    "stl": "model.stl",
    "gcode": "print.gcode"
  },
  "createdAt": "2026-02-11T10:00:00Z",
  "updatedAt": "2026-02-11T10:00:00Z",
  "source": {
    "repoId": 1,
    "repoUrl": "https://gitea.example.com/user/repo.git",
    "commit": "abc123"
  }
}
```

## Git Authentication

### HTTPS with Token

1. Create a Personal Access Token in your Git provider
2. Add repository with Auth Type: Token
3. Paste your token

### SSH Key

1. Generate SSH key: `ssh-keygen -t ed25519 -C "printlib@homeassistant"`
2. Add public key to your Git provider
3. Configure repository with Auth Type: SSH
4. Provide path to private key

### Git LFS

For large files, enable Git LFS on your repository:

```bash
git lfs install
git lfs track "*.stl" "*.gcode"
git add .gitattributes
git commit -m "Enable LFS"
```

## API Documentation

Once running, visit `http://localhost:8000/docs` for interactive API documentation.

### Key Endpoints

- `GET /api/repos` - List repositories
- `POST /api/repos` - Add repository
- `POST /api/repos/{id}/sync` - Trigger sync
- `GET /api/items` - List items (with filtering)
- `GET /api/items/{id}` - Get item details
- `POST /api/items` - Upload new item (to My Repo)
- `GET /api/items/{id}/download?file_type=stl|gcode` - Download file
- `POST /api/print/octoprint` - Send to OctoPrint
- `POST /api/print/bambu-connect` - Generate Bambu Connect URL
- `GET /api/jobs` - List jobs

## Development

### Running Tests

```bash
cd backend
pytest tests/
```

### Code Structure

```
printlib/
├── backend/
│   ├── app/
│   │   ├── api/          # API routes
│   │   ├── models.py     # Database models
│   │   ├── schemas.py    # Pydantic schemas
│   │   ├── database.py   # Database setup
│   │   ├── config.py     # Configuration
│   │   ├── git_engine.py # Git operations
│   │   ├── indexer.py    # Repository indexing
│   │   ├── thumbnail.py  # Thumbnail generation
│   │   ├── job_queue.py  # Job queue
│   │   ├── job_handlers.py # Job handlers
│   │   ├── print_connectors.py # Printer integrations
│   │   └── main.py       # FastAPI app
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── pages/        # Page components
│   │   ├── lib/          # API client & utils
│   │   ├── types/        # TypeScript types
│   │   └── App.tsx
│   └── package.json
├── addon/                # Home Assistant add-on files
└── docs/
```

## Troubleshooting

### Repository won't sync
- Check Git credentials
- Verify repository URL
- Check network connectivity
- View job logs in Jobs page

### Thumbnail not generating
- Ensure STL file is valid
- Check disk space
- View job logs

### OctoPrint connection fails
- Verify OctoPrint URL
- Check API key
- Ensure OctoPrint is accessible from PrintLib

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License

## Support

For issues and questions, please open an issue on GitHub.
