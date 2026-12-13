/** Client-side checks that mirror the backend rules. The backend still validates everything. */
const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function validateLogin({ email, password }) {
  const errors = {};
  if (!EMAIL_RE.test(email.trim())) errors.email = 'Enter a valid email address.';
  if (!password) errors.password = 'Enter your password.';
  return errors;
}

export function validateRegister(values, role) {
  const errors = {};
  if (values.full_name.trim().length < 2) errors.full_name = 'Enter your full name (at least 2 characters).';
  if (!EMAIL_RE.test(values.email.trim())) errors.email = 'Enter a valid email address.';

  const pw = values.password;
  if (pw.length < 8) errors.password = 'Password must be at least 8 characters.';
  else if (!/[A-Za-z]/.test(pw) || !/\d/.test(pw)) errors.password = 'Use at least one letter and one number.';

  if (values.confirm !== pw) errors.confirm = 'Passwords do not match.';
  if (role === 'hr' && values.company_name.trim().length < 2) {
    errors.company_name = 'Company name is required for recruiter accounts.';
  }
  return errors;
}
