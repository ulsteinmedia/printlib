import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, RefreshCw, Trash2, Check, X } from 'lucide-react';
import { fetchRepos, createRepo, deleteRepo, syncRepo } from '../lib/api';
import { formatDateTime } from '../lib/utils';
import type { RepoCreate } from '../types';

export default function ReposSettingsPage() {
  const [showAddForm, setShowAddForm] = useState(false);
  const queryClient = useQueryClient();

  const { data: repos, isLoading } = useQuery({
    queryKey: ['repos'],
    queryFn: fetchRepos,
  });

  const createMutation = useMutation({
    mutationFn: createRepo,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['repos'] });
      setShowAddForm(false);
    },
    onError: (error: any) => {
      console.error('Failed to create repo:', error);
      const errorMsg = error.response?.data?.detail || error.message || 'Unknown error';
      alert(`Failed to create repository: ${errorMsg}`);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteRepo,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['repos'] });
    },
  });

  const syncMutation = useMutation({
    mutationFn: syncRepo,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['repos'] });
      alert('Sync job enqueued');
    },
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Repositories</h1>

        <button
          onClick={() => setShowAddForm(true)}
          className="flex items-center space-x-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg transition"
        >
          <Plus className="w-5 h-5" />
          <span>Add Repository</span>
        </button>
      </div>

      {/* Add form */}
      {showAddForm && (
        <AddRepoForm
          onSubmit={(data) => createMutation.mutate(data)}
          onCancel={() => setShowAddForm(false)}
          isSubmitting={createMutation.isPending}
        />
      )}

      {/* Repos list */}
      {isLoading ? (
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
        </div>
      ) : repos && repos.length === 0 ? (
        <div className="text-center py-12 text-gray-400">
          <p>No repositories configured</p>
        </div>
      ) : (
        <div className="space-y-4">
          {repos?.map((repo) => (
            <div key={repo.id} className="bg-gray-800 rounded-lg p-6">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center space-x-3 mb-2">
                    <h3 className="text-xl font-semibold">{repo.name}</h3>
                    <span
                      className={`px-2 py-1 rounded text-xs ${
                        repo.repo_type === 'write'
                          ? 'bg-green-900 text-green-200'
                          : 'bg-blue-900 text-blue-200'
                      }`}
                    >
                      {repo.repo_type === 'write' ? 'My Repo' : 'Import'}
                    </span>
                    <span
                      className={`px-2 py-1 rounded text-xs ${
                        repo.last_sync_status === 'ok'
                          ? 'bg-green-900 text-green-200'
                          : repo.last_sync_status === 'error'
                          ? 'bg-red-900 text-red-200'
                          : 'bg-gray-700 text-gray-300'
                      }`}
                    >
                      {repo.last_sync_status === 'ok' && <Check className="w-3 h-3 inline mr-1" />}
                      {repo.last_sync_status === 'error' && <X className="w-3 h-3 inline mr-1" />}
                      {repo.last_sync_status === 'ok'
                        ? 'Synced'
                        : repo.last_sync_status === 'error'
                        ? 'Error'
                        : 'Never synced'}
                    </span>
                  </div>

                  <p className="text-sm text-gray-400 mb-3">{repo.repo_url}</p>

                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <span className="text-gray-400">Branch:</span>{' '}
                      <span className="text-gray-200">{repo.default_branch}</span>
                    </div>
                    <div>
                      <span className="text-gray-400">Auth:</span>{' '}
                      <span className="text-gray-200">{repo.auth_type}</span>
                    </div>
                    <div>
                      <span className="text-gray-400">Sync mode:</span>{' '}
                      <span className="text-gray-200">
                        {repo.sync_mode}
                        {repo.sync_mode === 'interval' && ` (${repo.sync_interval_minutes}m)`}
                      </span>
                    </div>
                    {repo.last_sync_at && (
                      <div>
                        <span className="text-gray-400">Last sync:</span>{' '}
                        <span className="text-gray-200">{formatDateTime(repo.last_sync_at)}</span>
                      </div>
                    )}
                  </div>

                  {repo.last_sync_error && (
                    <div className="mt-3 p-3 bg-red-900/20 border border-red-500 rounded text-sm text-red-200">
                      {repo.last_sync_error}
                    </div>
                  )}
                </div>

                <div className="flex items-center space-x-2 ml-4">
                  <button
                    onClick={() => syncMutation.mutate(repo.id)}
                    disabled={syncMutation.isPending}
                    className="p-2 bg-gray-700 hover:bg-gray-600 rounded transition disabled:opacity-50"
                    title="Sync now"
                  >
                    <RefreshCw className="w-5 h-5" />
                  </button>

                  <button
                    onClick={() => {
                      if (confirm(`Delete repository "${repo.name}"?`)) {
                        deleteMutation.mutate(repo.id);
                      }
                    }}
                    disabled={deleteMutation.isPending}
                    className="p-2 bg-red-900 hover:bg-red-800 rounded transition disabled:opacity-50"
                    title="Delete"
                  >
                    <Trash2 className="w-5 h-5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

interface AddRepoFormProps {
  onSubmit: (data: RepoCreate) => void;
  onCancel: () => void;
  isSubmitting: boolean;
}

function AddRepoForm({ onSubmit, onCancel, isSubmitting }: AddRepoFormProps) {
  const [formData, setFormData] = useState<RepoCreate>({
    name: '',
    repo_url: '',
    repo_type: 'read',
    auth_type: 'none',
    default_branch: 'main',
    sync_mode: 'manual',
    sync_interval_minutes: 10,
    lfs_enabled: false,
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(formData);
  };

  return (
    <form onSubmit={handleSubmit} className="bg-gray-800 rounded-lg p-6 space-y-4">
      <h3 className="text-xl font-semibold mb-4">Add New Repository</h3>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-2">Name</label>
          <input
            type="text"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            required
            className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-2">Type</label>
          <select
            value={formData.repo_type}
            onChange={(e) =>
              setFormData({ ...formData, repo_type: e.target.value as 'write' | 'read' })
            }
            className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="read">Import Repo (Read-only)</option>
            <option value="write">My Repo (Write)</option>
          </select>
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium mb-2">Repository URL</label>
        <input
          type="url"
          value={formData.repo_url}
          onChange={(e) => setFormData({ ...formData, repo_url: e.target.value })}
          required
          placeholder="https://gitea.example.com/user/repo.git"
          className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-2">Auth Type</label>
          <select
            value={formData.auth_type}
            onChange={(e) =>
              setFormData({ ...formData, auth_type: e.target.value as any })
            }
            className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="none">None</option>
            <option value="token">Token</option>
            <option value="ssh">SSH Key</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium mb-2">Default Branch</label>
          <input
            type="text"
            value={formData.default_branch}
            onChange={(e) => setFormData({ ...formData, default_branch: e.target.value })}
            className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
      </div>

      {formData.auth_type === 'token' && (
        <div>
          <label className="block text-sm font-medium mb-2">Access Token</label>
          <input
            type="password"
            value={formData.token || ''}
            onChange={(e) => setFormData({ ...formData, token: e.target.value })}
            placeholder="ghp_xxxxxxxxxxxx or gho_xxxxxxxxxxxx"
            className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <p className="text-xs text-gray-400 mt-1">
            For GitHub: Settings → Developer settings → Personal access tokens
          </p>
        </div>
      )}

      {formData.auth_type === 'ssh' && (
        <div>
          <label className="block text-sm font-medium mb-2">SSH Private Key</label>
          <textarea
            value={formData.ssh_key || ''}
            onChange={(e) => setFormData({ ...formData, ssh_key: e.target.value })}
            placeholder="-----BEGIN OPENSSH PRIVATE KEY-----&#10;...&#10;-----END OPENSSH PRIVATE KEY-----"
            rows={8}
            className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono text-sm"
          />
          <p className="text-xs text-gray-400 mt-1">
            Paste your private SSH key here. Make sure the public key is added to your Git provider.
          </p>
        </div>
      )}

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-2">Sync Mode</label>
          <select
            value={formData.sync_mode}
            onChange={(e) => setFormData({ ...formData, sync_mode: e.target.value })}
            className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="manual">Manual</option>
            <option value="interval">Automatic (Interval)</option>
          </select>
        </div>

        {formData.sync_mode === 'interval' && (
          <div>
            <label className="block text-sm font-medium mb-2">Interval (minutes)</label>
            <input
              type="number"
              value={formData.sync_interval_minutes}
              onChange={(e) =>
                setFormData({ ...formData, sync_interval_minutes: parseInt(e.target.value) })
              }
              min="1"
              className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        )}
      </div>

      <div className="flex items-center space-x-2">
        <input
          type="checkbox"
          id="lfs"
          checked={formData.lfs_enabled}
          onChange={(e) => setFormData({ ...formData, lfs_enabled: e.target.checked })}
          className="rounded"
        />
        <label htmlFor="lfs" className="text-sm">
          Git LFS enabled (recommended for large STL/Gcode files)
        </label>
      </div>

      <div className="flex items-center space-x-3 pt-4">
        <button
          type="submit"
          disabled={isSubmitting}
          className="px-6 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 rounded transition"
        >
          {isSubmitting ? 'Adding...' : 'Add Repository'}
        </button>

        <button
          type="button"
          onClick={onCancel}
          className="px-6 py-2 bg-gray-700 hover:bg-gray-600 rounded transition"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}
