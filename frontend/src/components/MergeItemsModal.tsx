import { useState } from 'react';
import { X, Link as LinkIcon } from 'lucide-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { fetchItems, mergeItems, unmergeItem } from '../lib/api';

interface MergeItemsModalProps {
  currentItemId: string;
  currentItemTitle: string;
  mergedWithItemId?: string;
  onClose: () => void;
}

export default function MergeItemsModal({
  currentItemId,
  currentItemTitle,
  mergedWithItemId,
  onClose,
}: MergeItemsModalProps) {
  const queryClient = useQueryClient();
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedItemId, setSelectedItemId] = useState<string>('');

  const { data: itemsResponse, isLoading } = useQuery({
    queryKey: ['items', searchQuery],
    queryFn: () => fetchItems({ q: searchQuery, page_size: 20 }),
  });

  const mergeMutation = useMutation({
    mutationFn: () => mergeItems(currentItemId, selectedItemId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['item', currentItemId] });
      alert('Items merged successfully!');
      onClose();
    },
    onError: (error: Error) => {
      alert(`Failed to merge items: ${error.message}`);
    },
  });

  const unmergeMutation = useMutation({
    mutationFn: () => unmergeItem(currentItemId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['item', currentItemId] });
      alert('Item unmerged successfully!');
      onClose();
    },
    onError: (error: Error) => {
      alert(`Failed to unmerge item: ${error.message}`);
    },
  });

  const handleMerge = () => {
    if (!selectedItemId) {
      alert('Please select an item to merge with');
      return;
    }
    if (selectedItemId === currentItemId) {
      alert('Cannot merge an item with itself');
      return;
    }
    mergeMutation.mutate();
  };

  return (
    <div
      className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="bg-gray-900 rounded-lg max-w-2xl w-full max-h-[80vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-gray-700">
          <div className="flex items-center space-x-2">
            <LinkIcon className="w-5 h-5" />
            <h2 className="text-xl font-semibold">Merge Items</h2>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-800 rounded transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          <div>
            <p className="text-gray-300 mb-2">
              Merge <strong>{currentItemTitle}</strong> with another item to combine their files, statistics, and activity logs.
            </p>
            <p className="text-sm text-gray-400">
              This is useful when the same item exists in multiple repos with different names.
            </p>
          </div>

          {/* Current merge status */}
          {mergedWithItemId && (
            <div className="bg-yellow-900/20 border border-yellow-700 rounded-lg p-4">
              <p className="text-yellow-400 font-medium mb-2">
                Currently merged with: {mergedWithItemId}
              </p>
              <button
                onClick={() => unmergeMutation.mutate()}
                disabled={unmergeMutation.isPending}
                className="px-4 py-2 bg-red-600 hover:bg-red-700 disabled:opacity-50 rounded transition text-sm"
              >
                Unmerge
              </button>
            </div>
          )}

          {!mergedWithItemId && (
            <>
              {/* Search */}
              <div>
                <label className="block text-sm font-medium mb-2">
                  Search for item to merge with
                </label>
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search by title..."
                  className="w-full px-4 py-2 bg-gray-800 rounded border border-gray-700 focus:border-blue-500 outline-none"
                />
              </div>

              {/* Results */}
              <div className="space-y-2">
                {isLoading && (
                  <div className="text-center py-4 text-gray-400">Loading...</div>
                )}

                {itemsResponse?.items
                  .filter(item => item.id !== currentItemId)
                  .map((item) => (
                    <label
                      key={item.id}
                      className={`block p-4 rounded-lg border cursor-pointer transition ${
                        selectedItemId === item.id
                          ? 'border-blue-500 bg-blue-900/20'
                          : 'border-gray-700 bg-gray-800 hover:bg-gray-750'
                      }`}
                    >
                      <div className="flex items-center space-x-3">
                        <input
                          type="radio"
                          name="mergeTarget"
                          value={item.id}
                          checked={selectedItemId === item.id}
                          onChange={(e) => setSelectedItemId(e.target.value)}
                          className="w-4 h-4"
                        />
                        <div className="flex-1">
                          <div className="font-medium">{item.title}</div>
                          <div className="text-sm text-gray-400">
                            {item.repo_name} • {item.id}
                          </div>
                        </div>
                      </div>
                    </label>
                  ))}

                {itemsResponse && itemsResponse.items.length === 0 && (
                  <div className="text-center py-4 text-gray-400">
                    No items found
                  </div>
                )}
              </div>
            </>
          )}
        </div>

        {/* Footer */}
        {!mergedWithItemId && (
          <div className="flex items-center justify-end space-x-2 p-6 border-t border-gray-700">
            <button
              onClick={onClose}
              className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded transition"
            >
              Cancel
            </button>
            <button
              onClick={handleMerge}
              disabled={!selectedItemId || mergeMutation.isPending}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 rounded transition"
            >
              {mergeMutation.isPending ? 'Merging...' : 'Merge Items'}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
