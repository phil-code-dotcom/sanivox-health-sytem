import { useState } from 'react';
import {
  LineChart, Line, AreaChart, Area, BarChart, Bar, ComposedChart, ScatterChart, Scatter,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  Cell, ReferenceLine
} from 'recharts';
import { METRIC_LABELS, METRIC_UNITS, HIGHER_IS_WORSE } from '../api/client';
import { formatNumber } from '../utils/helpers';

const COLORS = ['#0f766e', '#e76f51', '#2f9e71', '#d99a22', '#7c6bb1', '#d66c91', '#138f9b', '#79a83b'];
const PHASE_CHART_COLORS = {
  'Pre-Pandemic': '#0f766e',
  'Acute Pandemic': '#e76f51',
  Recovery: '#d99a22',
  'Post-Pandemic': '#2f9e71',
};
const CHART_TOOLTIP_STYLE = {
  backgroundColor: 'var(--surface-color)',
  border: '1px solid var(--chart-tooltip-border)',
  borderRadius: '12px',
  color: 'var(--color-gray-900)',
};

export function TimeSeriesChart({ data, metrics, xKey = 'label', height = 300, showPeer = false }) {
  if (!data || !data.x || !data.series || data.series.length === 0) {
    return <div className="h-{height} flex items-center justify-center text-gray-400">No data available</div>;
  }

  const chartData = data.x.map((x, i) => {
    const row = { [xKey]: x };
    data.series.forEach(s => {
      row[s.metric] = s.values[i];
      if (s.metric.endsWith('_peer')) {
        row[`${s.metric.replace('_peer', '')}_peer`] = s.values[i];
      }
    });
    return row;
  });

  const metricConfigs = metrics.map((m, i) => ({
    key: m,
    label: METRIC_LABELS[m] || m,
    unit: METRIC_UNITS[m] || '',
    color: COLORS[i % COLORS.length],
    higherIsWorse: HIGHER_IS_WORSE[m] !== false,
  }));

  return (
    <div className="w-full" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
          <XAxis
            dataKey={xKey}
            tick={{ fontSize: 11, fill: 'var(--chart-axis)' }}
            axisLine={{ stroke: 'var(--chart-grid)' }}
            tickLine={{ stroke: 'var(--chart-grid)' }}
          />
          <YAxis
            tick={{ fontSize: 11, fill: 'var(--chart-axis)' }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            formatter={(value, name) => {
              const config = metricConfigs.find(c => name === c.key || name === `${c.key}_peer`);
              return [config ? `${formatNumber(value)} ${config.unit}` : formatNumber(value), config?.label || name];
            }}
            labelFormatter={(label) => label}
          />
          <Legend wrapperStyle={{ paddingTop: '10px' }} />
          {metricConfigs.map((config, i) => (
            <>
              <Line
                key={config.key}
                type="monotone"
                dataKey={config.key}
                stroke={config.color}
                strokeWidth={2}
                dot={false}
                activeDot={{ r: 6 }}
                name={config.label}
              />
              {showPeer && (
                <Line
                  key={`${config.key}-peer`}
                  type="monotone"
                  dataKey={`${config.key}_peer`}
                  stroke={config.color}
                  strokeWidth={2}
                  strokeDasharray="5 5"
                  dot={false}
                  name={`${config.label} (Peer Median)`}
                />
              )}
            </>
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function PhaseBarChart({ data, metric, height = 250 }) {
  if (!data || !data.phase_table) return null;

  const row = data.phase_table.find(r => r.metric === metric);
  if (!row) return null;

  const chartData = [
    { phase: 'Pre-Pandemic', value: row.pre },
    { phase: 'Acute Pandemic', value: row.acute },
    { phase: 'Recovery', value: row.recovery },
    { phase: 'Post-Pandemic', value: row.post },
  ];

  const unit = METRIC_UNITS[metric] || row.unit || '';
  const label = METRIC_LABELS[metric] || row.label || metric;

  return (
    <div className="w-full" style={{ height }}>
      <h4 className="text-sm font-medium text-gray-700 mb-3">{label} ({unit})</h4>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={chartData} layout="vertical" margin={{ top: 10, right: 30, left: 10, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
          <XAxis type="number" tick={{ fontSize: 11, fill: 'var(--chart-axis)' }} axisLine={false} tickLine={false} />
          <YAxis
            dataKey="phase"
            type="category"
            width={100}
            tick={{ fontSize: 11, fill: 'var(--chart-axis)' }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            formatter={(value) => [formatNumber(value), label]}
          />
          <Bar dataKey="value" radius={[0, 4, 4, 0]}>
            {chartData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={PHASE_CHART_COLORS[entry.phase] || COLORS[index]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function QuadrantScatterChart({ countries, selectedIso3, onSelect, height = 400 }) {
  if (!countries || countries.length === 0) return null;

  const chartData = countries.filter(c =>
    Number.isFinite(c.strain_score) && Number.isFinite(c.recovery_score)
  ).map(c => ({
    x: c.strain_score,
    y: c.recovery_score,
    iso3: c.iso3,
    name: c.name,
    quadrant: c.quadrant,
    efficiency: c.efficiency_score,
    population: c.population_millions,
    isSelected: c.iso3 === selectedIso3,
  }));

  if (chartData.length === 0) {
    return (
      <div className="flex w-full items-center justify-center text-sm text-gray-500" style={{ height }}>
        No countries have both strain and recovery scores to plot.
      </div>
    );
  }

  const medianStrain = calculateMedian(chartData.map(d => d.x));
  const medianRecovery = calculateMedian(chartData.map(d => d.y));

  return (
    <div className="flex w-full flex-col" style={{ height }}>
      <div className="min-h-0 flex-1">
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart data={chartData} margin={{ top: 18, right: 24, left: 14, bottom: 32 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
            <XAxis
              dataKey="x"
              type="number"
              domain={[0, 100]}
              tick={{ fontSize: 11, fill: 'var(--chart-axis)' }}
              axisLine={{ stroke: 'var(--chart-grid)' }}
              tickLine={{ stroke: 'var(--chart-grid)' }}
              label={{ value: 'Strain Score', position: 'insideBottom', offset: -20, fontSize: 12, fill: 'var(--chart-axis)' }}
            />
            <YAxis
              dataKey="y"
              type="number"
              domain={[0, 100]}
              tick={{ fontSize: 11, fill: 'var(--chart-axis)' }}
              axisLine={false}
              tickLine={false}
              label={{ value: 'Recovery Score', angle: -90, position: 'insideLeft', offset: 4, fontSize: 12, fill: 'var(--chart-axis)' }}
            />
            <Tooltip
              cursor={{ strokeDasharray: '3 3' }}
              contentStyle={CHART_TOOLTIP_STYLE}
              formatter={(value, name) => [
                formatNumber(value),
                name === 'x' ? 'Strain Score' : name === 'y' ? 'Recovery Score' : name,
              ]}
              labelFormatter={(_, payload) => {
                const item = payload?.[0]?.payload;
                return item ? `${item.name} (${item.iso3})` : '';
              }}
            />
            <ReferenceLine x={medianStrain} stroke="var(--chart-axis)" strokeDasharray="5 5" label={{ value: 'Median', position: 'top', fill: 'var(--chart-axis)', fontSize: 10 }} />
            <ReferenceLine y={medianRecovery} stroke="var(--chart-axis)" strokeDasharray="5 5" label={{ value: 'Median', position: 'left', fill: 'var(--chart-axis)', fontSize: 10, angle: -90 }} />
            <Scatter
              data={chartData}
              dataKey="y"
              name="Countries"
              isAnimationActive
              animationDuration={650}
              shape={point => {
                const { cx, cy, payload } = point;
                const fill = payload.isSelected ? '#0f766e' : getQuadrantFill(payload.quadrant);
                return (
                  <circle
                    className="quadrant-point"
                    cx={cx}
                    cy={cy}
                    r={payload.isSelected ? 7 : 5}
                    fill={fill}
                    stroke={payload.isSelected ? '#115e59' : 'var(--surface-color)'}
                    strokeWidth={payload.isSelected ? 2 : 1}
                    role={onSelect ? 'button' : undefined}
                    tabIndex={onSelect ? 0 : undefined}
                    aria-label={`${payload.name}: strain ${formatNumber(payload.x)}, recovery ${formatNumber(payload.y)}`}
                    onClick={() => onSelect?.(payload.iso3)}
                    onKeyDown={event => {
                      if (onSelect && (event.key === 'Enter' || event.key === ' ')) {
                        event.preventDefault();
                        onSelect(payload.iso3);
                      }
                    }}
                  />
                );
              }}
            />
          </ScatterChart>
        </ResponsiveContainer>
      </div>

      <div className="flex shrink-0 flex-wrap justify-center gap-x-4 gap-y-2 px-2 py-2 text-xs text-gray-600">
        <LegendItem color="#ef4444" label="High Strain / Low Recovery" />
        <LegendItem color="#f59e0b" label="High Strain / High Recovery" />
        <LegendItem color="#0f766e" label="Low Strain / Low Recovery" />
        <LegendItem color="#2f9e71" label="Low Strain / High Recovery" />
        <LegendItem color="#9ca3af" label="No Material Shock" />
      </div>
    </div>
  );
}

function calculateMedian(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2
    ? sorted[middle]
    : (sorted[middle - 1] + sorted[middle]) / 2;
}

function getQuadrantFill(quadrant) {
  const fills = {
    'Hit hard, lagging': '#e76f51',
    'Hit hard, recovered': '#d99a22',
    'Mild, lagging': '#0f766e',
    'Mild, recovered': '#2f9e71',
    'No material shock': '#9ca3af',
  };
  return fills[quadrant] || '#9ca3af';
}

function LegendItem({ color, label }) {
  return (
    <div className="flex items-center gap-2">
      <div className="w-3 h-3 rounded-full" style={{ backgroundColor: color }} />
      <span>{label}</span>
    </div>
  );
}

const DRIVER_METRIC_NAMES = {
  spend: 'Health spend per capita',
  workforce_density: 'Workforce density',
  vacancy: 'Vacancy rate',
  burnout: 'Burnout index',
  elective_wait: 'Elective wait',
  length_of_stay: 'Length of stay',
  readmission: '30-day readmission',
  ed_4hr: 'ED 4-hour performance',
};

const DRIVER_METRIC_SHORT_NAMES = {
  spend: 'Spend',
  workforce_density: 'Workforce',
  vacancy: 'Vacancy',
  burnout: 'Burnout',
  elective_wait: 'Waits',
  length_of_stay: 'Stay',
  readmission: 'Readmit',
  ed_4hr: 'ED 4-hr',
};

function driverMetricName(key) {
  return DRIVER_METRIC_NAMES[key] || METRIC_LABELS[key] || key.replaceAll('_', ' ');
}

function correlationTint(value) {
  const opacity = 0.06 + Math.abs(value) * 0.17;
  const color = value >= 0 ? '41, 128, 105' : '190, 104, 88';
  return `rgba(${color}, ${opacity})`;
}

export function CorrelationHeatmap({ pairs, height = 400 }) {
  const [selectedCell, setSelectedCell] = useState(null);
  if (!pairs || pairs.length === 0) return null;

  const metrics = [...new Set(pairs.flatMap(p => [p.x, p.y]))];

  return (
    <div className="w-full" style={{ minHeight: height }}>
      <div className="overflow-x-auto pb-2">
        <table className="w-full min-w-[790px] table-fixed border-separate border-spacing-1 text-center">
          <thead>
            <tr>
              <th className="w-36 p-2 text-left text-xs font-medium text-gray-500" />
              {metrics.map(m => (
                <th
                  key={m}
                  scope="col"
                  title={driverMetricName(m)}
                  className="h-12 px-1 text-center align-bottom text-[10px] font-semibold leading-3 text-gray-500"
                >
                  {DRIVER_METRIC_SHORT_NAMES[m] || driverMetricName(m)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {metrics.map(y => (
              <tr key={y}>
                <th scope="row" title={driverMetricName(y)} className="px-2 py-1 text-left text-xs font-medium leading-4 text-gray-600">
                  {driverMetricName(y)}
                </th>
                {metrics.map(x => {
                  const pair = pairs.find(p => (p.x === x && p.y === y) || (p.x === y && p.y === x));
                  const value = pair ? pair.r : (x === y ? 1 : null);
                  if (value === null) {
                    return <td key={`${y}-${x}`} className="p-1"><span className="block h-10 rounded-lg bg-gray-50" aria-hidden="true" /></td>;
                  }
                  const description = `${driverMetricName(y)} and ${driverMetricName(x)}: r = ${value.toFixed(2)}${pair ? `, ${pair.strength} ${pair.direction}` : ', self-correlation'}`;
                  return (
                    <td key={`${y}-${x}`} className="p-1">
                      <button
                        type="button"
                        aria-label={description}
                        aria-pressed={selectedCell?.x === x && selectedCell?.y === y}
                        title={description}
                        onClick={() => setSelectedCell({ x, y, value, pair })}
                        className="correlation-cell flex h-10 w-full items-center justify-center rounded-lg border border-white/60 text-[11px] font-semibold tabular-nums text-gray-800 shadow-sm transition-all duration-150 hover:z-10 hover:scale-[1.05] hover:shadow-md focus-visible:relative focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
                        style={{ backgroundColor: correlationTint(value) }}
                      >
                        {value.toFixed(2)}
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-3 text-gray-600">
          <span className="inline-flex items-center gap-1.5"><span className="h-3 w-3 rounded bg-teal-700/20" />Positive</span>
          <span className="inline-flex items-center gap-1.5"><span className="h-3 w-3 rounded bg-rose-700/20" />Negative</span>
        </div>
        <p aria-live="polite" className="text-gray-500">
          {selectedCell
            ? `${driverMetricName(selectedCell.y)} × ${driverMetricName(selectedCell.x)} · r = ${selectedCell.value.toFixed(2)}${selectedCell.pair ? ` · ${selectedCell.pair.strength} ${selectedCell.pair.direction}` : ''}`
            : 'Select a cell for correlation details'}
        </p>
      </div>
    </div>
  );
}

function normalizeChartToken(value) {
  return value == null ? '' : String(value).trim().toLowerCase();
}

function getInsightChartData(rows, chart) {
  if (!Array.isArray(rows) || rows.length === 0 || !chart?.series?.length) return [];

  const hasXColumn = rows.some(row => row?.[chart.x] != null);
  const hasSeriesColumns = chart.series.every(item => rows.some(row => row?.[item.key] != null));
  if (hasXColumn && hasSeriesColumns) {
    return rows.filter(row => row?.[chart.x] != null);
  }

  const seriesRows = chart.series.map(item => {
    const tokens = new Set([item.key, item.name].map(normalizeChartToken));
    const row = rows.find(candidate => Object.values(candidate).some(value => tokens.has(normalizeChartToken(value))));
    return { item, row };
  });
  if (seriesRows.some(({ row }) => !row)) return [];

  const valueColumns = Object.keys(rows[0]).filter(key =>
    key !== chart.x && rows.every(row => typeof row[key] === 'number' && Number.isFinite(row[key]))
  );
  return valueColumns.map(column => ({
    [chart.x]: column,
    ...Object.fromEntries(seriesRows.map(({ item, row }) => [item.key, row[column]])),
  }));
}

export function InsightChart({ chart, rows = [] }) {
  if (!chart) return <div className="flex h-64 items-center justify-center text-gray-400">No chart data available</div>;

  const { type, x, series = [] } = chart;

  if (type === 'scatter') {
    const scatterSeries = series.filter(item => Array.isArray(item.data));
    const scatterData = scatterSeries.flatMap(item => item.data)
      .filter(point => Number.isFinite(Number(point.x)) && Number.isFinite(Number(point.y)))
      .map(point => ({ x: Number(point.x), y: Number(point.y) }));
    if (scatterData.length === 0) {
      return <div className="flex h-64 items-center justify-center text-gray-400">No chart data available</div>;
    }

    const xLabel = x.replaceAll('_', ' ');
    const yLabel = (chart.y || 'y').replaceAll('_', ' ');
    const xValues = scatterData.map(point => point.x);
    const minX = Math.min(...xValues);
    const maxX = Math.max(...xValues);
    const trendline = chart.trendline
      ? [minX, maxX].map(value => ({
        x: value,
        y: chart.trendline.slope * value + chart.trendline.intercept,
      }))
      : [];

    return (
      <div className="h-[340px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={scatterData} margin={{ top: 10, right: 24, left: 8, bottom: 28 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
            <XAxis
              dataKey="x"
              type="number"
              name={xLabel}
              tick={{ fontSize: 11, fill: 'var(--chart-axis)' }}
              axisLine={{ stroke: 'var(--chart-grid)' }}
              tickLine={{ stroke: 'var(--chart-grid)' }}
              label={{ value: xLabel, position: 'insideBottom', offset: -18, fill: 'var(--chart-axis)', fontSize: 11 }}
            />
            <YAxis
              dataKey="y"
              type="number"
              name={yLabel}
              tick={{ fontSize: 11, fill: 'var(--chart-axis)' }}
              axisLine={false}
              tickLine={false}
              label={{ value: yLabel, angle: -90, position: 'insideLeft', fill: 'var(--chart-axis)', fontSize: 11 }}
            />
            <Tooltip
              contentStyle={CHART_TOOLTIP_STYLE}
              formatter={(value, name) => [formatNumber(value), name === 'y' ? yLabel : name]}
              labelFormatter={(_, payload) => {
                const point = payload?.[0]?.payload;
                return point ? `${xLabel}: ${formatNumber(point.x)}` : '';
              }}
            />
            <Legend />
            {scatterSeries.map((item, index) => (
              <Scatter
                key={item.key}
                data={item.data}
                dataKey="y"
                name={item.name}
                fill={COLORS[index % COLORS.length]}
                fillOpacity={0.45}
                isAnimationActive={false}
              />
            ))}
            {trendline.length > 0 && (
              <Line
                data={trendline}
                type="linear"
                dataKey="y"
                name="Trend line"
                stroke={COLORS[1]}
                strokeWidth={2}
                strokeDasharray="6 4"
                dot={false}
                activeDot={false}
                isAnimationActive={false}
              />
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    );
  }

  const chartData = getInsightChartData(rows, chart);
  if (chartData.length === 0 || series.length === 0) {
    return <div className="flex h-64 items-center justify-center text-gray-400">No chart data available</div>;
  }

  const crowdedLabels = chartData.length > 12;
  const labelInterval = crowdedLabels ? Math.ceil(chartData.length / 12) - 1 : 0;
  const axisProps = {
    dataKey: x,
    interval: labelInterval,
    angle: crowdedLabels ? -35 : 0,
    textAnchor: crowdedLabels ? 'end' : 'middle',
    height: crowdedLabels ? 62 : 34,
    tick: { fontSize: 10, fill: 'var(--chart-axis)' },
    axisLine: { stroke: 'var(--chart-grid)' },
    tickLine: { stroke: 'var(--chart-grid)' },
  };
  const formatTooltipValue = (value, name) => [formatNumber(value), name];

  if (type === 'bar') {
    return (
      <div className={`w-full ${crowdedLabels ? 'h-[360px]' : 'h-72'}`}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 10, right: 20, left: 0, bottom: crowdedLabels ? 24 : 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
            <XAxis {...axisProps} />
            <YAxis tick={{ fontSize: 10, fill: 'var(--chart-axis)' }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={CHART_TOOLTIP_STYLE} formatter={formatTooltipValue} />
            <Legend />
            {series.map((s, i) => (
              <Bar
                key={s.key}
                dataKey={s.key}
                fill={COLORS[i % COLORS.length]}
                radius={[6, 6, 0, 0]}
                name={s.name}
                isAnimationActive
                animationDuration={650}
                animationEasing="ease-out"
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
    );
  }

  if (type === 'line' || type === 'area') {
    const ChartComponent = type === 'area' ? AreaChart : LineChart;
    const SeriesComponent = type === 'area' ? Area : Line;
    return (
      <div className={`w-full ${crowdedLabels ? 'h-[360px]' : 'h-72'}`}>
        <ResponsiveContainer width="100%" height="100%">
          <ChartComponent data={chartData} margin={{ top: 10, right: 24, left: 0, bottom: crowdedLabels ? 24 : 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
            <XAxis {...axisProps} />
            <YAxis tick={{ fontSize: 10, fill: 'var(--chart-axis)' }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={CHART_TOOLTIP_STYLE} formatter={formatTooltipValue} />
            <Legend wrapperStyle={{ paddingTop: '8px' }} />
            {series.map((s, i) => (
              <SeriesComponent
                key={s.key}
                type="monotone"
                dataKey={s.key}
                name={s.name}
                stroke={COLORS[i % COLORS.length]}
                strokeWidth={2.5}
                dot={type === 'line' ? { r: 2, strokeWidth: 0 } : false}
                activeDot={type === 'line' ? { r: 5 } : undefined}
                fill={COLORS[i % COLORS.length]}
                fillOpacity={type === 'area' ? 0.14 : undefined}
                isAnimationActive
                animationDuration={650}
                animationEasing="ease-out"
              />
            ))}
          </ChartComponent>
        </ResponsiveContainer>
      </div>
    );
  }

  return <div className="h-64 flex items-center justify-center text-gray-400">Unsupported chart type: {type}</div>;
}