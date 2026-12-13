import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth.js';
import { dashboardPathFor } from '../../utils/routes.js';

/** Blocks pages for logged-out users, and sends users to their own portal if the role is wrong. */
export default function ProtectedRoute({ role }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) return <p className="page-loading">Checking your session…</p>;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (role && user.role !== role) return <Navigate to={dashboardPathFor(user.role)} replace />;
  return <Outlet />;
}
