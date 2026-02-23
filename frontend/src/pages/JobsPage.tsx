import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Clock, CheckCircle, XCircle, Loader } from 'lucide-react';
import { fetchJobs } from '../lib/api';
import { formatDateTime } from '../lib/utils';
import type { Job } from '../types';

export default function JobsPage() {
  const [selectedJob, setSelectedJob] = useState<Job | null>(null);

  const { data: jobs, isLoading } = useQuery({
    queryKey: ['jobs'],
    queryFn: () => fetchJobs({ limit: 100 }),
    refetchInterval: 5000, // Refresh every 5 seconds
  });

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'queued':
        return <Clock className="w-5 h-5 text-gray-400" />;
      case 'running':
        return <Loader className="w-5 h-5 text-blue-400 animate-spin" />;
      case 'done':
        return <CheckCircle className="w-5 h-5 text-green-400" />;
      case 'error':
        return <XCircle className="w-5 h-5 text-red-400" />;
      default:
        return null;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'queued':
        return 'bg-gray-700 text-gray-300';
      case 'running':
        return 'bg-blue-900 text-blue-200';
      case 'done':
        return 'bg-green-900 text-green-200';
      case 'error':
        return 'bg-red-900 text-red-200';
      default:
        return 'bg-gray-700 text-gray-300';
    }
  };

  const getTypeLabel = (type: string) => {
    switch (type) {
      case 'repo_sync':
        return 'Repository Sync';
      case 'thumb_gen':
        return 'Thumbnail Generation';
      case 'print_octoprint':
        return 'OctoPrint';
      case 'bambu_connect':
        return 'Bambu Connect';
      default:
        return type;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold mb-2">Jobs</h1>
        <p className="text-gray-400">Monitor background tasks and sync operations</p>
      </div>

      {isLoading ? (
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Jobs list */}
          <div className="space-y-2">
            {jobs && jobs.length === 0 ? (
              <div className="text-center py-12 text-gray-400">
                <p>No jobs yet</p>
              </div>
            ) : (
              jobs?.map((job) => (
                <button
                  key={job.id}
                  onClick={() => setSelectedJob(job)}
                  className={`w-full text-left p-4 rounded-lg transition ${
                    selectedJob?.id === job.id
                      ? 'bg-gray-700 ring-2 ring-blue-500'
                      : 'bg-gray-800 hover:bg-gray-750'
                  }`}
                >
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex items-center space-x-3">
                      {getStatusIcon(job.status)}
                      <div>
                        <h3 className="font-semibold">{getTypeLabel(job.type)}</h3>
                        <p className="text-sm text-gray-400">#{job.id}</p>
                      </div>
                    </div>

                    <span className={`px-2 py-1 rounded text-xs ${getStatusColor(job.status)}`}>
                      {job.status}
                    </span>
                  </div>

                  <div className="text-xs text-gray-400 space-y-1">
                    <div>Created: {formatDateTime(job.created_at)}</div>
                    {job.started_at && <div>Started: {formatDateTime(job.started_at)}</div>}
                    {job.finished_at && <div>Finished: {formatDateTime(job.finished_at)}</div>}
                  </div>
                </button>
              ))
            )}
          </div>

          {/* Job details */}
          <div>
            {selectedJob ? (
              <div className="bg-gray-800 rounded-lg p-6 space-y-4 sticky top-4">
                <div>
                  <h2 className="text-xl font-semibold mb-2">{getTypeLabel(selectedJob.type)}</h2>
                  <div className="flex items-center space-x-2">
                    {getStatusIcon(selectedJob.status)}
                    <span className={`px-2 py-1 rounded text-xs ${getStatusColor(selectedJob.status)}`}>
                      {selectedJob.status}
                    </span>
                  </div>
                </div>

                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-400">Job ID:</span>
                    <span>#{selectedJob.id}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-400">Created:</span>
                    <span>{formatDateTime(selectedJob.created_at)}</span>
                  </div>
                  {selectedJob.started_at && (
                    <div className="flex justify-between">
                      <span className="text-gray-400">Started:</span>
                      <span>{formatDateTime(selectedJob.started_at)}</span>
                    </div>
                  )}
                  {selectedJob.finished_at && (
                    <div className="flex justify-between">
                      <span className="text-gray-400">Finished:</span>
                      <span>{formatDateTime(selectedJob.finished_at)}</span>
                    </div>
                  )}
                  {selectedJob.started_at && selectedJob.finished_at && (
                    <div className="flex justify-between">
                      <span className="text-gray-400">Duration:</span>
                      <span>
                        {Math.round(
                          (new Date(selectedJob.finished_at).getTime() -
                            new Date(selectedJob.started_at).getTime()) /
                            1000
                        )}
                        s
                      </span>
                    </div>
                  )}
                </div>

                {selectedJob.log_text && (
                  <div>
                    <h3 className="font-semibold mb-2">Log</h3>
                    <div className="bg-gray-900 rounded p-3 text-xs font-mono overflow-auto max-h-96">
                      <pre className="whitespace-pre-wrap">{selectedJob.log_text}</pre>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="bg-gray-800 rounded-lg p-12 text-center text-gray-400">
                <p>Select a job to view details</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
