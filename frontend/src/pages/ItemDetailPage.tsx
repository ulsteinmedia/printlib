import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Download, Printer, Tag, Calendar, Pencil, X, Check, Upload, Clock, TrendingUp, Trash2, Link as LinkIcon, FileText, Image, File, Eye } from 'lucide-react';
import { Suspense, useState, useRef } from 'react';
import STLViewer from '../components/STLViewer';
import ImageGallery from '../components/ImageGallery';
import MergeItemsModal from '../components/MergeItemsModal';
import FilePreviewModal from '../components/FilePreviewModal';
import {
  fetchItem,
  printOctoprint,
  printBambuConnect,
  fetchPrinterSettings,
  getDownloadURL,
  updateItem,
  uploadItemFile,
  deleteItemFile,
  downloadItemFile
} from '../lib/api';
import { formatDate } from '../lib/utils';
import type { ItemFile } from '../types';

export default function ItemDetailPage() {
  const { itemId } = useParams<{ itemId: string }>();
  const queryClient = useQueryClient();

  const [isEditMode, setIsEditMode] = useState(false);
  const [editTitle, setEditTitle] = useState('');
  const [editDescription, setEditDescription] = useState('');
  const [editTags, setEditTags] = useState('');
  const [editNotes, setEditNotes] = useState('');
  const [showFileUpload, setShowFileUpload] = useState(false);
  const [showMergeModal, setShowMergeModal] = useState(false);
  const [previewFile, setPreviewFile] = useState<ItemFile | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const { data: item, isLoading, error } = useQuery({
    queryKey: ['item', itemId],
    queryFn: () => fetchItem(itemId!),
    enabled: !!itemId,
  });

  const { data: printerSettings } = useQuery({
    queryKey: ['printer-settings'],
    queryFn: fetchPrinterSettings,
  });

  const updateMutation = useMutation({
    mutationFn: (updates: { title?: string; description?: string; tags?: string[]; notes?: string }) =>
      updateItem(itemId!, updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['item', itemId] });
      setIsEditMode(false);
      alert('Item updated successfully!');
    },
    onError: (error: Error) => {
      alert(`Failed to update item: ${error.message}`);
    },
  });

  const fileUploadMutation = useMutation({
    mutationFn: ({ file, fileType, displayName }: { file: File; fileType: string; displayName?: string }) =>
      uploadItemFile(itemId!, file, fileType, displayName),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['item', itemId] });
      setShowFileUpload(false);
      alert('File uploaded successfully!');
    },
    onError: (error: Error) => {
      alert(`Failed to upload file: ${error.message}`);
    },
  });

  const fileDeleteMutation = useMutation({
    mutationFn: (fileId: number) => deleteItemFile(itemId!, fileId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['item', itemId] });
      alert('File deleted successfully!');
    },
    onError: (error: Error) => {
      alert(`Failed to delete file: ${error.message}`);
    },
  });

  const octoprintMutation = useMutation({
    mutationFn: ({ itemId, start }: { itemId: string; start: boolean }) =>
      printOctoprint(itemId, start),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['item', itemId] });
      alert('Print job sent to OctoPrint!');
    },
    onError: (error: Error) => {
      alert(`Failed to send to OctoPrint: ${error.message}`);
    },
  });

  const bambuMutation = useMutation({
    mutationFn: ({ itemId, fileType }: { itemId: string; fileType: 'stl' | 'gcode' }) =>
      printBambuConnect(itemId, fileType),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['item', itemId] });
      window.location.href = data.launch_url;
    },
    onError: (error: Error) => {
      alert(`Failed to launch Bambu Connect: ${error.message}`);
    },
  });

  const handleEditClick = () => {
    if (item) {
      setEditTitle(item.title);
      setEditDescription(item.description || '');
      setEditTags(item.tags.join(', '));
      setEditNotes(item.notes || '');
      setIsEditMode(true);
    }
  };

  const handleSaveEdit = () => {
    const tags = editTags.split(',').map(t => t.trim()).filter(Boolean);
    updateMutation.mutate({
      title: editTitle,
      description: editDescription,
      tags,
      notes: editNotes,
    });
  };

  const handleFileUpload = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    const file = formData.get('file') as File;
    const fileType = formData.get('fileType') as string;
    const displayName = formData.get('displayName') as string;

    if (file) {
      fileUploadMutation.mutate({ file, fileType, displayName });
    }
  };

  if (isLoading) {
    return (
      <div className="text-center py-12">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
        <p className="mt-4 text-gray-400">Loading item...</p>
      </div>
    );
  }

  if (error || !item) {
    return (
      <div className="bg-red-900/20 border border-red-500 rounded-lg p-4 text-red-200">
        Failed to load item: {(error as Error)?.message || 'Item not found'}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <Link
          to="/"
          className="flex items-center space-x-2 text-gray-400 hover:text-gray-200 transition"
        >
          <ArrowLeft className="w-5 h-5" />
          <span>Back to Library</span>
        </Link>

        {/* Action buttons */}
        {!isEditMode && (
          <div className="flex items-center space-x-2">
            <button
              onClick={() => setShowMergeModal(true)}
              className="flex items-center space-x-2 px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg transition"
            >
              <LinkIcon className="w-4 h-4" />
              <span>Merge</span>
            </button>
            <button
              onClick={handleEditClick}
              className="flex items-center space-x-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg transition"
            >
              <Pencil className="w-4 h-4" />
              <span>Edit</span>
            </button>
          </div>
        )}
      </div>

      {/* Merge Modal */}
      {showMergeModal && item && (
        <MergeItemsModal
          currentItemId={item.id}
          currentItemTitle={item.title}
          mergedWithItemId={item.merged_with_item_id}
          onClose={() => setShowMergeModal(false)}
        />
      )}

      {/* File Preview Modal */}
      {previewFile && item && (
        <FilePreviewModal
          itemId={item.id}
          file={previewFile}
          onClose={() => setPreviewFile(null)}
        />
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Left: 3D Viewer */}
        <div className="space-y-4">
          <div className="aspect-square w-full">
            <Suspense
              fallback={
                <div className="w-full h-full bg-gray-800 rounded-lg flex items-center justify-center">
                  <div className="text-center">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
                    <p className="text-gray-400">Loading 3D model...</p>
                  </div>
                </div>
              }
            >
              <STLViewer itemId={item.id} />
            </Suspense>
          </div>

          {/* Download buttons */}
          <div className="grid grid-cols-2 gap-4">
            <a
              href={getDownloadURL(item.id, 'stl')}
              download
              className="flex items-center justify-center space-x-2 px-4 py-3 bg-gray-800 hover:bg-gray-700 rounded-lg transition"
            >
              <Download className="w-5 h-5" />
              <span>Download STL</span>
            </a>

            {item.gcode_path && (
              <a
                href={getDownloadURL(item.id, 'gcode')}
                download
                className="flex items-center justify-center space-x-2 px-4 py-3 bg-gray-800 hover:bg-gray-700 rounded-lg transition"
              >
                <Download className="w-5 h-5" />
                <span>Download Gcode</span>
              </a>
            )}
          </div>
        </div>

        {/* Right: Properties */}
        <div className="space-y-6">
          {/* Edit Mode */}
          {isEditMode ? (
            <div className="space-y-4 bg-gray-800 p-6 rounded-lg">
              <h2 className="text-xl font-semibold mb-4">Edit Item</h2>

              <div>
                <label className="block text-sm font-medium mb-2">Title</label>
                <input
                  type="text"
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 outline-none"
                />
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">Description</label>
                <textarea
                  value={editDescription}
                  onChange={(e) => setEditDescription(e.target.value)}
                  rows={4}
                  className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 outline-none"
                />
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">Tags (comma separated)</label>
                <input
                  type="text"
                  value={editTags}
                  onChange={(e) => setEditTags(e.target.value)}
                  placeholder="functional, utility, etc."
                  className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 outline-none"
                />
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">Internal Notes</label>
                <textarea
                  value={editNotes}
                  onChange={(e) => setEditNotes(e.target.value)}
                  rows={3}
                  placeholder="Internal notes (not synced to repo)"
                  className="w-full px-4 py-2 bg-gray-700 rounded border border-gray-600 focus:border-blue-500 outline-none"
                />
              </div>

              <div className="flex space-x-2">
                <button
                  onClick={handleSaveEdit}
                  disabled={updateMutation.isPending}
                  className="flex items-center space-x-2 px-4 py-2 bg-green-600 hover:bg-green-700 disabled:opacity-50 rounded-lg transition"
                >
                  <Check className="w-4 h-4" />
                  <span>Save</span>
                </button>
                <button
                  onClick={() => setIsEditMode(false)}
                  className="flex items-center space-x-2 px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg transition"
                >
                  <X className="w-4 h-4" />
                  <span>Cancel</span>
                </button>
              </div>
            </div>
          ) : (
            <>
              {/* Title and description */}
              <div>
                <div className="flex items-center space-x-2 text-sm text-gray-400 mb-2">
                  <span>{item.repo_name || `Repo ${item.repo_id}`}</span>
                </div>

                <h1 className="text-3xl font-bold mb-4">{item.title}</h1>

                {item.description && (
                  <p className="text-gray-300 leading-relaxed">{item.description}</p>
                )}
              </div>

              {/* Statistics */}
              {(item.download_count || item.print_count) && (
                <div className="flex space-x-4 text-sm">
                  {item.download_count > 0 && (
                    <div className="flex items-center space-x-2 text-gray-400">
                      <Download className="w-4 h-4" />
                      <span>{item.download_count} downloads</span>
                    </div>
                  )}
                  {item.print_count > 0 && (
                    <div className="flex items-center space-x-2 text-gray-400">
                      <Printer className="w-4 h-4" />
                      <span>{item.print_count} prints</span>
                    </div>
                  )}
                </div>
              )}

              {/* Tags */}
              {item.tags && item.tags.length > 0 && (
                <div>
                  <div className="flex items-center space-x-2 mb-3">
                    <Tag className="w-5 h-5 text-gray-400" />
                    <h3 className="font-semibold">Tags</h3>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {item.tags.map((tag) => (
                      <span key={tag} className="px-3 py-1 bg-gray-800 rounded-full text-sm">
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Notes */}
              {item.notes && (
                <div className="bg-yellow-900/20 border border-yellow-700 rounded-lg p-4">
                  <h3 className="font-semibold mb-2 text-yellow-400">Internal Notes</h3>
                  <p className="text-gray-300 whitespace-pre-wrap">{item.notes}</p>
                </div>
              )}

              {/* Metadata */}
              <div className="space-y-2 text-sm">
                {item.created_at && (
                  <div className="flex items-center space-x-2 text-gray-400">
                    <Calendar className="w-4 h-4" />
                    <span>Created: {formatDate(item.created_at)}</span>
                  </div>
                )}
                {item.updated_at && (
                  <div className="flex items-center space-x-2 text-gray-400">
                    <Calendar className="w-4 h-4" />
                    <span>Updated: {formatDate(item.updated_at)}</span>
                  </div>
                )}
                {item.download_count !== undefined && item.download_count > 0 && (
                  <div className="flex items-center space-x-2 text-gray-400">
                    <Download className="w-4 h-4" />
                    <span>Downloaded: {item.download_count} {item.download_count === 1 ? 'time' : 'times'}</span>
                  </div>
                )}
                {item.print_count !== undefined && item.print_count > 0 && (
                  <div className="flex items-center space-x-2 text-gray-400">
                    <Printer className="w-4 h-4" />
                    <span>Printed: {item.print_count} {item.print_count === 1 ? 'time' : 'times'}</span>
                  </div>
                )}
              </div>
            </>
          )}

          {/* Additional Files */}
          {!isEditMode && (
            <div>
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-semibold">Files</h3>
                <button
                  onClick={() => setShowFileUpload(!showFileUpload)}
                  className="flex items-center space-x-1 text-sm px-3 py-1 bg-blue-600 hover:bg-blue-700 rounded transition"
                >
                  <Upload className="w-4 h-4" />
                  <span>Add File</span>
                </button>
              </div>

              {/* File upload form */}
              {showFileUpload && (
                <form onSubmit={handleFileUpload} className="mb-4 p-4 bg-gray-800 rounded-lg space-y-3">
                  <div>
                    <label className="block text-sm font-medium mb-2">File</label>
                    <input
                      type="file"
                      name="file"
                      required
                      className="w-full text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">File Type</label>
                    <select
                      name="fileType"
                      className="w-full px-3 py-2 bg-gray-700 rounded border border-gray-600"
                    >
                      <option value="image">Image</option>
                      <option value="gcode">Gcode</option>
                      <option value="stl">STL</option>
                      <option value="document">Document</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Display Name (optional)</label>
                    <input
                      type="text"
                      name="displayName"
                      placeholder="Leave blank to use filename"
                      className="w-full px-3 py-2 bg-gray-700 rounded border border-gray-600"
                    />
                  </div>
                  <div className="flex space-x-2">
                    <button
                      type="submit"
                      disabled={fileUploadMutation.isPending}
                      className="px-4 py-2 bg-green-600 hover:bg-green-700 disabled:opacity-50 rounded transition"
                    >
                      Upload
                    </button>
                    <button
                      type="button"
                      onClick={() => setShowFileUpload(false)}
                      className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded transition"
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              )}

              <div className="space-y-2">
                {/* Primary files */}
                <div className="flex items-center justify-between px-4 py-2 bg-gray-800 rounded">
                  <span>model.stl</span>
                  <span className="text-sm text-gray-400">STL Model (Primary)</span>
                </div>
                {item.gcode_path && (
                  <div className="flex items-center justify-between px-4 py-2 bg-gray-800 rounded">
                    <span>print.gcode</span>
                    <span className="text-sm text-gray-400">Gcode (Primary)</span>
                  </div>
                )}

                {/* Additional files */}
                {item.files && item.files.map((file: ItemFile) => {
                  // Get appropriate icon for file type
                  const getFileIcon = () => {
                    switch (file.file_type) {
                      case 'image': return <Image className="w-5 h-5 text-blue-400" />;
                      case 'document': return <FileText className="w-5 h-5 text-green-400" />;
                      case 'stl': return <File className="w-5 h-5 text-purple-400" />;
                      case 'gcode': return <File className="w-5 h-5 text-orange-400" />;
                      default: return <File className="w-5 h-5 text-gray-400" />;
                    }
                  };

                  return (
                    <div key={file.id} className="flex items-center justify-between px-4 py-3 bg-gray-800 rounded hover:bg-gray-750 transition">
                      <div className="flex items-center space-x-3 flex-1">
                        {getFileIcon()}
                        <div className="flex-1">
                          <div className="font-medium">{file.display_name}</div>
                          <div className="flex items-center space-x-2 text-xs text-gray-400">
                            <span className="capitalize">{file.file_type}</span>
                            <span>•</span>
                            <span>Uploaded: {new Date(file.uploaded_at).toLocaleDateString()}</span>
                          </div>
                          {file.notes && (
                            <div className="text-xs text-gray-300 mt-1 italic">{file.notes}</div>
                          )}
                        </div>
                      </div>
                      <div className="flex space-x-2">
                        <button
                          onClick={() => setPreviewFile(file)}
                          className="p-2 hover:bg-gray-700 rounded transition"
                          title="Preview / Edit notes"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                        <a
                          href={downloadItemFile(item.id, file.id)}
                          download
                          className="p-2 hover:bg-gray-700 rounded transition"
                          title="Download"
                        >
                          <Download className="w-4 h-4" />
                        </a>
                        <button
                          onClick={() => {
                            if (confirm('Delete this file?')) {
                              fileDeleteMutation.mutate(file.id);
                            }
                          }}
                          className="p-2 hover:bg-red-700 rounded transition"
                          title="Delete"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Image Gallery */}
          {!isEditMode && item.files && (
            <ImageGallery itemId={item.id} files={item.files} />
          )}

          {/* Activity Log */}
          {!isEditMode && item.activity_log && item.activity_log.length > 0 && (
            <div>
              <div className="flex items-center space-x-2 mb-3">
                <Clock className="w-5 h-5 text-gray-400" />
                <h3 className="font-semibold">Recent Activity</h3>
              </div>
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {item.activity_log.map((activity) => {
                  const getActivityIcon = () => {
                    switch (activity.activity_type) {
                      case 'download': return <Download className="w-4 h-4 text-blue-400" />;
                      case 'print_octoprint':
                      case 'print_bambu': return <Printer className="w-4 h-4 text-green-400" />;
                      case 'view': return <Clock className="w-4 h-4 text-gray-400" />;
                      case 'edit': return <Pencil className="w-4 h-4 text-yellow-400" />;
                      default: return <Clock className="w-4 h-4 text-gray-400" />;
                    }
                  };

                  const getActivityLabel = () => {
                    switch (activity.activity_type) {
                      case 'download': return 'Downloaded';
                      case 'print_octoprint': return 'Sent to OctoPrint';
                      case 'print_bambu': return 'Sent to Bambu Lab';
                      case 'view': return 'Viewed';
                      case 'edit': return 'Edited';
                      default: return activity.activity_type.replace('_', ' ');
                    }
                  };

                  return (
                    <div key={activity.id} className="px-4 py-2 bg-gray-800 rounded text-sm hover:bg-gray-750 transition">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          {getActivityIcon()}
                          <span className="font-medium">{getActivityLabel()}</span>
                          {activity.file_type && (
                            <span className="text-xs text-gray-500">({activity.file_type})</span>
                          )}
                        </div>
                        <span className="text-xs text-gray-400">{formatDate(activity.created_at)}</span>
                      </div>
                      {activity.destination && (
                        <div className="text-xs text-gray-400 ml-6">→ {activity.destination}</div>
                      )}
                      {activity.notes && (
                        <div className="text-xs text-gray-300 ml-6 italic">{activity.notes}</div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Print actions */}
          {!isEditMode && (printerSettings?.octoprint.configured || printerSettings?.bambu_connect.configured) && (
            <div>
              <h3 className="font-semibold mb-3">Print Actions</h3>

              <div className="space-y-2">
                {/* OctoPrint - requires gcode */}
                {printerSettings?.octoprint.configured && item.gcode_path && (
                  <div className="space-y-2">
                    <button
                      onClick={() =>
                        octoprintMutation.mutate({ itemId: item.id, start: false })
                      }
                      disabled={octoprintMutation.isPending}
                      className="w-full flex items-center justify-center space-x-2 px-4 py-3 bg-orange-600 hover:bg-orange-700 disabled:opacity-50 rounded-lg transition"
                    >
                      <Printer className="w-5 h-5" />
                      <span>Send to OctoPrint</span>
                    </button>

                    <button
                      onClick={() =>
                        octoprintMutation.mutate({ itemId: item.id, start: true })
                      }
                      disabled={octoprintMutation.isPending}
                      className="w-full flex items-center justify-center space-x-2 px-4 py-3 bg-orange-700 hover:bg-orange-800 disabled:opacity-50 rounded-lg transition"
                    >
                      <Printer className="w-5 h-5" />
                      <span>Send to OctoPrint & Start</span>
                    </button>
                  </div>
                )}

                {/* Bambu Connect - works with both STL and gcode */}
                {printerSettings?.bambu_connect.configured && (
                  <div className="space-y-2">
                    {item.gcode_path && (
                      <button
                        onClick={() =>
                          bambuMutation.mutate({ itemId: item.id, fileType: 'gcode' })
                        }
                        disabled={bambuMutation.isPending}
                        className="w-full flex items-center justify-center space-x-2 px-4 py-3 bg-green-600 hover:bg-green-700 disabled:opacity-50 rounded-lg transition"
                      >
                        <Printer className="w-5 h-5" />
                        <span>Open Gcode in Bambu Connect</span>
                      </button>
                    )}

                    <button
                      onClick={() =>
                        bambuMutation.mutate({ itemId: item.id, fileType: 'stl' })
                      }
                      disabled={bambuMutation.isPending}
                      className="w-full flex items-center justify-center space-x-2 px-4 py-3 bg-green-600 hover:bg-green-700 disabled:opacity-50 rounded-lg transition"
                    >
                      <Printer className="w-5 h-5" />
                      <span>Open STL in Bambu Studio</span>
                    </button>
                  </div>
                )}

                {/* Show message if OctoPrint is configured but no gcode */}
                {printerSettings?.octoprint.configured && !item.gcode_path && !printerSettings?.bambu_connect.configured && (
                  <div className="text-center py-4 text-gray-400">
                    <p>OctoPrint requires a gcode file</p>
                    <p className="text-sm mt-1">This item only has an STL file</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Show configure message if no printers configured */}
          {!isEditMode && !printerSettings?.octoprint.configured && !printerSettings?.bambu_connect.configured && (
            <div className="text-center py-4 text-gray-400 bg-gray-800 rounded-lg">
              <p className="mb-2">No printers configured</p>
              <Link
                to="/settings/printers"
                className="text-blue-400 hover:text-blue-300 underline"
              >
                Configure printers
              </Link>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
