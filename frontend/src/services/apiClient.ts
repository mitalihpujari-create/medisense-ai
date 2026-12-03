export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, '') ||
  'http://localhost:8000/api/v1';

export const IS_DEMO_SANDBOX_ENV =
  String(import.meta.env.VITE_ENABLE_DEMO_SANDBOX || 'false').toLowerCase() === 'true';

const TOKEN_STORAGE_KEY = 'medisense_access_token';
const REFRESH_STORAGE_KEY = 'medisense_refresh_token';
const USER_STORAGE_KEY = 'medisense_user';
const SANDBOX_MODE_KEY = 'medisense_sandbox_mode';

export class ApiError extends Error {
  status: number;
  code?: string;
  details?: unknown;
  isNetworkError: boolean;

  constructor(
    message: string,
    status = 0,
    options?: { code?: string; details?: unknown; isNetworkError?: boolean }
  ) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = options?.code;
    this.details = options?.details;
    this.isNetworkError = options?.isNetworkError ?? false;
  }
}

export const tokenStorage = {
  getAccessToken(): string | null {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  },
  getRefreshToken(): string | null {
    return localStorage.getItem(REFRESH_STORAGE_KEY);
  },
  setTokens(accessToken: string, refreshToken?: string): void {
    localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
    if (refreshToken) {
      localStorage.setItem(REFRESH_STORAGE_KEY, refreshToken);
    }
  },
  getUser<T>(): T | null {
    const raw = localStorage.getItem(USER_STORAGE_KEY);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as T;
    } catch {
      return null;
    }
  },
  setUser(user: unknown): void {
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
  },
  isSandboxActive(): boolean {
    return localStorage.getItem(SANDBOX_MODE_KEY) === 'true' || IS_DEMO_SANDBOX_ENV;
  },
  setSandboxActive(active: boolean): void {
    if (active) {
      localStorage.setItem(SANDBOX_MODE_KEY, 'true');
    } else {
      localStorage.removeItem(SANDBOX_MODE_KEY);
    }
  },
  clearAll(): void {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(REFRESH_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
    localStorage.removeItem(SANDBOX_MODE_KEY);
  },
};

type UnauthorizedHandler = () => void;
let onUnauthorizedCallback: UnauthorizedHandler | null = null;

export function registerUnauthorizedHandler(handler: UnauthorizedHandler): void {
  onUnauthorizedCallback = handler;
}

interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown;
  skipAuth?: boolean;
  timeoutMs?: number;
}

export async function apiRequest<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const { body, skipAuth = false, timeoutMs = 20000, headers: customHeaders, ...rest } = options;
  const url = endpoint.startsWith('http')
    ? endpoint
    : `${API_BASE_URL}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;

  const headers = new Headers(customHeaders);
  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData;
  if (!isFormData && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  if (!skipAuth) {
    const token = tokenStorage.getAccessToken();
    if (token) {
      headers.set('Authorization', `Bearer ${token}`);
    }
  }

  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      ...rest,
      headers,
      signal: controller.signal,
      body:
        body === undefined
          ? undefined
          : isFormData
          ? (body as FormData)
          : JSON.stringify(body),
    });

    if (response.status === 401 && !skipAuth) {
      onUnauthorizedCallback?.();
      throw new ApiError('Your session has expired. Please sign in again.', 401, {
        code: 'UNAUTHORIZED',
      });
    }

    const contentType = response.headers.get('content-type') || '';
    const payload = contentType.includes('application/json')
      ? await response.json().catch(() => null)
      : await response.text().catch(() => null);

    if (!response.ok) {
      const detail =
        (payload && typeof payload === 'object' && ('detail' in payload || 'message' in payload)
          ? (payload as { detail?: string; message?: string }).detail ||
            (payload as { message?: string }).message
          : null) || `Request failed with status ${response.status}`;
      throw new ApiError(detail, response.status, { details: payload });
    }

    return payload as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError('The server took too long to respond. Please try again.', 408, {
        code: 'TIMEOUT',
        isNetworkError: true,
      });
    }
    throw new ApiError(
      'Unable to reach the MediSense AI backend. Check your connection or backend server.',
      0,
      { code: 'NETWORK_ERROR', isNetworkError: true }
    );
  } finally {
    window.clearTimeout(timer);
  }
}

export function uploadWithProgress<T>(
  endpoint: string,
  formData: FormData,
  onProgress: (percent: number) => void
): Promise<T> {
  const url = endpoint.startsWith('http')
    ? endpoint
    : `${API_BASE_URL}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;

  return new Promise<T>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', url);

    const token = tokenStorage.getAccessToken();
    if (token) {
      xhr.setRequestHeader('Authorization', `Bearer ${token}`);
    }

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        const pct = Math.round((event.loaded / event.total) * 100);
        onProgress(pct);
      }
    };

    xhr.onload = () => {
      let parsed: unknown = null;
      try {
        parsed = xhr.responseText ? JSON.parse(xhr.responseText) : null;
      } catch {
        parsed = xhr.responseText;
      }

      if (xhr.status === 401) {
        onUnauthorizedCallback?.();
        reject(new ApiError('Session expired. Please sign in again.', 401));
        return;
      }

      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(parsed as T);
      } else {
        const message =
          parsed && typeof parsed === 'object' && 'detail' in parsed
            ? String((parsed as { detail: unknown }).detail)
            : `Upload failed with status ${xhr.status}`;
        reject(new ApiError(message, xhr.status, { details: parsed }));
      }
    };

    xhr.onerror = () => {
      reject(
        new ApiError(
          'Upload failed due to a network error or unreachable backend.',
          0,
          { isNetworkError: true }
        )
      );
    };

    xhr.send(formData);
  });
}
