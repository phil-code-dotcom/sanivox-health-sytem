import { useState } from 'react';
import { useDrivers, useCountries } from '../hooks/useApi';
import { CorrelationHeatmap, TimeSeriesChart } from '../components/Charts';
import { formatNumber, formatLargeNumber, formatCurrency, classNames } from '../utils/helpers';
import { METRIC_LABELS, METRIC_UNITS, HIGHER_IS_WORSE } from '../api/client';

export function Drivers() {
  const [selectedCountry, setSelectedCountry] = useState(null);
  const { data: driversData, loading: driversLoading, error: driversError } = useDrivers();
  const { data: countriesData, loading: countriesLoading } = useCountries({ sort_by: 'name', sort_order: 'asc' });

  if (driversLoading || countriesLoading) {
    return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-500 border-t-transparent" /></div>;
  }

  if (driversError) {
    return <div className="text-center py-12 text-red-600">Error loading drivers: {driversError}</div>;
  }

  const countries = countriesData?.countries || [];
  const pairs = driversData?.pairs || [];
  const driverCountries = driversData?.countries || [];

  const driverAboutText = "Correlation strength: Strong (|r|>=0.7), Moderate (|r|>=0.4), Weak (|r|>=0.2), Negligible (<0.2). Data is synthetic — correlations are illustrative only.";

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Drivers & Correlations</h1>
        <p className="text-gray-500 mt-1">Explore cross-country correlations among synthetic inputs and outcomes. Associations do not establish causes.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        <aside className="lg:col-span-1">
          <Card>
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Select Country for Detail</h3>
            <div className="space-y-1 max-h-96 overflow-y-auto">
              {countries.map(country => (
                <button
                  key={country.iso3}
                  onClick={() => setSelectedCountry(country.iso3)}
                  className={classNames(
                    'w-full text-left p-3 rounded-lg transition-all',
                    selectedCountry === country.iso3
                      ? 'bg-blue-50 text-blue-700 border-l-4 border-blue-500'
                      : 'text-gray-700 hover:bg-gray-50'
                  )}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-sm">{country.name}</span>
                    <span className="text-xs text-gray-400">{country.iso3}</span>
                  </div>
                </button>
              ))}
            </div>
          </Card>

          <Card className="mt-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">About Drivers</h3>
            <p className="text-sm text-gray-600">
              Driver analysis examines cross-country correlations between key health system inputs
              (spending, workforce) and outcomes (wait times, mortality, quality).
            </p>
            <p className="text-sm text-gray-500 mt-2">{driverAboutText}</p>
          </Card>
        </aside>

        <main className="lg:col-span-3 space-y-6">
          <Card>
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Correlation Matrix</h3>
            <CorrelationHeatmap pairs={pairs} height={500} />
          </Card>

          <Card>
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Significant Correlations</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider border-b border-gray-200">
                    <th className="pb-3 px-4">X Variable</th>
                    <th className="pb-3 px-4">Y Variable</th>
                    <th className="pb-3 px-4 text-center">r</th>
                    <th className="pb-3 px-4 text-center">n</th>
                    <th className="pb-3 px-4 text-center">Strength</th>
                    <th className="pb-3 px-4 text-center">Direction</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {pairs
                    .filter(p => Math.abs(p.r) >= 0.4)
                    .sort((a, b) => Math.abs(b.r) - Math.abs(a.r))
                    .map((pair, i) => (
                      <tr key={`${pair.x}-${pair.y}`} className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                        <td className="py-3 px-4 font-medium text-gray-900">{METRIC_LABELS[pair.x] || pair.x}</td>
                        <td className="py-3 px-4 text-gray-700">{METRIC_LABELS[pair.y] || pair.y}</td>
                        <td className="py-3 px-4 text-center font-mono text-lg">
                          {pair.r > 0 ? '+' : ''}{formatNumber(pair.r)}
                        </td>
                        <td className="py-3 px-4 text-center text-gray-600">{pair.n}</td>
                        <td className="py-3 px-4 text-center">
                          <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                            pair.strength === 'Strong' ? 'bg-red-100 text-red-800' :
                            pair.strength === 'Moderate' ? 'bg-amber-100 text-amber-800' :
                            pair.strength === 'Weak' ? 'bg-blue-100 text-blue-800' :
                            'bg-gray-100 text-gray-800'
                          }`}>
                            {pair.strength}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-center">
                          <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                            pair.direction === 'Positive' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                          }`}>
                            {pair.direction}
                          </span>
                        </td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </Card>

          {driversData?.caveat && (
            <Card className="bg-amber-50 border-amber-200">
              <h3 className="text-lg font-semibold text-amber-900 mb-2">Important Caveat</h3>
              <p className="text-sm text-amber-800">{driversData.caveat}</p>
            </Card>
          )}

          {selectedCountry && (
            <Card>
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-gray-900">Country Detail: {selectedCountry}</h3>
                <button onClick={() => setSelectedCountry(null)} className="text-blue-600 hover:text-blue-800 text-sm">Clear</button>
              </div>
              <CountryDriverDetail countryIso3={selectedCountry} driverCountries={driverCountries} />
            </Card>
          )}
        </main>
      </div>
    </div>
  );
}

function CountryDriverDetail({ countryIso3, driverCountries }) {
  const countryData = driverCountries.find(c => c.iso3 === countryIso3);
  if (!countryData) return <p className="text-gray-500">No driver data for this country</p>;

  const metrics = [
    { key: 'spend', label: 'Health Spend Per Capita', unit: 'USD', format: formatCurrency },
    { key: 'workforce_density', label: 'Workforce Density (Doctors+Nurses/1000)', unit: '', format: v => formatNumber(v, 2) },
    { key: 'vacancy', label: 'Vacancy Rate', unit: '%', format: formatNumber },
    { key: 'burnout', label: 'Burnout Index', unit: '', format: formatNumber },
    { key: 'elective_wait', label: 'Elective Wait', unit: 'weeks', format: formatNumber },
    { key: 'length_of_stay', label: 'Avg Length of Stay', unit: 'days', format: formatNumber },
    { key: 'readmission', label: 'Readmission 30-Day', unit: '%', format: formatNumber },
    { key: 'ed_4hr', label: 'ED 4-Hour Performance', unit: '%', format: formatNumber },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {metrics.map(m => (
        <div key={m.key} className="p-4 bg-gray-50 rounded-lg">
          <p className="text-xs text-gray-500 uppercase tracking-wide">{m.label}</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">{m.format(countryData[m.key])}<span className="text-gray-400 text-sm ml-1">{m.unit}</span></p>
        </div>
      ))}
    </div>
  );
}

function Card({ title, subtitle, children, className = '' }) {
  return (
    <div className={`bg-white rounded-xl border border-gray-200 shadow-sm p-6 ${className}`}>
      {(title || subtitle) && (
        <div className="mb-4">
          <h3 className="text-lg font-semibold text-gray-900">{title}</h3>
          {subtitle && <p className="text-sm text-gray-500 mt-1">{subtitle}</p>}
        </div>
      )}
      {children}
    </div>
  );
}