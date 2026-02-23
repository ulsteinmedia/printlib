import { useState } from 'react';
import { X, Download } from 'lucide-react';
import { downloadItemFile } from '../lib/api';
import type { ItemFile } from '../types';

interface ImageGalleryProps {
  itemId: string;
  files: ItemFile[];
}

export default function ImageGallery({ itemId, files }: ImageGalleryProps) {
  const [selectedImage, setSelectedImage] = useState<ItemFile | null>(null);

  // Filter only image files and sort by date (newest first)
  const imageFiles = files
    .filter(f => f.file_type === 'image')
    .sort((a, b) => new Date(b.uploaded_at).getTime() - new Date(a.uploaded_at).getTime());

  if (imageFiles.length === 0) {
    return null;
  }

  return (
    <div>
      <h3 className="font-semibold mb-3">Image Gallery ({imageFiles.length})</h3>

      {/* Grid of thumbnails */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
        {imageFiles.map((file) => (
          <div
            key={file.id}
            className="aspect-square bg-gray-800 rounded-lg overflow-hidden cursor-pointer hover:ring-2 hover:ring-blue-500 transition"
            onClick={() => setSelectedImage(file)}
          >
            <img
              src={downloadItemFile(itemId, file.id)}
              alt={file.display_name}
              className="w-full h-full object-cover"
              loading="lazy"
            />
          </div>
        ))}
      </div>

      {/* Lightbox modal */}
      {selectedImage && (
        <div
          className="fixed inset-0 bg-black/90 z-50 flex items-center justify-center p-4"
          onClick={() => setSelectedImage(null)}
        >
          <button
            onClick={() => setSelectedImage(null)}
            className="absolute top-4 right-4 p-2 bg-gray-800 hover:bg-gray-700 rounded-full transition"
          >
            <X className="w-6 h-6" />
          </button>

          <div className="max-w-6xl max-h-full flex flex-col" onClick={(e) => e.stopPropagation()}>
            <img
              src={downloadItemFile(itemId, selectedImage.id)}
              alt={selectedImage.display_name}
              className="max-w-full max-h-[80vh] object-contain rounded-lg"
            />

            <div className="mt-4 bg-gray-800 rounded-lg p-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-semibold text-lg">{selectedImage.display_name}</h3>
                  <p className="text-sm text-gray-400">
                    Uploaded: {new Date(selectedImage.uploaded_at).toLocaleDateString()}
                  </p>
                  {selectedImage.notes && (
                    <p className="text-sm text-gray-300 mt-2">{selectedImage.notes}</p>
                  )}
                </div>
                <a
                  href={downloadItemFile(itemId, selectedImage.id)}
                  download
                  className="p-3 bg-blue-600 hover:bg-blue-700 rounded-lg transition"
                  onClick={(e) => e.stopPropagation()}
                >
                  <Download className="w-5 h-5" />
                </a>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
