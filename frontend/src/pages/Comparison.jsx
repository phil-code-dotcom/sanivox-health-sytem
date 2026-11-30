import { useState, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useComparison, useCountries } from '../hooks/useApi';
import { ScoreCard } from '../components/ScoreCard';
import { TimeSeriesChart, CorrelationHeatmap } from '../components/Charts';
import { formatNumber, formatLargeNumber, formatCurrency, classNames } from '../utils/helpers';
import { METRIC_LABELS, METRIC_UNITS, HIGHER_IS_WORSE, getQuadrantColor, getQuadrantDotColor } from '../api/client';

const ALL_METRICS = [
  'strain_score', 'recovery_score', 'efficiency_score',
  'icu_occupancy_pct', 'ed_4hr_pct', 'elective_wait_weeks',
  'excess_mortality_per_100k', 'readmission_30d_pct', 'avg_length_of_stay_days',
  'health_spend_per_capita_usd', 'vacancy_rate_pct', 'burnout_index',
];

export function Comparison() {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedCountries = useMemo(() => {
    const raw = searchParams.get('countries') || '';
    return [...new Set(raw.split(',').map(iso3 => iso3.trim().toUpperCase()).filter(Boolean))];
  }, [searchParams]);
  const [activeTab, setActiveTab] = useState('overview');
  const [tsMetric, setTsMetric] = useState('icu_occupancy_pct');
  const [tsFreq, setTsFreq] = useState('quarter');

  const { data: allCountries, loading: countriesLoading } = useCountries({ sort_by: 'name', sort_order: 'asc' });
  const { data: comparison, loading: compLoading, error: compError } = useComparison(selectedCountries);

  const countryOptions = useMemo(() => {
    if (!allCountries?.countries) return [];
    return allCountries.countries.map(c => ({ value: c.iso3, label: `${c.name} (${c.iso3})` }));
  }, [allCountries]);

  const handleToggleCountry = (iso3) => {
    const nextCountries = selectedCountries.includes(iso3)
      ? selectedCountries.filter(country => country !== iso3)
      : [...selectedCountries.slice(-4), iso3];
    const nextParams = new URLSearchParams(searchParams);
    if (nextCountries.length) {
      nextParams.set('countries', nextCountries.join(','));
    } else {
      nextParams.delete('countries');
    }
    setSearchParams(nextParams);
  };

  if (countriesLoading) {
    return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-500 border-t-transparent" /></div>;
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Country Comparison</h1>
          <p className="text-gray-500 mt-1">Compare available scores, indicators, and trends across up to 5 countries.</p>
        </div>
        <div className="flex items-center gap-4 text-sm text-gray-500">
          <span>{selectedCountries.length}/5 countries selected</span>
        </div>
      </div>

      <Card>
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">Select Countries to Compare</label>
          <div className="flex flex-wrap gap-2">
            {countryOptions.map(opt => (
              <button
                key={opt.value}
                onClick={() => handleToggleCountry(opt.value)}
                className={classNames(
                  'px-3 py-1.5 rounded-lg text-sm font-medium transition-all',
                  selectedCountries.includes(opt.value)
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                )}
              >
                {opt.label}
              </button>
            ))}
          </div>
          {selectedCountries.length > 0 && (
            <div className="mt-3 flex flex-wrap items-center gap-2 text-sm text-gray-500">
              <span>Selected:</span>
              {selectedCountries.map(iso => {
                const c = allCountries?.countries?.find(x => x.iso3 === iso);
                const label = c ? `${c.name} (${iso})` : iso;
                return (
                  <button
                    key={iso}
                    type="button"
                    onClick={() => handleToggleCountry(iso)}
                    aria-label={`Remove ${label} from comparison`}
                    className="rounded-full border border-gray-200 bg-gray-50 px-3 py-1 text-xs font-medium text-gray-700 hover:bg-gray-100"
                  >
                    {label} <span aria-hidden="true">×</span>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {selectedCountries.length >= 2 && !compLoading && comparison && (
          <div className="flex gap-2 border-b border-gray-200 mb-6">
            {['overview', 'timeseries', 'workforce', 'phase', 'efficiency', 'drivers'].map(tab => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={classNames(
                  'px-4 py-2 text-sm font-medium border-b-2 rounded-t-lg transition-colors',
                  activeTab === tab
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                )}
              >
                {tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </div>
        )}
      </Card>

      {compError && (
        <div className="flex flex-col gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 sm:flex-row sm:items-center sm:justify-between" role="alert">
          <span>Error loading comparison: {compError}</span>
          <button
            type="button"
            onClick={() => {
              const nextParams = new URLSearchParams(searchParams);
              nextParams.delete('countries');
              setSearchParams(nextParams);
            }}
            className="shrink-0 font-semibold underline underline-offset-2"
          >
            Clear selected countries
          </button>
        </div>
      )}

      {selectedCountries.length < 2 ? (
        <Card>
          <div className="text-center py-12">
            <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
            </svg>
            <h3 className="mt-4 text-lg font-medium text-gray-900">Select at least 2 countries</h3>
            <p className="mt-2 text-gray-500">Choose countries from the selector above to compare their health system performance.</p>
          </div>
        </Card>
      ) : compLoading ? (
        <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-500 border-t-transparent" /></div>
      ) : comparison ? (
        renderTabContent(activeTab, comparison, selectedCountries, tsMetric, setTsMetric, tsFreq, setTsFreq)
      ) : null}
    </div>
  );
}

function renderTabContent(tab, comparison, selectedCountries, tsMetric, setTsMetric, tsFreq, setTsFreq) {
  const { countries, metric_summary } = comparison;

  switch (tab) {
    case 'overview':
      return (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {['strain_score', 'recovery_score', 'efficiency_score'].map(metric => (
              <ComparisonMetricCard
                key={metric}
                metric={metric}
                countries={countries}
                summary={metric_summary[metric]}
              />
            ))}
          </div>

          <Card title="Key Metrics Summary" subtitle="Post-Pandemic values">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider border-b border-gray-200">
                    <th className="pb-3 px-4">Country</th>
                    {Object.keys(metric_summary).filter(k => !['strain_score', 'recovery_score', 'efficiency_score'].includes(k)).map(key => (
                      <th key={key} className="pb-3 px-4 text-right">{METRIC_LABELS[key] || key}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {countries.map((country, i) => (
                    <tr key={country.iso3} className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                      <td className="py-3 px-4 font-medium text-gray-900">{country.name} ({country.iso3})</td>
                      {Object.entries(metric_summary).filter(([k]) => !['strain_score', 'recovery_score', 'efficiency_score'].includes(k)).map(([key, values]) => (
                        <td key={key} className="py-3 px-4 text-right font-mono">
                          {values[country.iso3] !== undefined ? formatNumber(values[country.iso3]) : '—'}
                          {METRIC_UNITS[key] && <span className="text-gray-400 ml-1">{METRIC_UNITS[key]}</span>}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      );

    case 'timeseries':
      return (
        <Card title="Time Series Comparison" subtitle="Quarterly or yearly trends">
          <div className="mb-4 flex flex-wrap gap-4">
            <label className="flex items-center gap-2">
              <select value={tsMetric} onChange={e => setTsMetric(e.target.value)} className="px-2 py-1 border border-gray-300 rounded text-sm bg-white">
                {['icu_occupancy_pct', 'ed_4hr_pct', 'elective_wait_weeks', 'excess_mortality_per_100k', 'readmission_30d_pct', 'avg_length_of_stay_days', 'health_spend_per_capita_usd'].map(m => (
                  <option key={m} value={m}>{METRIC_LABELS[m] || m}</option>
                ))}
              </select>
            </label>
            <label className="flex items-center gap-2">
              <select value={tsFreq} onChange={e => setTsFreq(e.target.value)} className="px-2 py-1 border border-gray-300 rounded text-sm bg-white">
                <option value="quarter">Quarterly</option>
                <option value="year">Yearly</option>
              </select>
            </label>
          </div>
          <TimeSeriesChart
            data={comparison.timeseries_data || { x: [], series: [] }}
            metrics={[tsMetric]}
            height={400}
            showPeer={false}
          />
        </Card>
      );

    case 'workforce':
      return (
        <Card title="Workforce Comparison" subtitle="Annual workforce indicators">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {['burnout_index', 'vacancy_rate_pct', 'doctors_per_1000', 'nurses_per_1000'].map(metric => (
              <WorkforceComparisonChart key={metric} countries={countries} metric={metric} />
            ))}
          </div>
        </Card>
      );

    case 'phase':
      return (
        <Card title="Phase Comparison" subtitle="Performance across pandemic phases">
          <div className="space-y-6">
            {countries[0]?.phase_table?.map((row, i) => (
              <PhaseComparisonChart key={row.metric} countries={countries} metric={row.metric} label={row.label} unit={row.unit} />
            ))}
          </div>
        </Card>
      );

    case 'efficiency':
      return (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card title="Efficiency Scores" subtitle="Regression residuals vs spend & workforce">
            <div className="space-y-4">
              {countries.map((country, i) => (
                <div key={country.iso3} className="p-4 bg-gray-50 rounded-lg">
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-gray-900">{country.name} ({country.iso3})</span>
                    <span className="text-2xl font-bold text-blue-600">{formatNumber(country.efficiency?.score)}</span>
                  </div>
                  <div className="mt-2 text-sm text-gray-600">
                    R²: {formatNumber(country.efficiency?.model_r2 * 100)}% • n={country.efficiency?.n}
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card title="Waste Proxies Comparison">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider border-b border-gray-200">
                    <th className="pb-3 px-4">Country</th>
                    <th className="pb-3 px-4 text-right">Readmit Bed Days/100 (Pre→Post)</th>
                    <th className="pb-3 px-4 text-right">LOS Change (days)</th>
                    <th className="pb-3 px-4 text-right">ICU High Pressure %</th>
                    <th className="pb-3 px-4 text-right">Spend/Capita (Post)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {countries.map((country, i) => (
                    <tr key={country.iso3} className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                      <td className="py-3 px-4 font-medium text-gray-900">{country.name}</td>
                      <td className="py-3 px-4 text-right font-mono">
                        {formatNumber(country.waste_proxies?.readmission_bed_days_per_100?.pre)} → {formatNumber(country.waste_proxies?.readmission_bed_days_per_100?.post)}
                      </td>
                      <td className="py-3 px-4 text-right font-mono">{formatNumber(country.waste_proxies?.los_change_days)}</td>
                      <td className="py-3 px-4 text-right font-mono">{formatNumber(country.waste_proxies?.icu_high_pressure_share * 100)}%</td>
                      <td className="py-3 px-4 text-right">{formatCurrency(country.waste_proxies?.spend_per_capita_usd)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      );

    case 'drivers':
      return (
        <Card title="Driver Correlations" subtitle="Cross-country correlations between key drivers and outcomes">
          <CorrelationHeatmap pairs={comparison.drivers?.pairs || []} height={500} />
        </Card>
      );

    default:
      return null;
  }
}

function ComparisonMetricCard({ metric, countries, summary }) {
  const label = METRIC_LABELS[metric] || metric;
  const unit = METRIC_UNITS[metric] || '';
  const higherIsWorse = HIGHER_IS_WORSE[metric] !== false;
  const color = metric === 'strain_score' ? 'red' : metric === 'recovery_score' ? 'green' : 'blue';

  return (
    <Card>
      <h4 className="text-sm text-gray-500 mb-2">{label}</h4>
      <div className="space-y-3">
        {countries.map((country, i) => {
          const value = summary?.[country.iso3];
          const isBest = value !== undefined && countries.every(c => {
            const v = summary?.[c.iso3];
            return v === undefined || (higherIsWorse ? value <= v : value >= v);
          });
          return (
            <div key={country.iso3} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <span className="font-medium text-gray-900">{country.name}</span>
              <span className={`font-mono text-xl ${isBest ? (color === 'red' ? 'text-red-600' : color === 'green' ? 'text-green-600' : 'text-blue-600') : 'text-gray-900'}`}>
                {value !== undefined ? formatNumber(value) : '—'}<span className="text-gray-400 text-sm ml-1">{unit}</span>
              </span>
            </div>
          );
        })}
      </div>
    </Card>
  );
}

function WorkforceComparisonChart({ countries, metric }) {
  const label = METRIC_LABELS[metric] || metric;
  const unit = METRIC_UNITS[metric] || '';
  const years = countries[0]?.workforce?.years || [];

  return (
    <div className="h-64">
      <h4 className="text-sm font-medium text-gray-700 mb-3 text-center">{label}</h4>
      <div className="h-[300px]">
        {/* Simple bar comparison for latest year */}
        <div className="flex items-end justify-center h-full gap-4 px-4">
          {countries.map((country, i) => {
            const values = country.workforce?.[metric] || [];
            const latest = values[values.length - 1];
            const maxVal = Math.max(...countries.flatMap(c => c.workforce?.[metric] || [0]).filter(v => v !== null));
            const height = maxVal > 0 ? (latest / maxVal) * 200 : 0;
            return (
              <div key={country.iso3} className="flex flex-col items-center gap-2">
                <div
                  className="w-16 rounded-t transition-all"
                  style={{
                    height: `${height}px`,
                    backgroundColor: `hsl(${i * 60}, 70%, 50%)`,
                  }}
                />
                <span className="text-xs font-medium text-gray-700">{country.iso3}</span>
                <span className="text-xs text-gray-500">{latest !== undefined ? formatNumber(latest) + ' ' + unit : '—'}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function PhaseComparisonChart({ countries, metric, label, unit }) {
  const phases = ['Pre-Pandemic', 'Acute Pandemic', 'Recovery', 'Post-Pandemic'];

  return (
    <div>
      <h4 className="text-sm font-medium text-gray-700 mb-3">{label} ({unit})</h4>
      <div className="grid grid-cols-4 gap-4">
        {phases.map(phase => {
          const phaseKey = phase.toLowerCase().replace(' ', '_').replace('-', '_');
          return (
            <div key={phase} className="p-4 bg-gray-50 rounded-lg text-center">
              <div className="w-3 h-3 rounded-full mx-auto mb-2" style={{ backgroundColor: `hsl(${phases.indexOf(phase) * 60}, 70%, 50%)` }} />
              <p className="text-xs text-gray-500">{phase}</p>
              <div className="flex justify-center gap-2">
                {countries.map((country, i) => {
                  const row = country.phase_table?.find(r => r.metric === metric);
                  const value = row?.[phaseKey];
                  return (
                    <span key={country.iso3} className="text-xs font-mono text-gray-900" title={country.name}>
                      {value !== undefined ? formatNumber(value) : '—'}
                    </span>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function Card({ title, subtitle, children }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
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