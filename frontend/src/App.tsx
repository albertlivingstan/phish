import React, { useEffect, useState } from 'react';
import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import { api, getAuthToken, setAuthToken } from './api/client';
import { Layout } from './components/Layout';
import { SplashScreen } from './components/SplashScreen';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { ExplainabilityPage } from './pages/ExplainabilityPage';
import { HistoryPage } from './pages/HistoryPage';
import { OverviewPage } from './pages/OverviewPage';
import { ReportsPage } from './pages/ReportsPage';
import { ScannerPage } from './pages/ScannerPage';
import { ThreatIntelPage } from './pages/ThreatIntelPage';
import { UsersPage } from './pages/UsersPage';
import type { ScanResult, UserProfile } from './types';

const AnimatedRoutes: React.FC<{
  user: UserProfile | null;
  onAuthChange: (u: UserProfile | null) => void;
  latestScan: ScanResult | null;
  onScanComplete: (s: ScanResult) => void;
}> = ({ user, onAuthChange, latestScan, onScanComplete }) => {
  const location = useLocation();

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={location.pathname}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -6 }}
        transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
      >
        <Routes location={location}>
          <Route path="/" element={<OverviewPage />} />
          <Route
            path="/scanner"
            element={<ScannerPage onScanComplete={onScanComplete} latestScan={latestScan} />}
          />
          <Route path="/explainability" element={<ExplainabilityPage latestScan={latestScan} />} />
          <Route path="/threat-intel" element={<ThreatIntelPage />} />
          <Route path="/history" element={<HistoryPage onSelectScan={onScanComplete} />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/users" element={<UsersPage user={user} onAuthChange={onAuthChange} />} />
        </Routes>
      </motion.div>
    </AnimatePresence>
  );
};

export const App: React.FC = () => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [latestScan, setLatestScan] = useState<ScanResult | null>(null);
  const [showSplash, setShowSplash] = useState(true);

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
      {showSplash && <SplashScreen onComplete={() => setShowSplash(false)} />}
      <Layout user={user} onLogout={handleLogout}>
        <AnimatedRoutes
          user={user}
          onAuthChange={setUser}
          latestScan={latestScan}
          onScanComplete={setLatestScan}
        />
      </Layout>
    </BrowserRouter>
  );
};

export default App;
