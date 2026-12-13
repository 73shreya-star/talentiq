/** Job description and screening calls to the backend. */
import { api } from './api.js';

export async function createJob(payload) {
  const data = await api.post('/jobs', payload);
  return data.job;
}

export async function listJobs() {
  const data = await api.get('/jobs');
  return data.jobs;
}

export async function getJobResults(id) {
  return api.get(`/jobs/${id}/results`);
}

export function setCandidateStatus(jobId, resumeId, status) {
  return api.put(`/jobs/${jobId}/candidates/${resumeId}/status`, { status });
}

export async function getJob(id) {
  const data = await api.get(`/jobs/${id}`);
  return data.job;
}

export function screenResumes(jobId, resumeIds) {
  return api.post(`/jobs/${jobId}/screen`, { resume_ids: resumeIds });
}
