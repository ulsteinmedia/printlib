import axios from 'axios';
import type { Repo, Item, Job, ItemListResponse, RepoCreate, ItemCreate, PrinterSettings } from '../types';

// Detect if we're running under Home Assistant Ingress
const detectIngressPath = (): string => {
  const href = window.location.href;
  const pathname = window.location.pathname;

  console.log('[api] Detection debug:', {
    href,
    pathname,
    origin: window.location.origin,
    host: window.location.host,
  });

  // Check for new Ingress format: /hassio/ingress/addon_slug
  if (href.includes('/hassio/ingress/')) {
    const match = href.match(/\/hassio\/ingress\/([^/]+)/);
    if (match) {
      const ingressPath = `/hassio/ingress/${match[1]}`;
      console.log('[api] Detected new Ingress format:', ingressPath);
      return ingressPath;
    }
  }

  // Check for old Ingress format: /api/hassio_ingress/[token]
  if (pathname.includes('/api/hassio_ingress/')) {
    const match = pathname.match(/^(\/api\/hassio_ingress\/[^/]+)/);
    if (match) {
      const ingressPath = match[1];
      console.log('[api] Detected old Ingress format:', ingressPath);
      return ingressPath;
    }
  }

  console.log('[api] No Ingress path detected, using direct API');
  return '';
};

const ingressPath = detectIngressPath();

const getBaseURL = () => {
  return ingressPath ? `${ingressPath}/api` : '/api';
};

const api = axios.create({
  baseURL: getBaseURL(),
});

// Export helper to construct full URLs for download links
export const getDownloadURL = (itemId: string, fileType: 'stl' | 'gcode' | 'thumb' | 'meta'): string => {
  const baseURL = getBaseURL();
  const path = `${baseURL}/items/${itemId}/download?file_type=${fileType}`;

  // For STL loader and downloads, we need absolute URLs
  // Construct full URL with current origin
  const fullUrl = `${window.location.origin}${path}`;

  // Debug logging
  console.log('[getDownloadURL] Debug:', {
    itemId,
    fileType,
    ingressPath,
    baseURL,
    path,
    fullUrl
  });

  return fullUrl;
};

// Repos
export const fetchRepos = async (): Promise<Repo[]> => {
  const { data } = await api.get('/repos');
  return data;
};

export const createRepo = async (repo: RepoCreate): Promise<Repo> => {
  const { data } = await api.post('/repos', repo);
  return data;
};

export const updateRepo = async (id: number, updates: Partial<RepoCreate>): Promise<Repo> => {
  const { data } = await api.patch(`/repos/${id}`, updates);
  return data;
};

export const deleteRepo = async (id: number): Promise<void> => {
  await api.delete(`/repos/${id}`);
};

export const syncRepo = async (id: number): Promise<{ job_id: number }> => {
  const { data } = await api.post(`/repos/${id}/sync`);
  return data;
};

// Items
export const fetchItems = async (params?: {
  repo_id?: number;
  q?: string;
  tag?: string;
  page?: number;
  page_size?: number;
}): Promise<ItemListResponse> => {
  const { data } = await api.get('/items', { params });
  return data;
};

export const fetchItem = async (id: string): Promise<Item> => {
  const { data } = await api.get(`/items/${id}`);
  return data;
};

export const createItem = async (itemData: ItemCreate): Promise<Item> => {
  const formData = new FormData();
  formData.append('repo_id', itemData.repo_id.toString());
  formData.append('title', itemData.title);
  if (itemData.description) formData.append('description', itemData.description);
  if (itemData.tags) formData.append('tags', JSON.stringify(itemData.tags));
  formData.append('stl_file', itemData.stl_file);
  if (itemData.gcode_file) formData.append('gcode_file', itemData.gcode_file);

  const { data } = await api.post('/items', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const updateItem = async (id: string, updates: {
  title?: string;
  description?: string;
  tags?: string[];
  notes?: string;
}): Promise<Item> => {
  const { data } = await api.patch(`/items/${id}`, updates);
  return data;
};

export const downloadFile = async (id: string, fileType: 'stl' | 'gcode' | 'meta' | 'thumb'): Promise<string> => {
  // Returns blob URL
  const response = await api.get(`/items/${id}/download`, {
    params: { file_type: fileType },
    responseType: 'blob',
  });
  return URL.createObjectURL(response.data);
};

// Print
export const printOctoprint = async (itemId: string, start: boolean): Promise<{ job_id: number }> => {
  const { data } = await api.post('/print/octoprint', { item_id: itemId, start });
  return data;
};

export const printBambuConnect = async (itemId: string, fileType: 'stl' | 'gcode'): Promise<{
  launch_url: string;
  download_url: string;
}> => {
  const { data } = await api.post('/print/bambu-connect', { item_id: itemId, file_type: fileType });
  return data;
};

export const configurePrinter = async (type: 'octoprint' | 'bambu-connect', config: any): Promise<void> => {
  await api.post(`/print/settings/${type}`, config);
};

export const fetchPrinterSettings = async (): Promise<PrinterSettings> => {
  const { data } = await api.get('/print/settings');
  return data;
};

// Jobs
export const fetchJobs = async (params?: {
  job_type?: string;
  status?: string;
  limit?: number;
}): Promise<Job[]> => {
  const { data } = await api.get('/jobs', { params });
  return data;
};

export const fetchJob = async (id: number): Promise<Job> => {
  const { data } = await api.get(`/jobs/${id}`);
  return data;
};

// Item Files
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

export const uploadItemFile = async (
  itemId: string,
  file: File,
  fileType: string,
  displayName?: string,
  notes?: string
): Promise<ItemFile> => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('file_type', fileType);
  if (displayName) formData.append('display_name', displayName);
  if (notes) formData.append('notes', notes);

  const { data } = await api.post(`/items/${itemId}/files`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const fetchItemFiles = async (itemId: string): Promise<ItemFile[]> => {
  const { data } = await api.get(`/items/${itemId}/files`);
  return data;
};

export const updateItemFile = async (
  itemId: string,
  fileId: number,
  updates: {
    display_name?: string;
    notes?: string;
    metadata_json?: string;
  }
): Promise<ItemFile> => {
  const { data } = await api.patch(`/items/${itemId}/files/${fileId}`, updates);
  return data;
};

export const deleteItemFile = async (itemId: string, fileId: number): Promise<void> => {
  await api.delete(`/items/${itemId}/files/${fileId}`);
};

export const downloadItemFile = (itemId: string, fileId: number): string => {
  const baseURL = getBaseURL();
  return `${window.location.origin}${baseURL}/items/${itemId}/files/${fileId}/download`;
};

// Item Merging
export const mergeItems = async (sourceItemId: string, targetItemId: string): Promise<void> => {
  await api.post('/items/merge', {
    source_item_id: sourceItemId,
    target_item_id: targetItemId,
  });
};

export const unmergeItem = async (itemId: string): Promise<void> => {
  await api.post('/items/unmerge', { item_id: itemId });
};

export const getMergedItem = async (itemId: string): Promise<Item> => {
  const { data } = await api.get(`/items/${itemId}/merged`);
  return data;
};
