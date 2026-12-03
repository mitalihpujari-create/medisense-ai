import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '@/App';
import { tokenStorage } from '@/services/apiClient';

describe('MediSense AI Frontend Integration & Guards', () => {
  beforeEach(() => {
    tokenStorage.clearAll();
    vi.restoreAllMocks();
    window.history.pushState({}, '', '/');
  });

  it('renders public home page with navigation and discovery preview', () => {
    render(<App />);
    expect(
      screen.getByText(/Connected Clinical Triage, Report OCR & Care Navigation/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Live Facility Discovery Preview/i)).toBeInTheDocument();
  });

  it('redirects unauthenticated users away from protected patient routes to login', async () => {
    window.history.pushState({}, '', '/patient/overview');
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Sign In to MediSense AI/i)).toBeInTheDocument();
    });
  });

  it('logs in via JWT API and routes patient to patient portal', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/auth/login')) {
        return new Response(
          JSON.stringify({
            user: {
              id: 'pat-1',
              full_name: 'Riya Verma',
              email: 'riya@example.com',
              role: 'patient',
              is_active: true,
            },
            tokens: { access_token: 'jwt-abc', token_type: 'bearer' },
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      return new Response(JSON.stringify([]), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      });
    });

    window.history.pushState({}, '', '/login');
    render(<App />);

    await userEvent.type(screen.getByLabelText(/Email Address/i), 'riya@example.com');
    await userEvent.type(screen.getByLabelText(/Password/i), 'StrongPass123');
    await userEvent.click(screen.getByRole('button', { name: /^Sign In$/i }));

    await waitFor(() => {
      expect(screen.getByText(/Welcome, Riya Verma/i)).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalled();
  });

  it('shows honest fallback error when Geeni AI backend is unavailable', async () => {
    tokenStorage.setTokens('jwt-pat');
    tokenStorage.setUser({
      id: 'pat-1',
      full_name: 'Riya Verma',
      email: 'riya@example.com',
      role: 'patient',
      is_active: true,
    });

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/auth/me')) {
        return new Response(
          JSON.stringify({
            id: 'pat-1',
            full_name: 'Riya Verma',
            email: 'riya@example.com',
            role: 'patient',
            is_active: true,
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      if (url.includes('/ai/geeni/chat')) {
        return new Response(JSON.stringify({ detail: 'AI service offline' }), {
          status: 503,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response(JSON.stringify([]), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      });
    });

    window.history.pushState({}, '', '/patient/geeni');
    render(<App />);

    const input = await screen.findByLabelText(/Geeni message input/i);
    await userEvent.type(input, 'I have a fever');
    await userEvent.click(screen.getByRole('button', { name: /Send message/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/Geeni AI backend is currently unavailable/i)
      ).toBeInTheDocument();
    });
  });

  it('blocks patient role from opening admin routes', async () => {
    tokenStorage.setTokens('jwt-pat');
    tokenStorage.setUser({
      id: 'pat-1',
      full_name: 'Riya Verma',
      email: 'riya@example.com',
      role: 'patient',
      is_active: true,
    });

    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          id: 'pat-1',
          full_name: 'Riya Verma',
          email: 'riya@example.com',
          role: 'patient',
          is_active: true,
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      )
    );

    window.history.pushState({}, '', '/admin/dashboard');
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Access Restricted/i)).toBeInTheDocument();
    });
  });
});
