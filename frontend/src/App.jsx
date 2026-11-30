import { useLayoutEffect, useState } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Layout } from './components/Layout';
import { Dashboard } from './pages/Dashboard';
import { CountryDetail } from './pages/CountryDetail';
import { Comparison } from './pages/Comparison';
import { Insights } from './pages/Insights';
import { Drivers } from './pages/Drivers';
import { UploadAnalysis } from './pages/UploadAnalysis';

const THEME_STORAGE_KEY = 'health-resilience-theme';

function getInitialTheme() {
  const savedTheme = window.localStorage.getItem(THEME_STORAGE_KEY);
  if (savedTheme === 'light' || savedTheme === 'dark') return savedTheme;
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function App() {
  const [theme, setTheme] = useState(getInitialTheme);

  useLayoutEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(currentTheme => currentTheme === 'dark' ? 'light' : 'dark');
  };

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout theme={theme} onToggleTheme={toggleTheme} />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/country/:iso3" element={<CountryDetail />} />
          <Route path="/comparison" element={<Comparison />} />
          <Route path="/insights" element={<Insights />} />
          <Route path="/drivers" element={<Drivers />} />
          <Route path="/upload" element={<UploadAnalysis />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;