export interface Repo {
  id: number;
  name: string;
  repo_url: string;
  repo_type: 'write' | 'read';
  auth_type: 'none' | 'token' | 'ssh';
  local_path: string;
  default_branch: string;
  sync_mode: string;
  sync_interval_minutes: number;
  lfs_enabled: boolean;
  last_sync_at: string | null;
  last_sync_status: 'ok' | 'error' | 'never';
  last_sync_error: string | null;
  created_at: string;
  updated_at: string;
}

export interface ItemFile {
  id: number;
  item_id: string;
  file_path: string;
  file_type: string;
  display_name: string;
  notes?: string;
  metadata_json?: string;
  uploaded_at: string;
  repo_id?: number;
}

export interface ItemActivity {
  id: number;
  item_id: string;
  activity_type: 'download' | 'print_octoprint' | 'print_bambu' | 'view' | 'edit';
  file_type?: string;
  destination?: string;
  notes?: string;
  created_at: string;
}

export interface Item {
  id: string;
  repo_id: number;
  title: string;
  description: string | null;
  tags: string[];
  notes?: string;
  stl_path: string;
  gcode_path: string | null;
  thumb_path: string | null;
  created_at: string | null;
  updated_at: string | null;
  repo_name?: string;
  files?: ItemFile[];
  activity_log?: ItemActivity[];
  download_count?: number;
  print_count?: number;
  merged_with_item_id?: string;
}

export interface Job {
  id: number;
  type: 'repo_sync' | 'thumb_gen' | 'print_octoprint' | 'bambu_connect';
  status: 'queued' | 'running' | 'done' | 'error';
  started_at: string | null;
  finished_at: string | null;
  log_text: string | null;
  created_at: string;
}

export interface ItemListResponse {
  items: Item[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface RepoCreate {
  name: string;
  repo_url: string;
  repo_type: 'write' | 'read';
  auth_type?: 'none' | 'token' | 'ssh';
  token?: string;
  ssh_key?: string;
  default_branch?: string;
  sync_mode?: string;
  sync_interval_minutes?: number;
  lfs_enabled?: boolean;
}

export interface ItemCreate {
  repo_id: number;
  title: string;
  description?: string;
  tags?: string[];
  stl_file: File;
  gcode_file?: File;
}

export interface PrinterSettings {
  octoprint: {
    configured: boolean;
  };
  bambu_connect: {
    configured: boolean;
  };
}
