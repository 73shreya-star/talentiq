/** Resume calls to the backend. Each file is stored and parsed on the server. */
import { api } from './api.js';

export function uploadResumes(files) {
  const form = new FormData();
  for (const file of files) form.append('files', file);
  return api.post('/resumes', form);
}

export async function listResumes() {
  const data = await api.get('/resumes');
  return data.resumes;
}

export async function getResume(id) {
  const data = await api.get(`/resumes/${id}`);
  return data.resume;
}

export function deleteResume(id) {
  return api.delete(`/resumes/${id}`);
}
