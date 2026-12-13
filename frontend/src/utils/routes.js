/** Where each role lands after login or registration. */
export const dashboardPathFor = (role) => (role === 'hr' ? '/hr/dashboard' : '/candidate/dashboard');
