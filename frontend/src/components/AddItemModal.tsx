import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { X, Upload } from 'lucide-react';
import { createItem, fetchRepos } from '../lib/api';
import type { ItemCreate } from '../types';

interface AddItemModalProps {
  onClose: () => void;
}

export default function AddItemModal({ onClose }: AddItemModalProps) {
  const queryClient = useQueryClient();
  const [formData, setFormData] = useState({
    repo_id: 0,
    title: '',
    description: '',
    tags: [] as string[],
    stl_file: null as File | null,
    gcode_file: null as File | null,
  });
  const [tagInput, setTagInput] = useState('');

  const { data: repos } = useQuery({
    queryKey: ['repos'],
    queryFn: fetchRepos,
  });

  const createMutation = useMutation({
    mutationFn: createItem,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['items'] });
      onClose();
    },
    onError: (error: any) => {
      console.error('Failed to create item:', error);
      const errorMsg = error.response?.data?.detail || error.message || 'Unknown error';
      alert(`Failed to create item: ${errorMsg}`);
    },
  });

  // Filter only WRITE repos
  const writeRepos = repos?.filter(r => r.repo_type === 'write') || [];

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    if (!formData.stl_file) {
      alert('Please select an STL file');
      return;
    }

    if (formData.repo_id === 0) {
      alert('Please select a repository');
      return;
    }

    const itemData: ItemCreate = {
      repo_id: formData.repo_id,
      title: formData.title,
      description: formData.description || undefined,
      tags: formData.tags,
      stl_file: formData.stl_file,
      gcode_file: formData.gcode_file || undefined,
    };

    createMutation.mutate(itemData);
  };

  const addTag = () => {
    if (tagInput.trim() && !formData.tags.includes(tagInput.trim())) {
      setFormData({ ...formData, tags: [...formData.tags, tagInput.trim()] });
      setTagInput('');
    }
  };

  const removeTag = (tag: string) => {
    setFormData({ ...formData, tags: formData.tags.filter(t => t !== tag) });
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-gray-800 rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="sticky top-0 bg-gray-800 border-b border-gray-700 px-6 py-4 flex items-center justify-between">
          <h2 className="text-2xl font-bold">Add New Item</h2>
          <button onClick={onClose} className="p-2 hover:bg-gray-700 rounded">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {writeRepos.length === 0 && (
            <div className="bg-yellow-900/20 border border-yellow-500 rounded-lg p-4 text-yellow-200">
              No WRITE repositories found. Please add a "My Repo" (WRITE) repository first.
            </div>
          )}

          <div>
            <label className="block text-sm font-medium mb-2">Repository</label>
            <select
              value={formData.repo_id}
              onChange={(e) => setFormData({ ...formData, repo_id: parseInt(e.target.value) })}
              required
              disabled={writeRepos.length === 0}
              className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value={0}>Select a repository...</option>
              {writeRepos.map((repo) => (
                <option key={repo.id} value={repo.id}>
                  {repo.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Title</label>
            <input
              type="text"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              required
              placeholder="My awesome print"
              className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Description</label>
            <textarea
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              rows={3}
              placeholder="Optional description..."
              className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Tags</label>
            <div className="flex gap-2 mb-2">
              <input
                type="text"
                value={tagInput}
                onChange={(e) => setTagInput(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && (e.preventDefault(), addTag())}
                placeholder="Add a tag..."
                className="flex-1 px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <button
                type="button"
                onClick={addTag}
                className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded"
              >
                Add
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {formData.tags.map((tag) => (
                <span
                  key={tag}
                  className="px-3 py-1 bg-blue-900 rounded-full text-sm flex items-center gap-2"
                >
                  {tag}
                  <button
                    type="button"
                    onClick={() => removeTag(tag)}
                    className="hover:text-red-400"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">STL File *</label>
            <div className="relative">
              <input
                type="file"
                accept=".stl"
                onChange={(e) => setFormData({ ...formData, stl_file: e.target.files?.[0] || null })}
                required
                className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              {formData.stl_file && (
                <p className="text-sm text-gray-400 mt-1">
                  Selected: {formData.stl_file.name} ({(formData.stl_file.size / 1024 / 1024).toFixed(2)} MB)
                </p>
              )}
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Gcode File (Optional)</label>
            <input
              type="file"
              accept=".gcode,.gco,.g"
              onChange={(e) => setFormData({ ...formData, gcode_file: e.target.files?.[0] || null })}
              className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            {formData.gcode_file && (
              <p className="text-sm text-gray-400 mt-1">
                Selected: {formData.gcode_file.name} ({(formData.gcode_file.size / 1024 / 1024).toFixed(2)} MB)
              </p>
            )}
          </div>

          <div className="flex items-center gap-3 pt-4">
            <button
              type="submit"
              disabled={createMutation.isPending || writeRepos.length === 0}
              className="flex items-center gap-2 px-6 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed rounded"
            >
              <Upload className="w-5 h-5" />
              {createMutation.isPending ? 'Uploading...' : 'Upload Item'}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="px-6 py-2 bg-gray-700 hover:bg-gray-600 rounded"
            >
              Cancel
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
