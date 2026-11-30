import { formatNumber } from '../utils/helpers';
import { getQuadrantColor, getQuadrantDotColor } from '../api/client';

export function ScoreCard({ country, showDetail = false }) {
  const { strain_score, recovery_score, efficiency_score, quadrant, recovery_by_metric } = country;

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm hover:shadow-md transition-shadow p-6">
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">{country.name} ({country.iso3})</h3>
          <p className="text-sm text-gray-500">{country.who_region} • {country.income_group}</p>
        </div>
        <div className="flex items-center gap-2">
          <span className={`w-3 h-3 rounded-full ${getQuadrantDotColor(quadrant)}`} />
          <span className={`px-2 py-1 text-xs font-medium rounded-full border ${getQuadrantColor(quadrant)}`}>
            {quadrant}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-4">
        <MetricScore
          label="Strain"
          value={strain_score}
          unit="/100"
          higherIsWorse={true}
          description="Capacity strain (higher = worse)"
        />
        <MetricScore
          label="Recovery"
          value={recovery_score}
          unit="/100"
          higherIsWorse={false}
          description="Return to baseline (higher = better)"
        />
        <MetricScore
          label="Efficiency"
          value={efficiency_score}
          unit="/100"
          higherIsWorse={false}
          description="Resource efficiency (higher = better)"
        />
      </div>

      {showDetail && recovery_by_metric && (
        <div className="border-t border-gray-100 pt-4">
          <h4 className="text-sm font-medium text-gray-700 mb-3">Recovery by Metric</h4>
          <div className="grid grid-cols-3 gap-4">
            {Object.entries(recovery_by_metric).map(([key, value]) => (
              <div key={key} className="text-center p-3 bg-gray-50 rounded-lg">
                <p className="text-2xl font-bold text-gray-900">{value !== null ? formatNumber(value) : '—'}</p>
                <p className="text-xs text-gray-500 capitalize">{key}</p>
                <p className="text-xs text-gray-400">% recovered</p>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="mt-4 flex items-center gap-4 text-xs text-gray-500">
        <span>{formatNumber(country.population_millions)}M people</span>
        {country.healthcare_model && <span>{country.healthcare_model}</span>}
        {country.is_eu_member && <span className="px-2 py-0.5 bg-blue-100 text-blue-700 rounded">EU</span>}
        {country.is_oecd_member && <span className="px-2 py-0.5 bg-green-100 text-green-700 rounded">OECD</span>}
      </div>
    </div>
  );
}

function MetricScore({ label, value, unit, higherIsWorse, description }) {
  const isGood = value !== null && ((higherIsWorse && value < 50) || (!higherIsWorse && value > 50));
  const colorClass = isGood ? 'text-green-600' : 'text-red-600';

  return (
    <div className="p-4 bg-gray-50 rounded-lg">
      <p className="text-xs text-gray-500 uppercase tracking-wide">{label}</p>
      <div className="flex items-baseline gap-1 mt-1">
        <span className={`text-3xl font-bold ${colorClass}`}>{value !== null ? formatNumber(value) : '—'}</span>
        <span className="text-gray-400">{unit}</span>
      </div>
      <p className="text-xs text-gray-400 mt-1">{description}</p>
    </div>
  );
}

export function CountryListItem({ country, onClick, style }) {
  return (
    <button
      onClick={() => onClick?.(country.iso3)}
      style={style}
      className="dashboard-card-enter group flex h-full min-h-[212px] w-full flex-col rounded-xl border border-gray-200 bg-white p-4 text-left shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-lg"
    >
      <div className="flex min-w-0 items-start gap-3">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-gray-100 ring-1 ring-inset ring-gray-200 transition-colors group-hover:bg-blue-50">
          <span className="text-sm font-bold tracking-wide text-gray-700">{country.iso3}</span>
        </div>
        <div className="min-w-0 flex-1">
          <h4 className="truncate text-sm font-semibold leading-5 text-gray-900" title={country.name}>
            {country.name}
          </h4>
          <p className="mt-1 min-h-10 line-clamp-2 text-xs leading-5 text-gray-500">
            {country.who_region} <span aria-hidden="true">·</span> {country.income_group}
          </p>
          <span
            className={`quadrant-chip mt-2 inline-flex max-w-full items-start gap-1.5 rounded-xl border px-2 py-1 text-[11px] font-medium leading-4 ${getQuadrantColor(country.quadrant)}`}
            title={country.quadrant}
          >
            <span className={`quadrant-dot mt-1 h-1.5 w-1.5 shrink-0 rounded-full ${getQuadrantDotColor(country.quadrant)}`} />
            <span className="whitespace-normal break-words">{country.quadrant}</span>
          </span>
        </div>
      </div>

      <div className="mt-auto grid grid-cols-3 gap-2 pt-4">
        <MetricMini label="Strain" value={country.strain_score} color="red" />
        <MetricMini label="Recovery" value={country.recovery_score} color="green" />
        <MetricMini label="Efficiency" value={country.efficiency_score} color="blue" />
      </div>
    </button>
  );
}

function MetricMini({ label, value, color }) {
  const colorMap = {
    red: 'score-value-strain',
    green: 'score-value-recovery',
    blue: 'score-value-efficiency',
  };

  return (
    <div className="score-tile flex min-h-16 min-w-0 flex-col items-center justify-center rounded-lg px-2 py-2">
      <p className="text-[11px] font-medium leading-4 text-gray-500">{label}</p>
      <p className={`mt-0.5 text-lg font-bold tabular-nums leading-6 ${colorMap[color]}`}>
        {value !== null ? value.toFixed(1) : '—'}
      </p>
    </div>
  );
}