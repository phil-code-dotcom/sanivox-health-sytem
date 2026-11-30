import { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useScorecard, useTimeseries, useRegions } from '../hooks/useApi';
import { PhaseBarChart, TimeSeriesChart, InsightChart } from '../components/Charts';
import { formatNumber, formatLargeNumber, formatCurrency, classNames } from '../utils/helpers';
import { METRIC_LABELS, METRIC_UNITS, HIGHER_IS_WORSE, PHASE_COLORS, getQuadrantColor, getQuadrantDotColor } from '../api/client';

const PERFORMANCE_METRICS = ['icu_occupancy_pct', 'ed_4hr_pct', 'elective_wait_weeks', 'excess_mortality_per_100k', 'readmission_30d_pct', 'avg_length_of_stay_days', 'health_spend_per_capita_usd'];

export function CountryDetail() {
  const { iso3 } = useParams();
  const { data: scorecard, loading: scorecardLoading, error: scorecardError } = useScorecard(iso3);
  const [tsMetric, setTsMetric] = useState('icu_occupancy_pct');
  const [tsFreq, setTsFreq] = useState('quarter');
  const [showPeer, setShowPeer] = useState(false);
  const { data: timeseries, loading: tsLoading } = useTimeseries(iso3, { metrics: PERFORMANCE_METRICS.join(','), freq: tsFreq, peer: showPeer });
  const { data: regions, loading: regionsLoading } = useRegions(iso3);

  if (scorecardLoading) {
    return <PageSkeleton title={`Loading ${iso3}...`} />;
  }

  if (scorecardError) {
    return <ErrorMessage message={scorecardError} />;
  }

  if (!scorecard) return null;

  const { country, phase_table, workforce, peers, waste_proxies, efficiency, method } = scorecard;

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link to="/" className="text-blue-600 hover:text-blue-800 text-sm font-medium flex items-center gap-1">
            ← Back to Dashboard
          </Link>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">{country.name} ({country.iso3})</h1>
            <p className="text-gray-500 flex items-center gap-2">
              <span>{country.who_region}</span>
              <span>•</span>
              <span>{country.income_group}</span>
              <span>•</span>
              <span>{formatLargeNumber(country.population_millions * 1e6)} population</span>
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className={`px-3 py-1 text-sm font-medium rounded-full border ${getQuadrantColor(country.quadrant)}`}>
            {country.quadrant}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <ScorePanel
          title="Strain Score"
          value={country.strain_score}
          unit="/100"
          color="red"
          higherIsWorse={true}
          description="Capacity strain from ICU, ED, and elective wait shocks"
        />
        <ScorePanel
          title="Recovery Score"
          value={country.recovery_score}
          unit="/100"
          color="green"
          higherIsWorse={false}
          description="Return to pre-pandemic baseline across metrics"
        />
        <ScorePanel
          title="Efficiency Score"
          value={country.efficiency_score}
          unit="/100"
          color="blue"
          higherIsWorse={false}
          description="Resource efficiency relative to spend and workforce"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Phase Performance" subtitle="Key metrics across pandemic phases">
          <div className="space-y-6">
            {phase_table.map((row, i) => (
              <PhaseBarChart key={row.metric} data={scorecard} metric={row.metric} height={200} />
            ))}
          </div>
        </Card>

        <Card title="Recovery by Metric" subtitle="Percentage returned to baseline">
          <div className="grid grid-cols-3 gap-4">
            {Object.entries(country.recovery_by_metric).map(([key, value]) => (
              <div key={key} className="text-center p-4 bg-gray-50 rounded-xl">
                <p className="text-3xl font-bold text-gray-900">{value !== null ? formatNumber(value) : '—'}</p>
                <p className="text-sm text-gray-500 capitalize">{key}</p>
                <p className="text-xs text-gray-400">% recovered</p>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Time Series" subtitle="Quarterly or yearly trends">
          <div className="mb-4 flex flex-wrap gap-2">
            <label className="flex items-center gap-2 text-sm">
              <select
                value={tsMetric}
                onChange={(e) => setTsMetric(e.target.value)}
                className="px-2 py-1 border border-gray-300 rounded text-sm bg-white"
              >
                {PERFORMANCE_METRICS.map(m => (
                  <option key={m} value={m}>{METRIC_LABELS[m] || m}</option>
                ))}
              </select>
            </label>
            <label className="flex items-center gap-2 text-sm">
              <select
                value={tsFreq}
                onChange={(e) => setTsFreq(e.target.value)}
                className="px-2 py-1 border border-gray-300 rounded text-sm bg-white"
              >
                <option value="quarter">Quarterly</option>
                <option value="year">Yearly</option>
              </select>
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={showPeer}
                onChange={(e) => setShowPeer(e.target.checked)}
                className="rounded border-gray-300"
              />
              Show peer median
            </label>
          </div>
          <TimeSeriesChart
            data={timeseries}
            metrics={PERFORMANCE_METRICS}
            height={350}
            showPeer={showPeer}
          />
        </Card>

        <Card title="Workforce Trends" subtitle="Annual workforce indicators">
          {workforce && (
            <TimeSeriesChart
              data={{
                x: workforce.years.map(String),
                series: [
                  { metric: 'burnout_index', values: workforce.burnout_index },
                  { metric: 'vacancy_rate_pct', values: workforce.vacancy_rate_pct },
                  { metric: 'doctors_per_1000', values: workforce.doctors_per_1000 },
                  { metric: 'nurses_per_1000', values: workforce.nurses_per_1000 },
                ],
              }}
              metrics={['burnout_index', 'vacancy_rate_pct', 'doctors_per_1000', 'nurses_per_1000']}
              height={350}
            />
          )}
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Peer Comparison" subtitle={`vs ${peers.group} median (Post-Pandemic)`}>
          <div className="space-y-4">
            {peers.metrics.map((metric, i) => (
              <PeerMetricRow key={i} metric={metric} />
            ))}
          </div>
        </Card>

        <Card title="Waste & Environmental Proxies" subtitle="Indirect indicators (labeled as proxies)">
          <div className="grid grid-cols-2 gap-4">
            <ProxyStat
              label="Readmission Bed Days / 100"
              pre={waste_proxies.readmission_bed_days_per_100.pre}
              post={waste_proxies.readmission_bed_days_per_100.post}
              unit=""
            />
            <ProxyStat
              label="LOS Change (days)"
              value={waste_proxies.los_change_days}
              unit="days"
            />
            <ProxyStat
              label="ICU High Pressure Share"
              value={formatNumber(waste_proxies.icu_high_pressure_share * 100)}
              unit="%"
            />
            <ProxyStat
              label="Spend Per Capita (Post)"
              value={formatCurrency(waste_proxies.spend_per_capita_usd)}
              unit=""
            />
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Efficiency Analysis" subtitle="Regression residual vs spend & workforce">
          <div className="space-y-4">
            <div className="text-center p-4 bg-gray-50 rounded-xl">
              <p className="text-4xl font-bold text-blue-600">{formatNumber(efficiency.score)}</p>
              <p className="text-sm text-gray-500">Efficiency Score /100</p>
            </div>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div><span className="text-gray-500">Model R²:</span> <span className="font-medium ml-2">{formatNumber(efficiency.model_r2 * 100)}%</span></div>
              <div><span className="text-gray-500">Countries (n):</span> <span className="font-medium ml-2">{efficiency.n}</span></div>
            </div>
            <div className="border-t border-gray-200 pt-4">
              <p className="text-sm font-medium text-gray-700 mb-2">Coefficients</p>
              <div className="space-y-1 text-sm">
                {Object.entries(efficiency.coefficients).map(([key, value]) => (
                  <div key={key} className="flex justify-between">
                    <span className="text-gray-600 capitalize">{key.replace(/_/g, ' ')}</span>
                    <span className="font-mono font-medium">{formatNumber(value)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </Card>

        <Card title="Regions / Health Systems" subtitle="Latest quarter performance by sub-national unit">
          {regionsLoading ? (
            <div className="h-64 flex items-center justify-center text-gray-400">Loading regions...</div>
          ) : regions?.regions?.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider border-b border-gray-200">
                    <th className="pb-3 px-4">System</th>
                    <th className="pb-3 px-4">Type</th>
                    <th className="pb-3 px-4 text-right">Pop (K)</th>
                    <th className="pb-3 px-4 text-right">Hospitals</th>
                    <th className="pb-3 px-4 text-right">ICU %</th>
                    <th className="pb-3 px-4 text-right">ED 4hr %</th>
                    <th className="pb-3 px-4 text-right">Wait (wks)</th>
                    <th className="pb-3 px-4 text-right">Spend/Cap</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {regions.regions.map((region, i) => (
                    <tr key={region.system_code} className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                      <td className="py-3 px-4 font-medium text-gray-900">{region.system_name}</td>
                      <td className="py-3 px-4 text-gray-600">{region.area_type}</td>
                      <td className="py-3 px-4 text-right text-gray-600">{formatLargeNumber(region.population_thousands * 1000)}</td>
                      <td className="py-3 px-4 text-right text-gray-600">{region.hospitals_count}</td>
                      <td className="py-3 px-4 text-right font-mono text-red-600">{formatNumber(region.icu_occupancy_pct)}%</td>
                      <td className="py-3 px-4 text-right font-mono text-green-600">{formatNumber(region.ed_4hr_pct)}%</td>
                      <td className="py-3 px-4 text-right font-mono text-amber-600">{formatNumber(region.elective_wait_weeks)}</td>
                      <td className="py-3 px-4 text-right text-gray-600">{formatCurrency(region.health_spend_per_capita_usd)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-gray-500 text-center py-8">No region data available</p>
          )}
        </Card>
      </div>

      <Card title="Methodology" subtitle="How scores are calculated">
        <div className="space-y-4 text-sm text-gray-600">
          <div>
            <h4 className="font-medium text-gray-900 mb-2">Strain Score</h4>
            <p>{method.strain}</p>
          </div>
          <div>
            <h4 className="font-medium text-gray-900 mb-2">Recovery Score</h4>
            <p>{method.recovery}</p>
          </div>
          <div>
            <h4 className="font-medium text-gray-900 mb-2">Efficiency Score</h4>
            <p>{method.efficiency}</p>
          </div>
          <div>
            <h4 className="font-medium text-gray-900 mb-2">Waste Proxies</h4>
            <p>{method.proxies}</p>
          </div>
        </div>
      </Card>
    </div>
  );
}

function ScorePanel({ title, value, unit, color, higherIsWorse, description }) {
  const isGood = value !== null && ((higherIsWorse && value < 50) || (!higherIsWorse && value > 50));
  const colorMap = { red: 'text-red-600 bg-red-50', green: 'text-green-600 bg-green-50', blue: 'text-blue-600 bg-blue-50' };

  return (
    <Card>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-gray-500">{title}</p>
          <p className="text-sm text-gray-400 mt-1">{description}</p>
        </div>
        <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${colorMap[color]}`}>
          <span className="text-2xl font-bold">{isGood ? '✓' : '⚠'}</span>
        </div>
      </div>
      <div className="mt-4">
        <p className={`text-5xl font-bold ${colorMap[color].split(' ')[0]}`}>{value !== null ? formatNumber(value) : '—'}<span className="text-2xl font-normal text-gray-400">{unit}</span></p>
        <div className="mt-2 h-2 bg-gray-200 rounded-full overflow-hidden">
          <div
            className="h-full rounded-full transition-all"
            style={{
              width: `${value !== null ? value : 0}%`,
              backgroundColor: isGood ? (color === 'red' ? '#ef4444' : color === 'green' ? '#22c55e' : '#3b82f6') : (color === 'red' ? '#ef4444' : color === 'green' ? '#22c55e' : '#3b82f6'),
            }}
          />
        </div>
      </div>
    </Card>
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

function PeerMetricRow({ metric }) {
  const gap = metric.gap;
  const isWorse = gap > 0;
  const color = isWorse ? 'text-red-600' : 'text-green-600';

  return (
    <div className="p-4 bg-gray-50 rounded-lg">
      <div className="flex items-center justify-between mb-2">
        <span className="font-medium text-gray-900">{metric.metric}</span>
        <span className={`text-sm font-medium ${color}`}>{gap > 0 ? '+' : ''}{formatNumber(gap)} vs median</span>
      </div>
      <div className="flex items-center gap-4 text-sm">
        <div className="flex-1">
          <span className="text-gray-500">Country:</span>
          <span className="font-mono ml-2">{formatNumber(metric.country)}</span>
        </div>
        <div className="flex-1">
          <span className="text-gray-500">Peer Median:</span>
          <span className="font-mono ml-2">{formatNumber(metric.peer_median)}</span>
        </div>
      </div>
    </div>
  );
}

function ProxyStat({ label, pre, post, value, unit }) {
  return (
    <div className="p-4 bg-gray-50 rounded-lg">
      <p className="text-xs text-gray-500 uppercase tracking-wide">{label}</p>
      {pre !== undefined && post !== undefined ? (
        <div className="mt-2 flex items-baseline gap-2">
          <span className="text-gray-400 text-sm">Pre:</span>
          <span className="text-2xl font-bold text-gray-900">{formatNumber(pre)}</span>
          <span className="text-gray-400 text-sm">→</span>
          <span className="text-2xl font-bold text-gray-900">{formatNumber(post)}</span>
          <span className="text-gray-400">{unit}</span>
        </div>
      ) : (
        <div className="mt-2 flex items-baseline gap-2">
          <span className="text-2xl font-bold text-gray-900">{value}</span>
          <span className="text-gray-400">{unit}</span>
        </div>
      )}
    </div>
  );
}

function PageSkeleton({ title }) {
  return (
    <div className="space-y-8">
      <h1 className="text-3xl font-bold text-gray-900">{title}</h1>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {[1, 2, 3].map(i => (
          <div key={i} className="bg-white rounded-xl border border-gray-200 p-6 animate-pulse">
            <div className="h-4 bg-gray-200 rounded w-3/4 mb-4" />
            <div className="h-12 bg-gray-200 rounded w-1/2" />
          </div>
        ))}
      </div>
    </div>
  );
}

function ErrorMessage({ message }) {
  return (
    <div className="text-center py-12">
      <p className="text-red-600 mb-4">Error: {message}</p>
    </div>
  );
}