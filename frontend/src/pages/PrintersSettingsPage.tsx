import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Printer, Check } from 'lucide-react';
import { fetchPrinterSettings, configurePrinter } from '../lib/api';

export default function PrintersSettingsPage() {
  const queryClient = useQueryClient();

  const { data: settings, isLoading } = useQuery({
    queryKey: ['printer-settings'],
    queryFn: fetchPrinterSettings,
  });

  const [octoprintConfig, setOctoprintConfig] = useState({
    base_url: '',
    api_key: '',
    default_destination: 'local',
  });

  const [bambuConfig, setBambuConfig] = useState({
    url_template: 'bambuconnect://import?file={file_url}',
  });

  const octoprintMutation = useMutation({
    mutationFn: () => configurePrinter('octoprint', octoprintConfig),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['printer-settings'] });
      alert('OctoPrint configured successfully!');
    },
    onError: (error: Error) => {
      alert(`Failed to configure OctoPrint: ${error.message}`);
    },
  });

  const bambuMutation = useMutation({
    mutationFn: () => configurePrinter('bambu-connect', bambuConfig),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['printer-settings'] });
      alert('Bambu Connect configured successfully!');
    },
    onError: (error: Error) => {
      alert(`Failed to configure Bambu Connect: ${error.message}`);
    },
  });

  if (isLoading) {
    return (
      <div className="text-center py-12">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold mb-2">Printer Settings</h1>
        <p className="text-gray-400">Configure connections to your 3D printers</p>
      </div>

      {/* OctoPrint */}
      <div className="bg-gray-800 rounded-lg p-6">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center space-x-3">
            <Printer className="w-6 h-6" />
            <div>
              <h2 className="text-xl font-semibold">OctoPrint</h2>
              <p className="text-sm text-gray-400">Upload and print via OctoPrint API</p>
            </div>
          </div>

          {settings?.octoprint.configured && (
            <span className="flex items-center space-x-1 px-3 py-1 bg-green-900 text-green-200 rounded">
              <Check className="w-4 h-4" />
              <span>Configured</span>
            </span>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            octoprintMutation.mutate();
          }}
          className="space-y-4"
        >
          <div>
            <label className="block text-sm font-medium mb-2">Base URL</label>
            <input
              type="url"
              value={octoprintConfig.base_url}
              onChange={(e) =>
                setOctoprintConfig({ ...octoprintConfig, base_url: e.target.value })
              }
              placeholder="http://octopi.local"
              required
              className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">API Key</label>
            <input
              type="password"
              value={octoprintConfig.api_key}
              onChange={(e) =>
                setOctoprintConfig({ ...octoprintConfig, api_key: e.target.value })
              }
              placeholder="Your OctoPrint API key"
              required
              className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <p className="mt-1 text-xs text-gray-400">
              Find this in OctoPrint Settings → API → Application Keys
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Default Destination</label>
            <select
              value={octoprintConfig.default_destination}
              onChange={(e) =>
                setOctoprintConfig({ ...octoprintConfig, default_destination: e.target.value })
              }
              className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="local">Local Storage</option>
              <option value="sdcard">SD Card</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={octoprintMutation.isPending}
            className="px-6 py-2 bg-orange-600 hover:bg-orange-700 disabled:opacity-50 rounded transition"
          >
            {octoprintMutation.isPending ? 'Testing & Saving...' : 'Save & Test Connection'}
          </button>
        </form>
      </div>

      {/* Bambu Connect */}
      <div className="bg-gray-800 rounded-lg p-6">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center space-x-3">
            <Printer className="w-6 h-6" />
            <div>
              <h2 className="text-xl font-semibold">Bambu Connect</h2>
              <p className="text-sm text-gray-400">Launch Bambu Connect via URL scheme</p>
            </div>
          </div>

          {settings?.bambu_connect.configured && (
            <span className="flex items-center space-x-1 px-3 py-1 bg-green-900 text-green-200 rounded">
              <Check className="w-4 h-4" />
              <span>Configured</span>
            </span>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            bambuMutation.mutate();
          }}
          className="space-y-4"
        >
          <div>
            <label className="block text-sm font-medium mb-2">URL Scheme Template</label>
            <input
              type="text"
              value={bambuConfig.url_template}
              onChange={(e) =>
                setBambuConfig({ ...bambuConfig, url_template: e.target.value })
              }
              placeholder="bambuconnect://import?file={file_url}"
              required
              className="w-full px-3 py-2 bg-gray-900 border border-gray-700 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <p className="mt-1 text-xs text-gray-400">
              Use {'{file_url}'} as placeholder for the file URL. The default should work for most cases.
            </p>
          </div>

          <div className="p-4 bg-yellow-900/20 border border-yellow-500 rounded text-sm text-yellow-200">
            <p className="font-semibold mb-2">Note:</p>
            <p>
              Bambu Connect must be installed on the same machine as your browser. The URL scheme
              will attempt to launch the app. If it doesn't work, you can download the file and
              manually import it into Bambu Connect.
            </p>
          </div>

          <button
            type="submit"
            disabled={bambuMutation.isPending}
            className="px-6 py-2 bg-green-600 hover:bg-green-700 disabled:opacity-50 rounded transition"
          >
            {bambuMutation.isPending ? 'Saving...' : 'Save Configuration'}
          </button>
        </form>
      </div>
    </div>
  );
}
