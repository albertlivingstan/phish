import React, { useEffect, useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { api, getAuthToken, setAuthToken } from './api/client';
import { Layout } from './components/Layout';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { ExplainabilityPage } from './pages/ExplainabilityPage';
import { HistoryPage } from './pages/HistoryPage';
import { OverviewPage } from './pages/OverviewPage';
import { ReportsPage } from './pages/ReportsPage';
import { ScannerPage } from './pages/ScannerPage';
import { ThreatIntelPage } from './pages/ThreatIntelPage';
import { UsersPage } from './pages/UsersPage';
import type { ScanResult, UserProfile } from './types';

export const App: React.FC = () => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [latestScan, setLatestScan] = useState<ScanResult | null>(null);

  useEffect(() => {
    if (getAuthToken()) {
      api
        .me()
        .then(setUser)
        .catch(() => setAuthToken(null));
    }
  }, []);

  const handleLogout = () => {
    setAuthToken(null);
    setUser(null);
  };

  return (
    <BrowserRouter>
      <Layout user={user} onLogout={handleLogout}>
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route
            path="/scanner"
            element={<ScannerPage onScanComplete={setLatestScan} latestScan={latestScan} />}
          />
          <Route path="/explainability" element={<ExplainabilityPage latestScan={latestScan} />} />
          <Route path="/threat-intel" element={<ThreatIntelPage />} />
          <Route path="/history" element={<HistoryPage onSelectScan={setLatestScan} />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/users" element={<UsersPage user={user} onAuthChange={setUser} />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
};

export default App;
