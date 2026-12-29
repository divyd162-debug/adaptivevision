import { Route, Routes } from "react-router-dom";
import { AppShell } from "../components/AppShell";
import { CollectionPage } from "../pages/CollectionPage";
import { CollectionsPage } from "../pages/CollectionsPage";
import { ComparePage } from "../pages/ComparePage";
import { ExportPage } from "../pages/ExportPage";
import { HistoryPage } from "../pages/HistoryPage";
import { SearchPage } from "../pages/SearchPage";
import { UploadPage } from "../pages/UploadPage";

function ShellRoute({ children }: { children: React.ReactNode }) {
  return <AppShell>{children}</AppShell>;
}

export function App() {
  return (
    <Routes>
      <Route
        path="/"
        element={
          <ShellRoute>
            <CollectionsPage />
          </ShellRoute>
        }
      />
      <Route
        path="/collections/:collectionId"
        element={
          <ShellRoute>
            <CollectionPage />
          </ShellRoute>
        }
      />
      <Route
        path="/collections/:collectionId/upload"
        element={
          <ShellRoute>
            <UploadPage />
          </ShellRoute>
        }
      />
      <Route
        path="/collections/:collectionId/search"
        element={
          <ShellRoute>
            <SearchPage />
          </ShellRoute>
        }
      />
      <Route
        path="/collections/:collectionId/compare"
        element={
          <ShellRoute>
            <ComparePage />
          </ShellRoute>
        }
      />
      <Route
        path="/collections/:collectionId/history"
        element={
          <ShellRoute>
            <HistoryPage />
          </ShellRoute>
        }
      />
      <Route
        path="/collections/:collectionId/pairs/:pairKey"
        element={
          <ShellRoute>
            <HistoryPage />
          </ShellRoute>
        }
      />
      <Route
        path="/collections/:collectionId/export"
        element={
          <ShellRoute>
            <ExportPage />
          </ShellRoute>
        }
      />
      <Route
        path="*"
        element={
          <ShellRoute>
            <div className="empty-state">
              <h1>Page not found</h1>
              <p>Return to the collections workspace to continue.</p>
            </div>
          </ShellRoute>
        }
      />
    </Routes>
  );
}
