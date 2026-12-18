import React, { useState } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { useAppStore } from "./stores/appStore";
import { StartupSequence } from "./components/StartupSequence";
import { MainLayout } from "./layouts/MainLayout";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { MachineExplorerPage } from "./pages/MachineExplorerPage";
import { MachineDetailPage } from "./pages/MachineDetailPage";
import { LiveSimulationPage } from "./pages/LiveSimulationPage";
import { DependencyMapPage } from "./pages/DependencyMapPage";
import { FailurePredictionPage } from "./pages/FailurePredictionPage";
import { AnomalyDetectionPage } from "./pages/AnomalyDetectionPage";
import { ExplainableAIPage } from "./pages/ExplainableAIPage";
import { WhatIfLabPage } from "./pages/WhatIfLabPage";
import { HistoricalReplayPage } from "./pages/HistoricalReplayPage";
import { MaintenancePlannerPage } from "./pages/MaintenancePlannerPage";
import { FinancialIntelligencePage } from "./pages/FinancialIntelligencePage";
import { WorkOrdersPage } from "./pages/WorkOrdersPage";
import { DataCenterPage } from "./pages/DataCenterPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { CopilotPage } from "./pages/CopilotPage";
import { ReportsPage } from "./pages/ReportsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { ModelPerformancePage } from "./pages/ModelPerformancePage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const token = useAppStore((s) => s.token);
  if (!token) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

export function App() {
  const [booted, setBooted] = useState(false);

  return (
    <BrowserRouter>
      {!booted && <StartupSequence onComplete={() => setBooted(true)} />}
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <MainLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<OverviewPage />} />
          <Route path="machines" element={<MachineExplorerPage />} />
          <Route path="machines/:machineCode" element={<MachineDetailPage />} />
          <Route path="live-simulation" element={<LiveSimulationPage />} />
          <Route path="dependencies" element={<DependencyMapPage />} />
          <Route path="predictions" element={<FailurePredictionPage />} />
          <Route path="anomalies" element={<AnomalyDetectionPage />} />
          <Route path="xai" element={<ExplainableAIPage />} />
          <Route path="what-if" element={<WhatIfLabPage />} />
          <Route path="replay" element={<HistoricalReplayPage />} />
          <Route path="maintenance" element={<MaintenancePlannerPage />} />
          <Route path="financial" element={<FinancialIntelligencePage />} />
          <Route path="work-orders" element={<WorkOrdersPage />} />
          <Route path="data-center" element={<DataCenterPage />} />
          <Route path="documents" element={<DocumentsPage />} />
          <Route path="copilot" element={<CopilotPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="model-performance" element={<ModelPerformancePage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
