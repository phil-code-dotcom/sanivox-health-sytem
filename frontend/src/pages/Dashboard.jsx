// console.log('[Dashboard module] Loaded');

import { useState, useMemo, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useCountries, useMeta } from '../hooks/useApi';
import { ScoreCard, CountryListItem } from '../components/ScoreCard';
import { QuadrantScatterChart } from '../components/Charts';
import { formatNumber, formatLargeNumber, classNames, debounce } from '../utils/helpers';
import { getQuadrantColor, QUADRANT_LABELS } from '../api/client';

const SORT_OPTIONS = [
  { value: 'strain_score', label: 'Strain Score' },
  { value: 'recovery_score', label: 'Recovery Score' },
  { value: 'efficiency_score', label: 'Efficiency Score' },
  { value: 'name', label: 'Country Name' },
  { value: 'population_millions', label: 'Population' },
];

export function Dashboard() {
  // console.log('[Dashboard] Component rendering');
  const [filters, setFilters] = useState({
    who_region: '',
    income_group: '',
    quadrant: '',
    sort_by: 'strain_score',
    sort_order: 'desc',
    search: '',
  });
  const [selectedCountry, setSelectedCountry] = useState(null);
  const [viewMode, setViewMode] = useState('cards');

  const { data: countriesData, loading: countriesLoading, error: countriesError, refetch: refetchCountries } = useCountries(filters);
  const { data: metaData, loading: metaLoading } = useMeta();
  // console.log('[Dashboard] useCountries returned:', { countriesData: countriesData?.countries?.length, loading: countriesLoading, error: countriesError });

  const countries = useMemo(() => {
    if (!countriesData?.countries) return [];
    let filtered = countriesData.countries;

    if (filters.search) {
      const search = filters.search.toLowerCase();
      filtered = filtered.filter(c =>
        c.name.toLowerCase().includes(search) || c.iso3.toLowerCase().includes(search)
      );
    }

    return filtered;
  }, [countriesData, filters.search]);

  const medians = countriesData?.medians || { strain: 0, recovery: 0 };

  const regions = useMemo(() => {
    if (!metaData?.who_regions) return [];
    return metaData.who_regions;
  }, [metaData]);

  const incomeGroups = useMemo(() => {
    if (!metaData?.income_groups) return [];
    return metaData.income_groups;
  }, [metaData]);

  const quadrants = useMemo(() => {
    if (!countriesData?.countries) return [];
    return [...new Set(countriesData.countries.map(c => c.quadrant))].sort();
  }, [countriesData]);

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value }));
  };

  const debouncedSearch = useMemo(
    () => debounce((value) => handleFilterChange('search', value), 300),
    []
  );

  useEffect(() => {
    debouncedSearch(filters.search);
  }, [filters.search, debouncedSearch]);

  if (countriesLoading && !countriesData) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-500 border-t-transparent" />
      </div>
    );
  }

  if (countriesError) {
    return (
      <div className="text-center py-12">
        <p className="text-red-600 mb-4">Error loading countries: {countriesError}</p>
        <button onClick={() => refetchCountries()} className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wide text-teal-700">
            For healthcare administrators, analysts, planners, and policymakers
          </p>
          <h1 className="mt-1 text-3xl font-bold text-gray-900">Explore health-system resilience and performance</h1>
          <p className="text-gray-500 mt-1">
            Compare synthetic indicators across 32 countries, investigate potential pressure points, and guide further analysis and planning.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setViewMode('cards')}
            className={classNames(
              'px-3 py-2 rounded-lg text-sm font-medium transition-colors',
              viewMode === 'cards' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            )}
          >
            Cards
          </button>
          <button
            onClick={() => setViewMode('table')}
            className={classNames(
              'px-3 py-2 rounded-lg text-sm font-medium transition-colors',
              viewMode === 'table' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            )}
          >
            Table
          </button>
          <button
            onClick={() => setViewMode('scatter')}
            className={classNames(
              'px-3 py-2 rounded-lg text-sm font-medium transition-colors',
              viewMode === 'scatter' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            )}
          >
            Quadrant
          </button>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 p-4 sm:p-6">
        <div className="flex flex-col sm:flex-row sm:flex-wrap gap-4 mb-6">
          <div className="flex-1 min-w-[200px]">
            <label className="block text-sm font-medium text-gray-700 mb-1">Search</label>
            <input
              type="text"
              value={filters.search}
              onChange={(e) => handleFilterChange('search', e.target.value)}
              placeholder="Search by country name or ISO3..."
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
            />
          </div>
          <div className="flex-1 min-w-[180px]">
            <label className="block text-sm font-medium text-gray-700 mb-1">WHO Region</label>
            <select
              value={filters.who_region}
              onChange={(e) => handleFilterChange('who_region', e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm bg-white"
            >
              <option value="">All Regions</option>
              {regions.map(r => <option key={r} value={r}>{r}</option>)}
            </select>
          </div>
          <div className="flex-1 min-w-[180px]">
            <label className="block text-sm font-medium text-gray-700 mb-1">Income Group</label>
            <select
              value={filters.income_group}
              onChange={(e) => handleFilterChange('income_group', e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm bg-white"
            >
              <option value="">All Income Groups</option>
              {incomeGroups.map(g => <option key={g} value={g}>{g}</option>)}
            </select>
          </div>
          <div className="flex-1 min-w-[180px]">
            <label className="block text-sm font-medium text-gray-700 mb-1">Quadrant</label>
            <select
              value={filters.quadrant}
              onChange={(e) => handleFilterChange('quadrant', e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm bg-white"
            >
              <option value="">All Quadrants</option>
              {quadrants.map(q => <option key={q} value={q}>{QUADRANT_LABELS[q] || q}</option>)}
            </select>
          </div>
          <div className="flex-1 min-w-[180px]">
            <label className="block text-sm font-medium text-gray-700 mb-1">Sort By</label>
            <select
              value={`${filters.sort_by},${filters.sort_order}`}
              onChange={(e) => {
                const [sort_by, sort_order] = e.target.value.split(',');
                handleFilterChange('sort_by', sort_by);
                handleFilterChange('sort_order', sort_order);
              }}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm bg-white"
            >
              {SORT_OPTIONS.flatMap(opt => [
                <option key={`${opt.value},desc`} value={`${opt.value},desc`}>{opt.label} ↓</option>,
                <option key={`${opt.value},asc`} value={`${opt.value},asc`}>{opt.label} ↑</option>,
              ])}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
          <StatCard label="Countries" value={countries.length} />
          <StatCard label="Median Strain" value={formatNumber(medians.strain)} unit="/100" />
          <StatCard label="Median Recovery" value={formatNumber(medians.recovery)} unit="/100" />
        </div>

        {viewMode === 'cards' && (
          <div className="grid auto-rows-fr grid-cols-1 items-stretch gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {countries.map((country, index) => (
              <CountryListItem
                key={country.iso3}
                country={country}
                onClick={(iso3) => setSelectedCountry(iso3)}
                style={{ '--card-delay': `${Math.min(index, 12) * 24}ms` }}
              />
            ))}
          </div>
        )}

        {viewMode === 'table' && (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider border-b border-gray-200">
                  <th className="pb-3 px-4">Country</th>
                  <th className="pb-3 px-4">Region</th>
                  <th className="pb-3 px-4">Income</th>
                  <th className="min-w-[190px] pb-3 px-4 text-center">Quadrant</th>
                  <th className="pb-3 px-4 text-right">Strain</th>
                  <th className="pb-3 px-4 text-right">Recovery</th>
                  <th className="pb-3 px-4 text-right">Efficiency</th>
                  <th className="pb-3 px-4 text-right">Population</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {countries.map(country => (
                  <tr key={country.iso3} className="hover:bg-gray-50 cursor-pointer" onClick={() => setSelectedCountry(country.iso3)}>
                    <td className="py-3 px-4 font-medium text-gray-900">{country.name} <span className="text-gray-400 text-normal">({country.iso3})</span></td>
                    <td className="py-3 px-4 text-gray-600">{country.who_region}</td>
                    <td className="py-3 px-4 text-gray-600">{country.income_group}</td>
                    <td className="min-w-[190px] py-3 px-4 text-center align-middle">
                      <span className={`quadrant-chip mx-auto inline-flex w-full max-w-[190px] items-center justify-center rounded-xl border px-3 py-1.5 text-center text-xs font-medium leading-4 whitespace-normal break-words ${getQuadrantColor(country.quadrant)}`}>
                        {QUADRANT_LABELS[country.quadrant] || country.quadrant}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-red-600">{formatNumber(country.strain_score)}</td>
                    <td className="py-3 px-4 text-right font-mono text-green-600">{country.recovery_score !== null ? formatNumber(country.recovery_score) : '—'}</td>
                    <td className="py-3 px-4 text-right font-mono text-blue-600">{formatNumber(country.efficiency_score)}</td>
                    <td className="py-3 px-4 text-right text-gray-600">{formatLargeNumber(country.population_millions * 1e6)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {viewMode === 'scatter' && (
          <div className="mt-4">
            <QuadrantScatterChart
              countries={countries}
              selectedIso3={selectedCountry}
              onSelect={setSelectedCountry}
              height={500}
            />
          </div>
        )}
      </div>

      {selectedCountry && (
        <CountryDetailModal
          iso3={selectedCountry}
          onClose={() => setSelectedCountry(null)}
        />
      )}
    </div>
  );
}

function StatCard({ label, value, unit = '' }) {
  return (
    <div className="bg-gray-50 rounded-xl p-4">
      <p className="text-sm text-gray-500">{label}</p>
      <p className="text-3xl font-bold text-gray-900 mt-1">{value}<span className="text-lg font-normal text-gray-500">{unit}</span></p>
    </div>
  );
}

function CountryDetailModal({ iso3, onClose }) {
  const { data, loading, error } = useCountries({}); // We'll fetch scorecard separately
  // For now, just show a link to the detail page
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50" onClick={onClose}>
      <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full max-h-[90vh] overflow-auto" onClick={e => e.stopPropagation()}>
        <div className="p-6 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-xl font-semibold text-gray-900">Country Detail</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-2xl leading-none">&times;</button>
        </div>
        <div className="p-6 text-center">
          <p className="text-gray-500 mb-4">Loading detailed scorecard...</p>
          <Link
            to={`/country/${iso3}`}
            onClick={onClose}
            className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            View Full Scorecard →
          </Link>
        </div>
      </div>
    </div>
  );
}