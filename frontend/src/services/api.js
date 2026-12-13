/**
 * Real API client for the Flask backend.
 * Pages still read mock data (src/data/mockData.js). Switch them to `api` calls as endpoints ship.
 *
 * Production builds require VITE_API_BASE_URL, so the app never silently falls back to localhost.
 * Vite embeds VITE_* values at build time, so they are public. Never put secrets in VITE_* variables.
 */
const configuredBase = import.meta.env.VITE_API_BASE_URL;

if (import.meta.env.PROD && !configuredBase) {
  throw new Error('VITE_API_BASE_URL is not set. Configure it in the Vercel project environment variables.');
}

const BASE_URL = configuredBase ?? 'http://localhost:5000/api';
const TOKEN_KEY = 'talentiq_access_token';

export const apiBase = BASE_URL;

export class ApiError extends Error {
  constructor(message, status, data) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

/** Token lives in sessionStorage: cleared when the tab closes, never sent to other origins. */
export const tokenStore = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  set: (token) => sessionStorage.setItem(TOKEN_KEY, token),
  clear: () => sessionStorage.removeItem(TOKEN_KEY),
};

async function request(path, { method = 'GET', body, headers = {}, ...rest } = {}) {
  const isFormData = body instanceof FormData;
  const token = tokenStore.get();

  const finalHeaders = { ...headers };
  if (!isFormData) finalHeaders['Content-Type'] = 'application/json';
  if (token) finalHeaders.Authorization = `Bearer ${token}`;

  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: finalHeaders,
    body: body === undefined ? undefined : isFormData ? body : JSON.stringify(body),
    credentials: 'omit', // Bearer tokens only; no cookies cross origins
    ...rest,
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401) tokenStore.clear();
    throw new ApiError(data?.message ?? response.statusText, response.status, data);
  }
  return data;
}

export const api = {
  get: (path, options) => request(path, { ...options, method: 'GET' }),
  post: (path, body, options) => request(path, { ...options, method: 'POST', body }),
  patch: (path, body, options) => request(path, { ...options, method: 'PATCH', body }),
  put: (path, body, options) => request(path, { ...options, method: 'PUT', body }),
  delete: (path, options) => request(path, { ...options, method: 'DELETE' }),
};
