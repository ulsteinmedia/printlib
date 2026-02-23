import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Library, Settings, Printer, FileStack } from 'lucide-react';

// Pages
import LibraryPage from './pages/LibraryPage';
import ItemDetailPage from './pages/ItemDetailPage';
import ReposSettingsPage from './pages/ReposSettingsPage';
import PrintersSettingsPage from './pages/PrintersSettingsPage';
import JobsPage from './pages/JobsPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

// Detect Ingress path from current URL (same logic as api.ts)
const detectIngressPath = (): string => {
  const href = window.location.href;
  const pathname = window.location.pathname;

  console.log('[App] Detection debug:', {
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
      console.log('[App] Detected new Ingress format:', ingressPath);
      return ingressPath;
    }
  }

  // Check for old Ingress format: /api/hassio_ingress/[token]
  if (pathname.includes('/api/hassio_ingress/')) {
    const match = pathname.match(/^(\/api\/hassio_ingress\/[^/]+)/);
    if (match) {
      const ingressPath = match[1];
      console.log('[App] Detected old Ingress format:', ingressPath);
      return ingressPath;
    }
  }

  console.log('[App] No Ingress path detected, using direct routing');
  return '';
};

function App() {
  const basename = detectIngressPath();
  console.log('[App] Using basename for Router:', basename);

  return (
    <QueryClientProvider client={queryClient}>
      <Router basename={basename}>
        <div className="min-h-screen bg-gray-900 text-gray-100">
          {/* Navigation */}
          <nav className="bg-gray-800 border-b border-gray-700">
            <div className="container mx-auto px-4">
              <div className="flex items-center justify-between h-16">
                <div className="flex items-center space-x-8">
                  <Link to="/" className="flex items-center space-x-2 text-xl font-bold">
                    <Printer className="w-6 h-6" />
                    <span>PrintLib</span>
                  </Link>

                  <div className="flex space-x-4">
                    <Link
                      to="/"
                      className="flex items-center space-x-1 px-3 py-2 rounded-md hover:bg-gray-700 transition"
                    >
                      <Library className="w-4 h-4" />
                      <span>Library</span>
                    </Link>

                    <Link
                      to="/jobs"
                      className="flex items-center space-x-1 px-3 py-2 rounded-md hover:bg-gray-700 transition"
                    >
                      <FileStack className="w-4 h-4" />
                      <span>Jobs</span>
                    </Link>

                    <Link
                      to="/settings/repos"
                      className="flex items-center space-x-1 px-3 py-2 rounded-md hover:bg-gray-700 transition"
                    >
                      <Settings className="w-4 h-4" />
                      <span>Repos</span>
                    </Link>

                    <Link
                      to="/settings/printers"
                      className="flex items-center space-x-1 px-3 py-2 rounded-md hover:bg-gray-700 transition"
                    >
                      <Printer className="w-4 h-4" />
                      <span>Printers</span>
                    </Link>
                  </div>
                </div>
              </div>
            </div>
          </nav>

          {/* Main content */}
          <main className="container mx-auto px-4 py-8">
            <Routes>
              <Route path="/" element={<LibraryPage />} />
              <Route path="/item/:itemId" element={<ItemDetailPage />} />
              <Route path="/settings/repos" element={<ReposSettingsPage />} />
              <Route path="/settings/printers" element={<PrintersSettingsPage />} />
              <Route path="/jobs" element={<JobsPage />} />
            </Routes>
          </main>
        </div>
      </Router>
    </QueryClientProvider>
  );
}

export default App;
