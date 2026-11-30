import { useState } from 'react';
import { api, METRIC_LABELS } from '../api/client';
import { TimeSeriesChart } from '../components/Charts';
import { formatNumber } from '../utils/helpers';

const MAX_FILE_BYTES = 5 * 1024 * 1024;
const METRICS = ['icu_occupancy_pct', 'ed_4hr_pct', 'elective_wait_weeks'];
const CHANGE_UNITS = {
  icu_occupancy_pct: 'pp',
  ed_4hr_pct: 'pp',
  elective_wait_weeks: 'weeks',
};
const PREVIEW_COLUMNS = [
  'system_id',
  'system_name',
  'country',
  'period',
  ...METRICS,
];

export function UploadAnalysis() {
  const [file, setFile] = useState(null);
  const [fileError, setFileError] = useState('');
  const [error, setError] = useState('');
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [selectedSystemId, setSelectedSystemId] = useState('');
  const [selectedMetric, setSelectedMetric] = useState(METRICS[0]);
  const [action, setAction] = useState('');

  const selectedSeries = result?.series.find(
    system => system.system_id === selectedSystemId
  );
  const selectedSummary = result?.summaries.find(
    system => system.system_id === selectedSystemId
  );
  const chartData = selectedSeries
    ? {
        x: selectedSeries.observations.map(row => row.period),
        series: [{
          metric: selectedMetric,
          values: selectedSeries.observations.map(row => row[selectedMetric]),
        }],
      }
    : null;

  const handleFileChange = event => {
    const selectedFile = event.target.files?.[0] || null;
    setFile(selectedFile);
    setFileError('');
    setError('');
    setPreview(null);
    setResult(null);
    setSelectedSystemId('');

    if (!selectedFile) return;
    if (!selectedFile.name.toLowerCase().endsWith('.csv')) {
      setFileError('Choose a file with a .csv extension.');
    } else if (selectedFile.size === 0) {
      setFileError('The selected file is empty.');
    } else if (selectedFile.size > MAX_FILE_BYTES) {
      setFileError('The file exceeds the 5 MB upload limit.');
    }
  };

  const handlePreview = async () => {
    if (!file || fileError) return;
    setAction('preview');
    setError('');
    try {
      setPreview(await api.previewUpload(file));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setAction('');
    }
  };

  const handleAnalyze = async () => {
    if (!file || !preview) return;
    setAction('analyze');
    setError('');
    try {
      const analysis = await api.analyzeUpload(file);
      setResult(analysis);
      setSelectedSystemId(analysis.series[0]?.system_id || '');
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setAction('');
    }
  };

  const handleTemplateDownload = async () => {
    setAction('template');
    setError('');
    try {
      const template = await api.getUploadTemplate();
      downloadBlob(template, 'sanivox-upload-template.csv');
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setAction('');
    }
  };

  const handleReset = () => {
    setFile(null);
    setFileError('');
    setError('');
    setPreview(null);
    setResult(null);
    setSelectedSystemId('');
    setAction('');
    const input = document.getElementById('upload-csv-file');
    if (input) input.value = '';
  };

  const handleExport = () => {
    if (!result?.summaries.length) return;
    const columns = Object.keys(result.summaries[0]);
    const csv = [
      columns.map(toCsvCell).join(','),
      ...result.summaries.map(row => columns.map(column => toCsvCell(row[column])).join(',')),
    ].join('\r\n');
    downloadBlob(new Blob([`\uFEFF${csv}`], { type: 'text/csv;charset=utf-8' }), 'sanivox-analysis-results.csv');
  };

  return (
    <div className="space-y-8">
      <header>
        <p className="text-sm font-semibold uppercase tracking-wide text-teal-700">Data exploration</p>
        <h1 className="mt-1 text-3xl font-bold text-gray-900">Upload &amp; Analyze</h1>
        <p className="mt-2 max-w-3xl text-gray-600">
          Analyze quarterly trends for health systems using the Sanivox CSV template.
          Uploaded files are processed for this analysis, not saved, and not sent to the AI assistant.
        </p>
      </header>

      <section className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm sm:p-7" aria-labelledby="upload-instructions-title">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h2 id="upload-instructions-title" className="text-lg font-semibold text-gray-900">Prepare your CSV</h2>
            <p className="mt-1 max-w-2xl text-sm text-gray-600">
              Use one row per health system per quarter. Replace the template example rows with your aggregate data.
            </p>
            <p className="mt-3 text-sm text-amber-800">
              Upload aggregate health-system data only. Do not include patient names, identifiers, or other personal information.
            </p>
          </div>
          <button
            type="button"
            onClick={handleTemplateDownload}
            disabled={Boolean(action)}
            className="shrink-0 rounded-xl border border-teal-200 bg-teal-50 px-4 py-2.5 text-sm font-semibold text-teal-800 transition hover:bg-teal-100 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {action === 'template' ? 'Preparing template…' : 'Download CSV template'}
          </button>
        </div>

        <div className="mt-6 grid gap-3 text-sm text-gray-600 sm:grid-cols-2">
          <p><span className="font-medium text-gray-800">Required columns:</span> system_id, system_name, country, period, ICU occupancy, ED 4-hour performance, elective waiting time.</p>
          <p><span className="font-medium text-gray-800">Period format:</span> YYYY-Q1 through YYYY-Q4. Each system needs at least two different periods.</p>
          <p><span className="font-medium text-gray-800">File limit:</span> 5 MB, 10,000 rows, and 500 systems.</p>
          <p><span className="font-medium text-gray-800">Valid ranges:</span> percentages 0–100; waiting time 0–1,000 weeks.</p>
          <p><span className="font-medium text-gray-800">Analysis:</span> descriptive averages and first-to-last changes, not causal findings or the built-in country scores.</p>
        </div>

        <div className="mt-6 border-t border-gray-100 pt-6">
          <label htmlFor="upload-csv-file" className="block text-sm font-semibold text-gray-800">
            Choose a CSV file
          </label>
          <div className="mt-2 flex flex-col gap-3 sm:flex-row sm:items-center">
            <input
              id="upload-csv-file"
              type="file"
              accept=".csv,text/csv"
              onChange={handleFileChange}
              className="block w-full max-w-xl rounded-lg border border-gray-300 bg-white text-sm text-gray-700 file:mr-4 file:border-0 file:bg-gray-100 file:px-4 file:py-2.5 file:text-sm file:font-semibold file:text-gray-700 hover:file:bg-gray-200"
            />
            <button
              type="button"
              onClick={handlePreview}
              disabled={!file || Boolean(fileError) || Boolean(action)}
              className="rounded-xl bg-teal-700 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {action === 'preview' ? 'Checking file…' : 'Validate & preview'}
            </button>
          </div>
          {file && !fileError && (
            <p className="mt-2 text-sm text-gray-500">{file.name} · {(file.size / 1024).toFixed(1)} KB</p>
          )}
          {fileError && <p className="mt-2 text-sm text-red-700" role="alert">{fileError}</p>}
        </div>
      </section>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800" role="alert">
          {error}
        </div>
      )}

      {preview && !result && (
        <section className="space-y-4" aria-labelledby="preview-title">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 id="preview-title" className="text-xl font-semibold text-gray-900">File validated</h2>
              <p className="mt-1 text-sm text-gray-600">
                {preview.row_count.toLocaleString()} rows across {preview.system_count.toLocaleString()} systems. Review the sample before analysis.
              </p>
            </div>
            <button
              type="button"
              onClick={handleAnalyze}
              disabled={Boolean(action)}
              className="rounded-xl bg-blue-700 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {action === 'analyze' ? 'Analyzing…' : 'Run analysis'}
            </button>
          </div>
          <DataTable rows={preview.preview} columns={PREVIEW_COLUMNS} />
        </section>
      )}

      {result && (
        <section className="space-y-6" aria-labelledby="results-title">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 id="results-title" className="text-2xl font-bold text-gray-900">Analysis results</h2>
              <p className="mt-1 text-sm text-gray-600">
                Trends compare each system’s earliest and latest reported quarters.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleExport}
                className="rounded-xl bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-800"
              >
                Export results CSV
              </button>
              <button
                type="button"
                onClick={handleReset}
                className="rounded-xl border border-gray-300 bg-white px-4 py-2.5 text-sm font-semibold text-gray-700 transition hover:bg-gray-50"
              >
                Analyze another file
              </button>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <SummaryCard label="Data rows analyzed" value={result.row_count.toLocaleString()} />
            <SummaryCard label="Health systems" value={result.system_count.toLocaleString()} />
          </div>

          <div className="grid gap-6 lg:grid-cols-5">
            <section className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm lg:col-span-3" aria-labelledby="trend-title">
              <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <h3 id="trend-title" className="text-lg font-semibold text-gray-900">Quarterly trend</h3>
                <div className="flex flex-wrap gap-2">
                  <label className="sr-only" htmlFor="upload-system-select">Health system</label>
                  <select
                    id="upload-system-select"
                    value={selectedSystemId}
                    onChange={event => setSelectedSystemId(event.target.value)}
                    className="rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700"
                  >
                    {result.series.map(system => (
                      <option key={system.system_id} value={system.system_id}>
                        {system.system_name} ({system.system_id})
                      </option>
                    ))}
                  </select>
                  <label className="sr-only" htmlFor="upload-metric-select">Metric</label>
                  <select
                    id="upload-metric-select"
                    value={selectedMetric}
                    onChange={event => setSelectedMetric(event.target.value)}
                    className="rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700"
                  >
                    {METRICS.map(metric => (
                      <option key={metric} value={metric}>{METRIC_LABELS[metric]}</option>
                    ))}
                  </select>
                </div>
              </div>
              <TimeSeriesChart
                data={chartData}
                metrics={[selectedMetric]}
                xKey="period"
                height={320}
              />
            </section>

            <section className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm lg:col-span-2" aria-labelledby="summary-title">
              <h3 id="summary-title" className="mb-1 text-lg font-semibold text-gray-900">Selected system summary</h3>
              <p className="mb-4 text-xs text-gray-500">
                {selectedSummary?.country} · {selectedSummary?.period_count} quarters · {selectedSummary?.first_period} to {selectedSummary?.last_period}
              </p>
              <dl className="space-y-3">
                {METRICS.map(metric => (
                  <div key={metric} className="rounded-xl bg-gray-50 p-3">
                    <dt className="text-sm font-medium text-gray-700">{METRIC_LABELS[metric]}</dt>
                    <dd className="mt-1 text-sm text-gray-600">
                      Mean: {formatNumber(selectedSummary?.[`mean_${metric}`])} {metric.endsWith('_pct') ? '%' : 'weeks'}
                    </dd>
                    <dd className="text-sm text-gray-600">
                      First-to-last change: {formatNumber(selectedSummary?.[`change_${metric}`])} {CHANGE_UNITS[metric]}
                    </dd>
                  </div>
                ))}
              </dl>
              <p className="mt-3 text-xs text-gray-500">
                Changes are latest quarter minus earliest quarter; percentage changes are in percentage points.
                They are descriptive and do not imply causation.
              </p>
            </section>
          </div>

          <DataTable
            rows={result.summaries}
            columns={Object.keys(result.summaries[0] || {})}
            title="Downloadable summary data"
          />
        </section>
      )}
    </div>
  );
}

