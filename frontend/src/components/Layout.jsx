import { Outlet, NavLink, useLocation } from 'react-router-dom';
import { classNames } from '../utils/helpers';
import { ChatWidget } from './ChatWidget';

const navItems = [
  { path: '/', label: 'Dashboard', icon: 'M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6' },
  { path: '/comparison', label: 'Compare countries', icon: 'M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z' },
  { path: '/insights', label: 'Insights', icon: 'M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.734-.988-2.386l-.548-.547z' },
  { path: '/drivers', label: 'Drivers & correlations', icon: 'M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z' },
  { path: '/upload', label: 'CSV analysis', icon: 'M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1M12 4v12m0-12l-4 4m4-4l4 4' },
];

export function Layout({ theme, onToggleTheme }) {
  const location = useLocation();

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900 transition-colors duration-300">
      <nav aria-label="Primary navigation" className="sticky top-0 z-40 border-b border-gray-200 bg-white backdrop-blur-xl">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex min-h-[72px] items-center justify-between gap-4 py-2">
            <NavLink to="/" className="flex min-w-0 items-center gap-3">
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-teal-700 to-cyan-600 text-white shadow-md shadow-teal-900/10">
                <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                </svg>
              </span>
              <span className="min-w-0">
                <span className="block truncate font-display text-sm font-bold tracking-tight text-gray-900 sm:text-base">
                  Sanivox
                </span>
                <span className="mt-0.5 block text-[10px] font-semibold uppercase tracking-[0.16em] text-gray-500">
                  AI-assisted decision support · Synthetic data
                </span>
              </span>
            </NavLink>

            <NavLinks className="hidden min-w-0 max-w-full flex-1 items-center justify-center gap-1 overflow-x-auto rounded-2xl bg-gray-100/80 p-1 xl:flex" />

            <div className="flex shrink-0 items-center gap-2">
              <span className="hidden items-center gap-2 rounded-full border border-gray-200 bg-gray-50 px-3 py-2 text-xs font-medium text-gray-600 2xl:inline-flex">
                <span className="h-2 w-2 rounded-full bg-emerald-500" />
                Synthetic dataset
              </span>
              <ThemeToggle theme={theme} onToggle={onToggleTheme} />
            </div>
          </div>

          <div className="border-t border-gray-100 py-2 xl:hidden">
            <NavLinks className="flex items-center gap-1 overflow-x-auto" />
          </div>
        </div>
      </nav>

      <main key={location.pathname} className="animate-fade-in mx-auto max-w-7xl px-4 py-8 sm:px-6 sm:py-10 lg:px-8">
        <Outlet />
      </main>

      <footer className="mt-auto border-t border-gray-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-5 sm:px-6 lg:flex-row lg:items-center lg:justify-between lg:px-8">
          <div className="max-w-2xl text-center lg:text-left">
            <p className="text-xs font-semibold text-gray-700">Sanivox · Health-system decision support</p>
            <p className="mt-1 text-xs text-gray-500">
              Synthetic data only · Illustrative outputs, not validated for real-world operational or clinical decisions.
            </p>
          </div>
          <nav aria-label="Footer navigation" className="flex flex-wrap justify-center gap-x-4 gap-y-2 text-xs lg:justify-end">
            {navItems.map(item => (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) => classNames(
                  'font-medium transition-colors',
                  isActive ? 'text-teal-800' : 'text-gray-500 hover:text-gray-900'
                )}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </footer>
      <ChatWidget />
    </div>
  );
}

function NavLinks({ className }) {
  return (
    <div className={className}>
      {navItems.map(item => (
        <NavLink
          key={item.path}
          to={item.path}
          className={({ isActive }) => classNames(
            'flex shrink-0 items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold transition-colors xl:gap-0 xl:px-2 xl:text-xs',
            isActive
              ? 'bg-white text-blue-700 shadow-sm ring-1 ring-inset ring-gray-200'
              : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
          )}
        >
          <svg className="h-4 w-4 xl:hidden" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d={item.icon} />
          </svg>
          {item.label}
        </NavLink>
      ))}
    </div>
  );
}

function ThemeToggle({ theme, onToggle }) {
  const isDark = theme === 'dark';

  return (
    <button
      type="button"
      onClick={onToggle}
      aria-label={`Switch to ${isDark ? 'light' : 'dark'} theme`}
      aria-pressed={isDark}
      title={`Switch to ${isDark ? 'light' : 'dark'} theme`}
      className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-gray-200 bg-white px-2.5 text-gray-700 shadow-sm transition-colors hover:bg-gray-50 sm:px-3"
    >
      {isDark ? (
        <svg className="h-4 w-4 text-amber-500" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="12" r="4" strokeWidth="1.8" />
          <path strokeLinecap="round" strokeWidth="1.8" d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" />
        </svg>
      ) : (
        <svg className="h-4 w-4 text-teal-700" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" d="M20.2 15.1A8.3 8.3 0 018.9 3.8 8.4 8.4 0 1020.2 15.1z" />
        </svg>
      )}
      <span className="hidden text-xs font-semibold sm:inline">{isDark ? 'Dark' : 'Light'}</span>
    </button>
  );
}
