import { useState } from 'react';
import { useInsights, useInsight } from '../hooks/useApi';
import { InsightChart } from '../components/Charts';
import { formatNumber, classNames } from '../utils/helpers';

export function Insights() {
  const [selectedKey, setSelectedKey] = useState(null);
  const { data: insightsData, loading, error } = useInsights();
  const {
    data: insight,
    loading: insightLoading,
    error: insightError,
    refetch: refetchInsight,
  } = useInsight(selectedKey);

  if (loading) {
    return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-500 border-t-transparent" /></div>;
  }

  if (error) {
    return <div className="text-center py-12 text-red-600">Error loading insights: {error}</div>;
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Insights</h1>
        <p className="text-gray-500 mt-1">Review precomputed patterns from the synthetic dataset, with charts, data tables, and methodology.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <aside className="lg:col-span-1">
          <Card>
            <h3 className="text-lg font-semibold text-gray-900 mb-4">All Insights</h3>
            <div className="space-y-1">
              {insightsData?.insights?.map(item => (
                <button
                  key={item.key}
                  onClick={() => setSelectedKey(item.key)}
                  className={classNames(
                    'w-full text-left p-3 rounded-lg transition-all',
                    selectedKey === item.key
                      ? 'bg-blue-50 text-blue-700 border-l-4 border-blue-500'
                      : 'text-gray-700 hover:bg-gray-50'
                  )}
                >
                  <p className="font-medium text-sm">{item.title}</p>
                  <p className="text-xs text-gray-500 mt-1 line-clamp-2">{item.definition}</p>
                </button>
              ))}
            </div>
          </Card>

          <Card className="mt-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">About Insights</h3>
            <p className="text-sm text-gray-600">
              These precomputed findings summarize patterns in strain, recovery, efficiency, workforce, and relationships across the 32-country synthetic dataset.
            </p>
            <p className="text-sm text-gray-500 mt-2">
              Use them to guide further analysis. They are illustrative findings, not verified evidence about real health systems.
            </p>
          </Card>
        </aside>

        <main className="lg:col-span-2">
          {selectedKey && insightLoading ? (
            <Card>
              <div className="flex h-48 items-center justify-center text-sm text-gray-500" role="status">
                Loading insight…
              </div>
            </Card>
          ) : selectedKey && insightError ? (
            <Card>
              <div className="py-10 text-center">
                <p className="text-sm text-red-700">Could not load this insight: {insightError}</p>
                <button
                  type="button"
                  onClick={() => refetchInsight().catch(() => {})}
                  className="mt-4 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
                >
                  Retry
                </button>
              </div>
            </Card>
          ) : selectedKey && insight ? (
            <InsightDetail insight={insight} onClose={() => setSelectedKey(null)} />
          ) : (
            <Card>
              <div className="text-center py-12">
                <svg className="mx-auto h-16 w-16 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.734-.988-2.386l-.548-.547z" />
                </svg>
                <h3 className="mt-4 text-lg font-medium text-gray-900">Select an Insight</h3>
                <p className="mt-2 text-gray-500">Choose an insight from the sidebar to view its detailed analysis, charts, and data.</p>
              </div>
            </Card>
          )}
        </main>
      </div>
    </div>
  );
}

function InsightDetail({ insight, onClose }) {
  const { title, finding, definition, periods, table, chart, caveat } = insight;

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <h2 className="text-2xl font-bold text-gray-900">{title}</h2>
            <button onClick={onClose} className="text-gray-400 hover:text-gray-600 ml-auto">
              ← Back
            </button>
          </div>
          <p className="text-gray-500">{definition}</p>
        </div>
      </div>

      <Card>
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Key Finding</h3>
        <p className="text-gray-700 leading-relaxed">{finding}</p>
      </Card>

      <Card>
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Chart</h3>
        <InsightChart chart={chart} rows={table} />
      </Card>

      {table && table.length > 0 && (
        <Card>
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Data Table</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider border-b border-gray-200">
                  {Object.keys(table[0]).map(col => (
                    <th key={col} className="pb-3 px-4">{col}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {table.map((row, i) => (
                  <tr key={i} className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                    {Object.values(row).map((val, j) => (
                      <td key={j} className="py-3 px-4">
                        {typeof val === 'number' ? formatNumber(val) : val}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {periods && (
        <Card>
          <h3 className="text-lg font-semibold text-gray-900 mb-2">Analysis Periods</h3>
          <p className="text-sm text-gray-600">{periods}</p>
        </Card>
      )}

      {caveat && (
        <Card className="bg-amber-50 border-amber-200">
          <h3 className="text-lg font-semibold text-amber-900 mb-2">Caveat</h3>
          <p className="text-sm text-amber-800">{caveat}</p>
        </Card>
      )}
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