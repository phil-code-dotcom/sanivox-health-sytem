const apiBaseOrigin = import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '');
const API_BASE = apiBaseOrigin
  ? `${apiBaseOrigin}${apiBaseOrigin.endsWith('/api') ? '' : '/api'}`
  : '/api';

function getErrorMessage(error, status) {
  if (typeof error?.detail === 'string') return error.detail;
  if (Array.isArray(error?.detail)) {
    const messages = error.detail
      .map(issue => {
        const path = Array.isArray(issue?.loc) ? issue.loc.slice(1).join('.') : '';
        const message = typeof issue?.msg === 'string' ? issue.msg : 'Invalid value';
        return path ? `${path}: ${message}` : message;
      })
      .filter(Boolean);
    if (messages.length) return messages.join('; ');
  }
  if (typeof error?.detail?.message === 'string') return error.detail.message;
  if (typeof error?.message === 'string') return error.message;
  if (typeof error?.error === 'string') return error.error;
  return `Request failed (HTTP ${status})`;
}

async function fetchEnvelope(endpoint, options = {}) {
  // console.log('[api] fetchEnvelope called:', endpoint);
  const response = await fetch(`${API_BASE}${endpoint}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(getErrorMessage(error, response.status));
  }

  const envelope = await response.json();
  // console.log('[api] fetchEnvelope success:', endpoint);
  return envelope.data;
}

async function fetchUploadTemplate() {
  const response = await fetch(`${API_BASE}/upload/template`);
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(getErrorMessage(error, response.status));
  }
  return response.blob();
}

export const api = {
  // Health check
  health: () => fetchEnvelope('/health'),

  // Metadata
  meta: () => fetchEnvelope('/meta'),

  // Countries list with filtering/sorting
  getCountries: (params = {}) => {
    const searchParams = new URLSearchParams();
    if (params.who_region) searchParams.set('who_region', params.who_region);
    if (params.income_group) searchParams.set('income_group', params.income_group);
    if (params.quadrant) searchParams.set('quadrant', params.quadrant);
    if (params.sort_by) searchParams.set('sort_by', params.sort_by);
    if (params.sort_order) searchParams.set('sort_order', params.sort_order);
    const query = searchParams.toString();
    return fetchEnvelope(`/countries${query ? `?${query}` : ''}`);
  },

  // Country comparison
  compareCountries: (iso3List) => {
    const iso3 = iso3List.join(',');
    return fetchEnvelope(`/countries/compare?iso3=${encodeURIComponent(iso3)}`);
  },

  // Country scorecard (full detail)
  getScorecard: (iso3) => fetchEnvelope(`/countries/${iso3}`),

  // Country time series
  getTimeseries: (iso3, options = {}) => {
    const { metrics = 'icu_occupancy_pct,ed_4hr_pct,elective_wait_weeks', freq = 'quarter', peer = false } = options;
    const searchParams = new URLSearchParams({ metrics, freq });
    if (peer) searchParams.set('peer', 'true');
    return fetchEnvelope(`/countries/${iso3}/timeseries?${searchParams.toString()}`);
  },

  // Country regions
  getRegions: (iso3) => fetchEnvelope(`/countries/${iso3}/regions`),

  // Drivers
  getDrivers: () => fetchEnvelope('/drivers'),

  // Insights
  getInsights: () => fetchEnvelope('/insights'),
  getInsight: (key) => fetchEnvelope(`/insights/${key}`),

  // Briefing
  getBriefing: (iso3, refresh = false) => fetchEnvelope(`/countries/${iso3}/briefing${refresh ? '?refresh=true' : ''}`),

  // AI data chat
  chat: (question, history = [], viewContext = null) => fetchEnvelope('/chat', {
    method: 'POST',
    body: JSON.stringify({ question, history, view_context: viewContext }),
  }),

  // Temporary CSV analysis
  getUploadTemplate: fetchUploadTemplate,
  previewUpload: file => fetchEnvelope('/upload/preview', {
    method: 'POST',
    headers: { 'Content-Type': 'text/csv' },
    body: file,
  }),
  analyzeUpload: file => fetchEnvelope('/upload/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'text/csv' },
    body: file,
  }),

  // Version
  getVersion: () => fetchEnvelope('/version'),
};

// Helper to format metric labels
export const METRIC_LABELS = {
  icu_occupancy_pct: 'ICU Occupancy',
  ed_4hr_pct: 'ED 4-Hour Performance',
  elective_wait_weeks: 'Elective Wait',
  excess_mortality_per_100k: 'Excess Mortality',
  readmission_30d_pct: 'Readmission 30-Day',
  avg_length_of_stay_days: 'Avg Length of Stay',
  health_spend_per_capita_usd: 'Health Spend Per Capita',
  vacancy_rate_pct: 'Vacancy Rate',
  burnout_index: 'Burnout Index',
  doctors_per_1000: 'Doctors per 1000',
  nurses_per_1000: 'Nurses per 1000',
};

export const METRIC_UNITS = {
  icu_occupancy_pct: '%',
  ed_4hr_pct: '%',
  elective_wait_weeks: 'weeks',
  excess_mortality_per_100k: 'per 100k',
  readmission_30d_pct: '%',
  avg_length_of_stay_days: 'days',
  health_spend_per_capita_usd: 'USD',
  vacancy_rate_pct: '%',
  burnout_index: 'index',
  doctors_per_1000: 'per 1000',
  nurses_per_1000: 'per 1000',
};

export const HIGHER_IS_WORSE = {
  icu_occupancy_pct: true,
  ed_4hr_pct: false,
  elective_wait_weeks: true,
  excess_mortality_per_100k: true,
  readmission_30d_pct: true,
  avg_length_of_stay_days: true,
  health_spend_per_capita_usd: false,
  vacancy_rate_pct: true,
  burnout_index: true,
  doctors_per_1000: false,
  nurses_per_1000: false,
};

export const QUADRANT_COLORS = {
  'Hit hard, lagging': 'bg-red-500',
  'Hit hard, recovered': 'bg-amber-500',
  'Mild, lagging': 'bg-blue-500',
  'Mild, recovered': 'bg-green-500',
};

export const QUADRANT_LABELS = {
  'Hit hard, lagging': 'High Strain / Low Recovery',
  'Hit hard, recovered': 'High Strain / High Recovery',
  'Mild, lagging': 'Low Strain / Low Recovery',
  'Mild, recovered': 'Low Strain / High Recovery',
};

export const PHASE_COLORS = {
  'Pre-Pandemic': 'bg-blue-500',
  'Acute Pandemic': 'bg-red-500',
  'Recovery': 'bg-amber-500',
  'Post-Pandemic': 'bg-green-500',
};

export function getQuadrantColor(quadrant) {
  const colors = {
    'Hit hard, lagging': 'bg-red-100 text-red-800 border-red-200',
    'Hit hard, recovered': 'bg-amber-100 text-amber-800 border-amber-200',
    'Mild, lagging': 'bg-blue-100 text-blue-800 border-blue-200',
    'Mild, recovered': 'bg-green-100 text-green-800 border-green-200',
  };
  return colors[quadrant] || 'bg-gray-100 text-gray-800 border-gray-200';
}

export function getQuadrantDotColor(quadrant) {
  const colors = {
    'Hit hard, lagging': 'bg-red-500',
    'Hit hard, recovered': 'bg-amber-500',
    'Mild, lagging': 'bg-blue-500',
    'Mild, recovered': 'bg-green-500',
  };
  return colors[quadrant] || 'bg-gray-500';
}