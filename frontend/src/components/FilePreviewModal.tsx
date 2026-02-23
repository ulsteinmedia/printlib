import { useState } from 'react';
import { X, Download, Edit2, Check } from 'lucide-react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { downloadItemFile, updateItemFile } from '../lib/api';
import type { ItemFile } from '../types';

interface FilePreviewModalProps {
  itemId: string;
  file: ItemFile;
  onClose: () => void;
}

export default function FilePreviewModal({ itemId, file, onClose }: FilePreviewModalProps) {
  const queryClient = useQueryClient();
  const [isEditingNotes, setIsEditingNotes] = useState(false);
  const [notes, setNotes] = useState(file.notes || '');

  const updateNotesMutation = useMutation({
    mutationFn: (newNotes: string) => updateItemFile(itemId, file.id, { notes: newNotes }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['item', itemId] });
      setIsEditingNotes(false);
      alert('Notes updated successfully!');
    },
    onError: (error: Error) => {
      alert(`Failed to update notes: ${error.message}`);
    },
  });

  const handleSaveNotes = () => {
    updateNotesMutation.mutate(notes);
  };

  const renderPreview = () => {
    const fileUrl = downloadItemFile(itemId, file.id);

    switch (file.file_type) {
      case 'image':
        return (
          <img
            src={fileUrl}
            alt={file.display_name}
            className="max-w-full max-h-[70vh] object-contain rounded-lg"
          />
        );

      case 'document':
        // Handle PDFs and other documents
        if (file.file_path.toLowerCase().endsWith('.pdf')) {
          return (
            <iframe
              src={fileUrl}
              className="w-full h-[70vh] rounded-lg bg-white"
              title={file.display_name}
            />
          );
        } else if (file.file_path.toLowerCase().match(/\.(txt|md|log)$/)) {
          return (
            <div className="w-full h-[70vh] overflow-auto bg-gray-900 rounded-lg p-4">
              <iframe
                src={fileUrl}
                className="w-full h-full border-0"
                title={file.display_name}
              />
            </div>
          );
        }
        return (
          <div className="text-center py-12">
            <p className="text-gray-400 mb-4">No preview available for this document type</p>
            <a
              href={fileUrl}
              download
              className="inline-flex items-center space-x-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg transition"
            >
              <Download className="w-5 h-5" />
              <span>Download to view</span>
            </a>
          </div>
        );

      case 'stl':
        return (
          <div className="text-center py-12">
            <p className="text-gray-400 mb-4">STL preview not available in modal</p>
            <p className="text-sm text-gray-500 mb-4">Use the main STL viewer on the item page</p>
            <a
              href={fileUrl}
              download
              className="inline-flex items-center space-x-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg transition"
            >
              <Download className="w-5 h-5" />
              <span>Download STL</span>
            </a>
          </div>
        );

      case 'gcode':
        return (
          <div className="text-center py-12">
            <p className="text-gray-400 mb-4">G-code preview</p>
            <p className="text-sm text-gray-500 mb-4">Download to view full G-code</p>
            <a
              href={fileUrl}
              download
              className="inline-flex items-center space-x-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg transition"
            >
              <Download className="w-5 h-5" />
              <span>Download G-code</span>
            </a>
          </div>
        );

      default:
        return (
          <div className="text-center py-12">
            <p className="text-gray-400 mb-4">No preview available for this file type</p>
            <a
              href={fileUrl}
              download
              className="inline-flex items-center space-x-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg transition"
            >
              <Download className="w-5 h-5" />
              <span>Download to view</span>
            </a>
          </div>
        );
    }
  };

  return (
    <div
      className="fixed inset-0 bg-black/90 z-50 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="bg-gray-900 rounded-lg max-w-6xl w-full max-h-[90vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-700">
          <div className="flex-1">
            <h2 className="text-xl font-semibold">{file.display_name}</h2>
            <p className="text-sm text-gray-400">
              {file.file_type} • Uploaded: {new Date(file.uploaded_at).toLocaleDateString()}
            </p>
          </div>
          <div className="flex items-center space-x-2">
            <a
              href={downloadItemFile(itemId, file.id)}
              download
              className="p-2 bg-blue-600 hover:bg-blue-700 rounded-lg transition"
              onClick={(e) => e.stopPropagation()}
            >
              <Download className="w-5 h-5" />
            </a>
            <button
              onClick={onClose}
              className="p-2 hover:bg-gray-800 rounded-lg transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Preview */}
        <div className="flex-1 overflow-auto p-6 flex items-center justify-center">
          {renderPreview()}
        </div>

        {/* Notes Section */}
        <div className="border-t border-gray-700 p-4">
          <div className="flex items-center justify-between mb-2">
            <label className="text-sm font-medium text-gray-300">Notes</label>
            {!isEditingNotes ? (
              <button
                onClick={() => setIsEditingNotes(true)}
                className="p-1 hover:bg-gray-800 rounded transition"
              >
                <Edit2 className="w-4 h-4" />
              </button>
            ) : (
              <button
                onClick={handleSaveNotes}
                disabled={updateNotesMutation.isPending}
                className="flex items-center space-x-1 px-2 py-1 bg-green-600 hover:bg-green-700 disabled:opacity-50 rounded transition"
              >
                <Check className="w-4 h-4" />
                <span className="text-sm">Save</span>
              </button>
            )}
          </div>
          {isEditingNotes ? (
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Add notes about this file..."
              className="w-full px-3 py-2 bg-gray-800 rounded border border-gray-700 focus:border-blue-500 outline-none min-h-[80px]"
            />
          ) : (
            <p className="text-sm text-gray-400">
              {file.notes || 'No notes added yet. Click edit to add notes.'}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
