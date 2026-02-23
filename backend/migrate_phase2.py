#!/usr/bin/env python3
"""
Migration script to add Phase 2 fields to existing database.
This adds download_count, print_count, and merged_with_item_id to items table.
"""
import sqlite3
import sys
from pathlib import Path

def migrate_database(db_path: str):
    """Add new columns to items table if they don't exist"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    print(f"Migrating database: {db_path}")

    # Check existing columns
    cursor.execute("PRAGMA table_info(items)")
    existing_columns = {row[1] for row in cursor.fetchall()}
    print(f"Existing columns: {existing_columns}")

    migrations_applied = []

    # Add download_count if missing
    if 'download_count' not in existing_columns:
        print("Adding download_count column...")
        cursor.execute("ALTER TABLE items ADD COLUMN download_count INTEGER DEFAULT 0")
        migrations_applied.append('download_count')

    # Add print_count if missing
    if 'print_count' not in existing_columns:
        print("Adding print_count column...")
        cursor.execute("ALTER TABLE items ADD COLUMN print_count INTEGER DEFAULT 0")
        migrations_applied.append('print_count')

    # Add merged_with_item_id if missing
    if 'merged_with_item_id' not in existing_columns:
        print("Adding merged_with_item_id column...")
        cursor.execute("ALTER TABLE items ADD COLUMN merged_with_item_id TEXT")
        migrations_applied.append('merged_with_item_id')

    conn.commit()
    conn.close()

    if migrations_applied:
        print(f"✓ Migration complete. Added columns: {', '.join(migrations_applied)}")
    else:
        print("✓ No migration needed - all columns already exist")

    return len(migrations_applied) > 0

if __name__ == "__main__":
    # Default database path
    db_path = "/data/printlib.db"

    if len(sys.argv) > 1:
        db_path = sys.argv[1]

    if not Path(db_path).exists():
        print(f"Error: Database file not found: {db_path}")
        sys.exit(1)

    try:
        migrate_database(db_path)
        print("\n✓ Database migration successful!")
    except Exception as e:
        print(f"\n✗ Migration failed: {e}")
        sys.exit(1)
