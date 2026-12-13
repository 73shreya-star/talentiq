/** Auth calls to the Flask backend. Tokens are stored via tokenStore in api.js. */
import { api, tokenStore } from './api.js';

export async function register(payload) {
  const data = await api.post('/auth/register', payload);
  tokenStore.set(data.access_token);
  return data.user;
}

export async function login(email, password) {
  const data = await api.post('/auth/login', { email, password });
  tokenStore.set(data.access_token);
  return data.user;
}

export async function logout() {
  try {
    await api.post('/auth/logout');
  } finally {
    tokenStore.clear();
  }
}

export async function fetchCurrentUser() {
  const data = await api.get('/auth/me');
  return data.user;
}
