import { Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "@/components/Layout";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import Landing from "@/pages/Landing";
import Login from "@/pages/Login";
import Register from "@/pages/Register";
import Dashboard from "@/pages/Dashboard";
import Datasets from "@/pages/Datasets";
import DatasetWorkspace from "@/pages/DatasetWorkspace";
import Copilot from "@/pages/Copilot";
import Reports from "@/pages/Reports";
import History from "@/pages/History";
import NotFound from "@/pages/NotFound";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      <Route
        path="/app"
        element={
          <ProtectedRoute>
            <AppLayout>
              <Dashboard />
            </AppLayout>
          </ProtectedRoute>
        }
      />
      <Route
        path="/app/datasets"
        element={
          <ProtectedRoute>
            <AppLayout>
              <Datasets />
            </AppLayout>
          </ProtectedRoute>
        }
      />
      <Route
        path="/app/datasets/:datasetId"
        element={
          <ProtectedRoute>
            <AppLayout>
              <DatasetWorkspace />
            </AppLayout>
          </ProtectedRoute>
        }
      />
      <Route
        path="/app/copilot"
        element={
          <ProtectedRoute>
            <AppLayout>
              <Copilot />
            </AppLayout>
          </ProtectedRoute>
        }
      />
      <Route
        path="/app/reports"
        element={
          <ProtectedRoute>
            <AppLayout>
              <Reports />
            </AppLayout>
          </ProtectedRoute>
        }
      />
      <Route
        path="/app/history"
        element={
          <ProtectedRoute>
            <AppLayout>
              <History />
            </AppLayout>
          </ProtectedRoute>
        }
      />

      <Route path="/app/*" element={<Navigate to="/app" replace />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
