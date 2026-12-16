import type { AuthSession } from './types';

const STORAGE_KEY = 'insurance-mall-auth-v3';

export const DEFAULT_SESSION: AuthSession = {
  user: {
    id: 1,
    username: 'heima',
    email: 'heima@example.com',
    displayName: '江汉大学-李逍遥',
  },
};

export function readSession(): AuthSession | null {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY);
    return value ? (JSON.parse(value) as AuthSession) : null;
  } catch {
    window.localStorage.removeItem(STORAGE_KEY);
    return null;
  }
}

export function saveSession(session: AuthSession): void {
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
}

export function clearSession(): void {
  window.localStorage.removeItem(STORAGE_KEY);
}