function SummaryCard({ label, value }) {
  return (
    <div className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
      <p className="text-sm text-gray-500">{label}</p>
      <p className="mt-1 text-3xl font-bold text-gray-900">{value}</p>
    </div>
  );
}

function DataTable({ rows, columns, title }) {
  if (!rows?.length) return null;
  return (
    <div className="overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-sm">
      {title && <h3 className="px-5 pt-5 text-lg font-semibold text-gray-900">{title}</h3>}
      <div className="overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-gray-50 text-xs uppercase tracking-wide text-gray-500">
            <tr>
              {columns.map(column => (
                <th key={column} scope="col" className="whitespace-nowrap px-4 py-3 font-semibold">{column}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {rows.map((row, rowIndex) => (
              <tr key={`${row.system_id || 'row'}-${row.period || rowIndex}`} className="text-gray-700">
                {columns.map(column => (
                  <td key={column} className="whitespace-nowrap px-4 py-3">
                    {column === 'period_count'
                      ? row[column].toLocaleString()
                      : typeof row[column] === 'number'
                        ? formatNumber(row[column])
                        : row[column]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function toCsvCell(value) {
  const text = value == null ? '' : String(value);
  const safeText = typeof value === 'string' && /^[\s]*[=+\-@]/.test(text)
    ? `'${text}`
    : text;
  return `"${safeText.replace(/"/g, '""')}"`;
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
