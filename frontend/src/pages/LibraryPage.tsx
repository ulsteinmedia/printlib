import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { Grid3x3, List, Search, Tag, Download, Printer, Plus } from 'lucide-react';
import { fetchItems, getDownloadURL } from '../lib/api';
import AddItemModal from '../components/AddItemModal';

type ViewMode = 'grid' | 'list';

export default function LibraryPage() {
  const [viewMode, setViewMode] = useState<ViewMode>('grid');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTag, setSelectedTag] = useState<string>('');
  const [page, setPage] = useState(1);
  const [showAddModal, setShowAddModal] = useState(false);

  const { data, isLoading, error } = useQuery({
    queryKey: ['items', searchQuery, selectedTag, page],
    queryFn: () => fetchItems({
      q: searchQuery || undefined,
      tag: selectedTag || undefined,
      page,
      page_size: 50,
    }),
  });

  // Get all unique tags
  const allTags = Array.from(
    new Set(data?.items.flatMap(item => item.tags) || [])
  ).sort();

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Library</h1>

        <div className="flex items-center space-x-2">
          {/* Add Item button */}
          <button
            onClick={() => setShowAddModal(true)}
            className="flex items-center space-x-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg transition"
          >
            <Plus className="w-5 h-5" />
            <span>Add Item</span>
          </button>

          {/* View mode toggle */}
          <div className="flex bg-gray-800 rounded-lg p-1">
            <button
              onClick={() => setViewMode('grid')}
              className={`p-2 rounded ${viewMode === 'grid' ? 'bg-gray-700' : 'hover:bg-gray-700'}`}
            >
              <Grid3x3 className="w-5 h-5" />
            </button>
            <button
              onClick={() => setViewMode('list')}
              className={`p-2 rounded ${viewMode === 'list' ? 'bg-gray-700' : 'hover:bg-gray-700'}`}
            >
              <List className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>

      {/* Search and filters */}
      <div className="flex flex-col md:flex-row gap-4">
        {/* Search */}
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
          <input
            type="text"
            placeholder="Search items..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-gray-800 border border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {/* Tag filter */}
        {allTags.length > 0 && (
          <div className="flex items-center space-x-2 overflow-x-auto">
            <Tag className="w-5 h-5 text-gray-400 flex-shrink-0" />
            <button
              onClick={() => setSelectedTag('')}
              className={`px-3 py-1 rounded-full text-sm whitespace-nowrap ${
                !selectedTag ? 'bg-blue-600' : 'bg-gray-800 hover:bg-gray-700'
              }`}
            >
              All
            </button>
            {allTags.map((tag) => (
              <button
                key={tag}
                onClick={() => setSelectedTag(tag)}
                className={`px-3 py-1 rounded-full text-sm whitespace-nowrap ${
                  selectedTag === tag ? 'bg-blue-600' : 'bg-gray-800 hover:bg-gray-700'
                }`}
              >
                {tag}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Content */}
      {isLoading && (
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
          <p className="mt-4 text-gray-400">Loading items...</p>
        </div>
      )}

      {error && (
        <div className="bg-red-900/20 border border-red-500 rounded-lg p-4 text-red-200">
          Failed to load items: {(error as Error).message}
        </div>
      )}

      {data && data.items.length === 0 && (
        <div className="text-center py-12">
          <Printer className="w-16 h-16 text-gray-600 mx-auto mb-4" />
          <h3 className="text-xl font-semibold mb-2">No items found</h3>
          <p className="text-gray-400">Try adjusting your search or filters</p>
        </div>
      )}

      {data && data.items.length > 0 && (
        <>
          {/* Grid view */}
          {viewMode === 'grid' && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
              {data.items.map((item) => (
                <Link
                  key={item.id}
                  to={`/item/${item.id}`}
                  className="bg-gray-800 rounded-lg overflow-hidden hover:ring-2 hover:ring-blue-500 transition group"
                >
                  {/* Thumbnail */}
                  <div className="aspect-square bg-gray-700 relative">
                    {item.thumb_path ? (
                      <img
                        src={getDownloadURL(item.id, 'thumb')}
                        alt={item.title}
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center">
                        <Printer className="w-16 h-16 text-gray-600" />
                      </div>
                    )}

                    {/* Repo badge */}
                    <div className="absolute top-2 right-2">
                      <span className="px-2 py-1 bg-gray-900/80 rounded text-xs">
                        {item.repo_name || `Repo ${item.repo_id}`}
                      </span>
                    </div>
                  </div>

                  {/* Info */}
                  <div className="p-4">
                    <h3 className="font-semibold mb-2 group-hover:text-blue-400 transition line-clamp-2">
                      {item.title}
                    </h3>

                    {item.tags && item.tags.length > 0 && (
                      <div className="flex flex-wrap gap-1 mb-2">
                        {item.tags.slice(0, 3).map((tag) => (
                          <span key={tag} className="px-2 py-0.5 bg-gray-700 rounded text-xs">
                            {tag}
                          </span>
                        ))}
                        {item.tags.length > 3 && (
                          <span className="px-2 py-0.5 bg-gray-700 rounded text-xs">
                            +{item.tags.length - 3}
                          </span>
                        )}
                      </div>
                    )}

                    {/* Quick actions */}
                    <div className="flex items-center space-x-2 mt-3">
                      <button
                        onClick={(e) => {
                          e.preventDefault();
                          window.open(getDownloadURL(item.id, 'stl'), '_blank');
                        }}
                        className="flex-1 flex items-center justify-center space-x-1 px-3 py-1.5 bg-gray-700 hover:bg-gray-600 rounded text-sm transition"
                      >
                        <Download className="w-4 h-4" />
                        <span>STL</span>
                      </button>

                      {item.gcode_path && (
                        <button
                          onClick={(e) => {
                            e.preventDefault();
                            window.open(getDownloadURL(item.id, 'gcode'), '_blank');
                          }}
                          className="flex-1 flex items-center justify-center space-x-1 px-3 py-1.5 bg-blue-600 hover:bg-blue-700 rounded text-sm transition"
                        >
                          <Printer className="w-4 h-4" />
                          <span>Print</span>
                        </button>
                      )}
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}

          {/* List view */}
          {viewMode === 'list' && (
            <div className="space-y-2">
              {data.items.map((item) => (
                <Link
                  key={item.id}
                  to={`/item/${item.id}`}
                  className="flex items-center space-x-4 bg-gray-800 rounded-lg p-4 hover:bg-gray-750 transition"
                >
                  {/* Thumbnail */}
                  <div className="w-20 h-20 bg-gray-700 rounded flex-shrink-0">
                    {item.thumb_path ? (
                      <img
                        src={getDownloadURL(item.id, 'thumb')}
                        alt={item.title}
                        className="w-full h-full object-cover rounded"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center">
                        <Printer className="w-8 h-8 text-gray-600" />
                      </div>
                    )}
                  </div>

                  {/* Info */}
                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold truncate">{item.title}</h3>
                    {item.description && (
                      <p className="text-sm text-gray-400 line-clamp-1">{item.description}</p>
                    )}
                    <div className="flex items-center space-x-2 mt-1">
                      <span className="text-xs text-gray-500">
                        {item.repo_name || `Repo ${item.repo_id}`}
                      </span>
                      {item.tags && item.tags.length > 0 && (
                        <>
                          <span className="text-gray-600">•</span>
                          <span className="text-xs text-gray-500">
                            {item.tags.slice(0, 3).join(', ')}
                          </span>
                        </>
                      )}
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex items-center space-x-2">
                    <button
                      onClick={(e) => {
                        e.preventDefault();
                        window.open(getDownloadURL(item.id, 'stl'), '_blank');
                      }}
                      className="p-2 bg-gray-700 hover:bg-gray-600 rounded transition"
                      title="Download STL"
                    >
                      <Download className="w-5 h-5" />
                    </button>

                    {item.gcode_path && (
                      <button
                        onClick={(e) => {
                          e.preventDefault();
                          window.open(getDownloadURL(item.id, 'gcode'), '_blank');
                        }}
                        className="p-2 bg-blue-600 hover:bg-blue-700 rounded transition"
                        title="Print"
                      >
                        <Printer className="w-5 h-5" />
                      </button>
                    )}
                  </div>
                </Link>
              ))}
            </div>
          )}

          {/* Pagination */}
          {data.total_pages > 1 && (
            <div className="flex items-center justify-center space-x-2 mt-8">
              <button
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
                className="px-4 py-2 bg-gray-800 rounded disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-700 transition"
              >
                Previous
              </button>

              <span className="px-4 py-2">
                Page {page} of {data.total_pages}
              </span>

              <button
                onClick={() => setPage(p => Math.min(data.total_pages, p + 1))}
                disabled={page === data.total_pages}
                className="px-4 py-2 bg-gray-800 rounded disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-700 transition"
              >
                Next
              </button>
            </div>
          )}
        </>
      )}

      {/* Add Item Modal */}
      {showAddModal && <AddItemModal onClose={() => setShowAddModal(false)} />}
    </div>
  );
}
