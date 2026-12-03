import React, { useEffect, useState } from 'react';

interface VerificationStatus {
  success: boolean;
  verified: boolean;
  email: string | null;
}

/**
 * Reminds a user whose real email is not yet verified. Signup no longer waits
 * on verification, so this is where an unverified address stays visible.
 */
const EmailVerifyBanner: React.FC = () => {
  const [email, setEmail] = useState<string | null>(null);
  const [resendState, setResendState] = useState<'idle' | 'sending' | 'sent' | 'error'>('idle');

  useEffect(() => {
    fetch('/api/check-verification-status', { credentials: 'include' })
      .then(res => (res.ok ? res.json() : null))
      .then((data: VerificationStatus | null) => {
        if (data && data.success && !data.verified && data.email) {
          setEmail(data.email);
        }
      })
      .catch(() => {});
  }, []);

  if (!email) return null;

  const resend = async () => {
    setResendState('sending');
    try {
      const res = await fetch('/api/resend-verification', { method: 'POST', credentials: 'include' });
      setResendState(res.ok ? 'sent' : 'error');
    } catch (error) {
      console.error('Failed to resend verification email:', error);
      setResendState('error');
    }
  };

  return (
    <div
      role="status"
      style={{
        backgroundColor: '#f0fdf4',
        borderBottom: '1px solid #bbf7d0',
        color: '#1f2937',
        padding: '10px 20px',
        fontSize: '0.875rem',
        textAlign: 'left',
      }}
    >
      <span style={{ maxWidth: '75ch', display: 'inline' }}>
        Please verify <strong>{email}</strong>: open the link we emailed you.{' '}
      </span>
      {resendState === 'sent' ? (
        <span style={{ color: '#166534' }}>Sent. Check your inbox.</span>
      ) : (
        <button
          onClick={resend}
          disabled={resendState === 'sending'}
          style={{
            background: 'none',
            border: 'none',
            padding: 0,
            color: '#6B8F7F',
            fontWeight: 600,
            textDecoration: 'underline',
            cursor: 'pointer',
            fontSize: 'inherit',
          }}
        >
          {resendState === 'sending' ? 'Sending...' : 'Resend email'}
        </button>
      )}
      {resendState === 'error' && (
        <span style={{ color: '#991b1b' }}> Couldn't send. Email support@yourtrainingmonkey.com.</span>
      )}
    </div>
  );
};

export default EmailVerifyBanner;
