/** Screening history and PDF reports. Files are downloaded with the login token attached. */
import { api, apiBase, tokenStore } from './api.js';

export async function listHistory() {
  const data = await api.get('/history');
  return data.runs;
}

export async function getRun(runId) {
  const data = await api.get(`/history/${runId}`);
  return data.run;
}

export async function downloadReport(runId) {
  const response = await fetch(`${apiBase}/history/${runId}/report.pdf`, {
    headers: { Authorization: `Bearer ${tokenStore.get()}` },
    credentials: 'omit',
  });
  if (!response.ok) throw new Error('The report could not be downloaded.');
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `talentiq-report-${runId}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
