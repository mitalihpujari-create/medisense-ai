import { apiRequest, tokenStorage } from './apiClient';
import type {
  AuthResponse,
  LoginRequest,
  RegisterRequest,
  User,
  UserRole,
} from '@/types/api';

export const authService = {
  async login(payload: LoginRequest): Promise<AuthResponse> {
    const res = await apiRequest<AuthResponse>('/auth/login', {
      method: 'POST',
      body: payload,
      skipAuth: true,
    });
    tokenStorage.setSandboxActive(false);
    tokenStorage.setTokens(res.tokens.access_token, res.tokens.refresh_token);
    tokenStorage.setUser(res.user);
    return res;
  },

  async register(payload: RegisterRequest): Promise<AuthResponse> {
    const res = await apiRequest<AuthResponse>('/auth/register', {
      method: 'POST',
      body: payload,
      skipAuth: true,
    });
    tokenStorage.setSandboxActive(false);
    tokenStorage.setTokens(res.tokens.access_token, res.tokens.refresh_token);
    tokenStorage.setUser(res.user);
    return res;
  },

  async fetchCurrentUser(): Promise<User> {
    if (tokenStorage.isSandboxActive()) {
      const localUser = tokenStorage.getUser<User>();
      if (localUser) return localUser;
    }
    const user = await apiRequest<User>('/auth/me');
    tokenStorage.setUser(user);
    return user;
  },

  async logout(): Promise<void> {
    try {
      if (!tokenStorage.isSandboxActive() && tokenStorage.getAccessToken()) {
        await apiRequest('/auth/logout', { method: 'POST' });
      }
    } catch {
      // Clear local session regardless of server response
    } finally {
      tokenStorage.clearAll();
    }
  },

  /**
   * Explicit UI Sandbox Preview session for inspecting role portals
   * when no FastAPI backend is running. Always visibly labelled in the UI.
   */
  enterSandboxSession(role: UserRole): AuthResponse {
    const roleNames: Record<UserRole, string> = {
      patient: 'Aarav Sharma (Sandbox Patient)',
      doctor: 'Dr. Meera Nair (Sandbox Doctor)',
      staff: 'Kavya Rao (Sandbox Reception)',
      pharmacy: 'Vikram Shetty (Sandbox Pharmacy)',
      admin: 'Nexora Ops (Sandbox Admin)',
    };
    const sandboxUser: User = {
      id: `sandbox-${role}`,
      full_name: roleNames[role],
      email: `${role}.sandbox@medisense.local`,
      role,
      department: role === 'doctor' ? 'General Medicine' : undefined,
      specialization: role === 'doctor' ? 'Internal Medicine' : undefined,
      is_active: true,
      is_sandbox_demo: true,
    };
    const tokens = {
      access_token: `sandbox-preview-token-${role}`,
      token_type: 'bearer',
    };
    tokenStorage.setSandboxActive(true);
    tokenStorage.setTokens(tokens.access_token);
    tokenStorage.setUser(sandboxUser);
    return { user: sandboxUser, tokens };
  },
};
