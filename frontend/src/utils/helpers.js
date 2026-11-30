export function formatNumber(value, decimals = 1) {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  return Number(value).toFixed(decimals);
}

export function formatLargeNumber(value) {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  const num = Number(value);
  if (num >= 1e9) return `${(num / 1e9).toFixed(1)}B`;
  if (num >= 1e6) return `${(num / 1e6).toFixed(1)}M`;
  if (num >= 1e3) return `${(num / 1e3).toFixed(1)}K`;
  return num.toString();
}

export function formatCurrency(value) {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(Number(value));
}

export function getQuadrantColor(quadrant) {
  const colors = {
    'High Strain, Low Recovery': 'bg-red-100 text-red-800 border-red-200',
    'High Strain, High Recovery': 'bg-amber-100 text-amber-800 border-amber-200',
    'Low Strain, Low Recovery': 'bg-blue-100 text-blue-800 border-blue-200',
    'Low Strain, High Recovery': 'bg-green-100 text-green-800 border-green-200',
    'No material shock': 'bg-gray-100 text-gray-800 border-gray-200',
  };
  return colors[quadrant] || 'bg-gray-100 text-gray-800 border-gray-200';
}

export function getQuadrantDotColor(quadrant) {
  const colors = {
    'High Strain, Low Recovery': 'bg-red-500',
    'High Strain, High Recovery': 'bg-amber-500',
    'Low Strain, Low Recovery': 'bg-blue-500',
    'Low Strain, High Recovery': 'bg-green-500',
    'No material shock': 'bg-gray-500',
  };
  return colors[quadrant] || 'bg-gray-500';
}

export function getPhaseColor(phase) {
  const colors = {
    'Pre-Pandemic': 'bg-blue-500',
    'Acute Pandemic': 'bg-red-500',
    'Recovery': 'bg-amber-500',
    'Post-Pandemic': 'bg-green-500',
  };
  return colors[phase] || 'bg-gray-500';
}

export function getPhaseTextColor(phase) {
  const colors = {
    'Pre-Pandemic': 'text-blue-600',
    'Acute Pandemic': 'text-red-600',
    'Recovery': 'text-amber-600',
    'Post-Pandemic': 'text-green-600',
  };
  return colors[phase] || 'text-gray-600';
}

export function sortCountries(countries, sortBy, sortOrder) {
  const ascending = sortOrder === 'asc';
  const sorted = [...countries].sort((a, b) => {
    let aVal = a[sortBy];
    let bVal = b[sortBy];
    if (aVal === null || aVal === undefined) aVal = ascending ? Infinity : -Infinity;
    if (bVal === null || bVal === undefined) bVal = ascending ? Infinity : -Infinity;
    if (aVal < bVal) return ascending ? -1 : 1;
    if (aVal > bVal) return ascending ? 1 : -1;
    return 0;
  });
  return sorted;
}

export function filterCountries(countries, filters) {
  return countries.filter(country => {
    if (filters.who_region && country.who_region !== filters.who_region) return false;
    if (filters.income_group && country.income_group !== filters.income_group) return false;
    if (filters.quadrant && country.quadrant !== filters.quadrant) return false;
    return true;
  });
}

export function debounce(fn, delay) {
  let timeoutId;
  return (...args) => {
    clearTimeout(timeoutId);
    timeoutId = setTimeout(() => fn(...args), delay);
  };
}

export function classNames(...classes) {
  return classes.filter(Boolean).join(' ');
}