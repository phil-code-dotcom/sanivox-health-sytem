import { useState, useEffect, useCallback } from 'react';
import { api } from '../api/client';

export function useApi(fetchFn, deps = [], enabled = true) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const execute = useCallback(async (...args) => {
    // console.log('[useApi] execute called');
    setLoading(true);
    setError(null);
    try {
      const result = await fetchFn(...args);
      // console.log('[useApi] fetch succeeded', result);
      setData(result);
      return result;
    } catch (err) {
      console.error('[useApi] fetch failed', err);
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [fetchFn]);

  useEffect(() => {
    // console.log('[useApi] useEffect running, deps:', deps);
    if (enabled) {
      execute().catch(() => {});
    }
  }, deps);

  return {
    data,
    loading: enabled ? loading : false,
    error: enabled ? error : null,
    refetch: execute,
  };
}

export function useCountries(filters = {}) {
  return useApi(
    () => api.getCountries(filters),
    [filters.who_region, filters.income_group, filters.quadrant, filters.sort_by, filters.sort_order]
  );
}

export function useScorecard(iso3) {
  return useApi(
    () => api.getScorecard(iso3),
    [iso3]
  );
}

export function useTimeseries(iso3, options = {}) {
  return useApi(
    () => api.getTimeseries(iso3, options),
    [iso3, options.metrics, options.freq, options.peer]
  );
}

export function useRegions(iso3) {
  return useApi(
    () => api.getRegions(iso3),
    [iso3]
  );
}

export function useDrivers() {
  return useApi(() => api.getDrivers(), []);
}

export function useInsights() {
  return useApi(() => api.getInsights(), []);
}

export function useInsight(key) {
  return useApi(
    () => api.getInsight(key),
    [key],
    Boolean(key)
  );
}

export function useComparison(iso3List) {
  return useApi(
    () => api.compareCountries(iso3List),
    [iso3List.join(',')],
    iso3List.length >= 2
  );
}

export function useBriefing(iso3, refresh = false) {
  return useApi(
    () => api.getBriefing(iso3, refresh),
    [iso3, refresh]
  );
}

export function useMeta() {
  return useApi(() => api.meta(), []);
}

export function useHealth() {
  return useApi(() => api.health(), []);
}