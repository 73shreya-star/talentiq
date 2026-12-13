import { Navigate, Route, Routes } from 'react-router-dom';
import PublicLayout from './layouts/PublicLayout.jsx';
import LandingPage from './pages/LandingPage/LandingPage.jsx';
import ComingSoonPage from './pages/ComingSoon/ComingSoonPage.jsx';
import ProtectedRoute from './components/common/ProtectedRoute.jsx';
import LoginPage from './pages/Auth/LoginPage.jsx';
import RegisterPage from './pages/Auth/RegisterPage.jsx';
import RoleSelectionPage from './pages/Auth/RoleSelectionPage.jsx';
import DashboardPage from './pages/Dashboard/DashboardPage.jsx';
import ResumeUploadPage from './pages/Resumes/ResumeUploadPage.jsx';
import ResumeListPage from './pages/Resumes/ResumeListPage.jsx';
import ResumeDetailPage from './pages/Resumes/ResumeDetailPage.jsx';
import JobNewPage from './pages/Jobs/JobNewPage.jsx';
import JobScreenPage from './pages/Jobs/JobScreenPage.jsx';
import HistoryPage from './pages/History/HistoryPage.jsx';
import HistoryRunPage from './pages/History/HistoryRunPage.jsx';
import JobResultsPage from './pages/Jobs/JobResultsPage.jsx';

export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/role" element={<RoleSelectionPage />} />
      </Route>

      <Route element={<ProtectedRoute role="hr" />}>
        <Route path="/hr/dashboard" element={<DashboardPage />} />
      </Route>
      <Route element={<ProtectedRoute role="candidate" />}>
        <Route path="/candidate/dashboard" element={<DashboardPage />} />
      </Route>

      <Route element={<ProtectedRoute />}>
        <Route path="/resumes" element={<ResumeListPage />} />
        <Route path="/resumes/upload" element={<ResumeUploadPage />} />
        <Route path="/resumes/:resumeId" element={<ResumeDetailPage />} />
        <Route path="/jobs/new" element={<JobNewPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/history/:runId" element={<HistoryRunPage />} />
        <Route path="/jobs/:jobId" element={<JobScreenPage />} />
        <Route path="/jobs/:jobId/results" element={<JobResultsPage />} />
      </Route>

      {/* Application pages: built in the next increments */}
      <Route path="/screening/job-description" element={<ComingSoonPage title="Job Description Input" step={8} />} />
      <Route path="/screening/results" element={<ComingSoonPage title="Screening Results" step={9} />} />
      <Route path="/screening/analysis/:resumeId" element={<ComingSoonPage title="Resume Analysis" step={10} />} />
      <Route path="/screening/report/:reportId" element={<ComingSoonPage title="Screening Report" step={11} />} />
      <Route path="/settings" element={<ComingSoonPage title="Profile & Settings" step={13} />} />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
