# PrintLib Usage Guide

## Daily Usage

### Browsing the Library

1. **View All Items**
   - Click "Library" in the navigation
   - Items are displayed in grid or list view
   - Toggle view mode with the buttons in the top right

2. **Search Items**
   - Use the search bar to find items by title or description
   - Search is case-insensitive and searches both fields

3. **Filter by Tags**
   - Click on any tag chip to filter items with that tag
   - Click "All" to clear the filter
   - Tags are automatically collected from all items

4. **View Item Details**
   - Click on any item card
   - View 3D model (rotate with mouse/touch)
   - Read description and metadata
   - See available files (STL, Gcode)
   - Access print actions

### Downloading Files

From Library view:
- Click "STL" button for quick STL download
- Click "Print" button if gcode is available

From Item detail view:
- Click "Download STL" or "Download Gcode"
- Files download directly to your computer

### Printing

#### OctoPrint

If OctoPrint is configured:

1. **Upload Only**
   - In item detail, click "Send to OctoPrint"
   - File uploads but doesn't start printing
   - You can start it manually from OctoPrint

2. **Upload and Start**
   - In item detail, click "Send to OctoPrint & Start"
   - File uploads and printing starts automatically

3. **Monitor Progress**
   - Go to Jobs page to see upload status
   - Check OctoPrint interface for print progress

#### Bambu Connect

If Bambu Connect is configured:

1. In item detail, click "Open in Bambu Connect"
2. Your browser attempts to launch Bambu Connect
3. The file is imported into Bambu Connect
4. If URL scheme doesn't work:
   - Use "Download Gcode" button
   - Manually drag file into Bambu Connect

### Managing Repositories

#### View Repositories

1. Click "Repos" in navigation
2. See all configured repositories
3. View sync status and last sync time

#### Add Repository

1. Click "Add Repository"
2. Fill in the form:
   - **Name**: Friendly name for display
   - **Repository URL**: Git clone URL
   - **Type**:
     - "My Repo" - You can upload items
     - "Import Repo" - Read-only, browse only
   - **Auth Type**:
     - None - Public repositories
     - Token - HTTPS with personal access token
     - SSH - SSH key authentication
   - **Sync Mode**:
     - Manual - Sync only when you click sync
     - Automatic - Sync at regular intervals
   - **Interval**: Minutes between syncs (if automatic)
   - **Git LFS**: Check if repository uses LFS

3. Click "Add Repository"
4. Repository syncs automatically

#### Sync Repository

- Click the refresh icon on any repository
- Watch Jobs page for progress
- Items appear in Library after sync completes

#### Delete Repository

- Click trash icon on repository
- Confirm deletion
- Items from this repo are removed from Library
- Local clone is preserved (for safety)

### Uploading Items (My Repo Only)

If you have a "My Repo" (write) repository:

1. **Prepare Files**
   - STL file (required)
   - Gcode file (optional)
   - Title and description
   - Tags (optional)

2. **Upload**
   - Method 1: Via API (see API docs)
   - Method 2: Manually via Git:
     ```bash
     cd /path/to/repo
     mkdir -p items/my-new-item
     # Add model.stl
     # Create meta.json
     git add items/my-new-item
     git commit -m "Add new item"
     git push
     ```
   - PrintLib will detect the new item on next sync

3. **Verify**
   - Trigger sync for the repository
   - Check Jobs page for indexing
   - Item appears in Library

### Monitoring Jobs

1. Click "Jobs" in navigation
2. See all background tasks:
   - Repository syncs
   - Thumbnail generation
   - Print operations

3. Click on any job to see:
   - Status (queued, running, done, error)
   - Start and finish times
   - Full log output
   - Error messages if failed

4. Jobs auto-refresh every 5 seconds

## Advanced Usage

### Scheduled Syncing

For repositories with automatic sync:

1. Go to Repos settings
2. Edit repository
3. Set Sync Mode to "Automatic"
4. Set interval (e.g., 10 minutes)
5. Save

Repository will sync automatically in the background.

### Managing Git Credentials

#### Updating Token

1. Generate new token in your Git provider
2. Go to Repos settings
3. Edit the repository
4. Update the token field
5. Save

#### SSH Key Management

For SSH authentication:

1. Generate key pair:
   ```bash
   ssh-keygen -t ed25519 -C "printlib"
   ```

2. Add public key to Git provider

3. In PrintLib:
   - Edit repository
   - Set Auth Type to SSH
   - Provide path to private key

### Organizing with Tags

Best practices for tags:

- **Categories**: printer, tool, decoration, functional
- **Materials**: pla, petg, abs, tpu
- **Sizes**: small, medium, large
- **Difficulty**: easy, intermediate, advanced
- **Projects**: kitchen, garage, office

Example meta.json:
```json
{
  "tags": ["functional", "kitchen", "pla", "small", "easy"]
}
```

### Git LFS Best Practices

Enable LFS for large files:

```bash
cd /path/to/repo
git lfs install
git lfs track "*.stl" "*.gcode"
git add .gitattributes
git commit -m "Enable LFS"
git push
```

Benefits:
- Faster clones
- Smaller repository size
- Better performance

### Multiple Repositories

You can add multiple repositories:

- **My Main Prints** (write) - Your personal collection
- **Community Library** (read) - Shared designs
- **Work Projects** (write) - Professional prints
- **Printables Import** (read) - Downloaded models

Each repository syncs independently.

### Thumbnail Generation

Thumbnails are generated automatically:

- **Read Repos**: Thumbnails cached locally
- **Write Repos**: Thumbnails committed to repository

To force regeneration:
- Delete thumbnail from cache
- Trigger sync
- Background job generates new thumbnail

## Troubleshooting

### Item Not Showing

1. Check repository synced successfully
2. Verify meta.json is valid
3. Ensure model.stl exists
4. Check Jobs page for errors

### Sync Failed

1. View job log for error details
2. Common issues:
   - Invalid credentials
   - Network connectivity
   - Repository not found
   - Merge conflicts (write repos)

### Thumbnail Not Generating

1. Verify STL file is valid
2. Check Jobs page for error
3. Ensure sufficient disk space
4. Try re-syncing repository

### Print Failed

1. For OctoPrint:
   - Verify OctoPrint is online
   - Check API key is valid
   - Ensure gcode file exists
   - View job log for details

2. For Bambu Connect:
   - Ensure Bambu Connect is installed
   - Try downloading file manually
   - Check browser allows URL scheme

## Tips and Tricks

### Quick Actions

- **Keyboard**: (Future feature) Press `/` to focus search
- **Bulk Operations**: Use Git directly for bulk changes
- **Backup**: Your Git repository is your backup

### Performance

- Use Git LFS for large files
- Set reasonable sync intervals
- Clean up old cached thumbnails periodically

### Collaboration

For shared repositories:
- Use clear naming conventions
- Add detailed descriptions
- Tag consistently
- Document in README

### Workflow Examples

**Personal Library Workflow**:
1. Design or download STL
2. Slice in your slicer
3. Add to Git repository
4. PrintLib syncs automatically
5. Browse and print from library

**Team Workflow**:
1. Team member uploads design
2. Others sync repository
3. Review 3D preview
4. Print and provide feedback
5. Update design based on feedback

## Getting Help

- Check logs in Jobs page
- Review error messages
- Check GitHub issues
- Ask in discussions
