/**
 * Supabase client configuration and authentication utilities.
 * Provides authentication, session management, and database access.
 */

import { createClient } from '@supabase/supabase-js';
import type { User, Session } from '@/types/api';

// Supabase configuration
const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL!;
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!;

if (!supabaseUrl || !supabaseAnonKey) {
  throw new Error('Missing Supabase environment variables');
}

// Create Supabase client
export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
  auth: {
    persistSession: true,
    autoRefreshToken: true,
    detectSessionInUrl: true,
  },
});

// ========================= AUTHENTICATION UTILITIES =========================

/**
 * Sign in with email and password
 */
export const signIn = async (email: string, password: string) => {
  const { data, error } = await supabase.auth.signInWithPassword({
    email,
    password,
  });

  if (error) {
    console.error('Sign in error:', error);
    throw new Error(error.message);
  }

  return data;
};

/**
 * Sign up with email and password
 */
export const signUp = async (email: string, password: string, metadata?: Record<string, any>) => {
  const { data, error } = await supabase.auth.signUp({
    email,
    password,
    options: {
      data: metadata,
    },
  });

  if (error) {
    console.error('Sign up error:', error);
    throw new Error(error.message);
  }

  return data;
};

/**
 * Sign in with OAuth provider
 */
export const signInWithProvider = async (provider: 'google' | 'github' | 'linkedin') => {
  const { data, error } = await supabase.auth.signInWithOAuth({
    provider,
    options: {
      redirectTo: `${window.location.origin}/auth/callback`,
    },
  });

  if (error) {
    console.error(`${provider} sign in error:`, error);
    throw new Error(error.message);
  }

  return data;
};

/**
 * Sign out current user
 */
export const signOut = async () => {
  const { error } = await supabase.auth.signOut();

  if (error) {
    console.error('Sign out error:', error);
    throw new Error(error.message);
  }
};

/**
 * Get current session
 */
export const getSession = async (): Promise<Session | null> => {
  const { data: { session }, error } = await supabase.auth.getSession();

  if (error) {
    console.error('Get session error:', error);
    return null;
  }

  return session as Session | null;
};

/**
 * Get current user
 */
export const getCurrentUser = async (): Promise<User | null> => {
  const { data: { user }, error } = await supabase.auth.getUser();

  if (error) {
    console.error('Get user error:', error);
    return null;
  }

  return user as User | null;
};

/**
 * Reset password
 */
export const resetPassword = async (email: string) => {
  const { error } = await supabase.auth.resetPasswordForEmail(email, {
    redirectTo: `${window.location.origin}/auth/reset-password`,
  });

  if (error) {
    console.error('Reset password error:', error);
    throw new Error(error.message);
  }
};

/**
 * Update password
 */
export const updatePassword = async (newPassword: string) => {
  const { error } = await supabase.auth.updateUser({
    password: newPassword,
  });

  if (error) {
    console.error('Update password error:', error);
    throw new Error(error.message);
  }
};

/**
 * Update user metadata
 */
export const updateUserMetadata = async (metadata: Record<string, any>) => {
  const { error } = await supabase.auth.updateUser({
    data: metadata,
  });

  if (error) {
    console.error('Update user metadata error:', error);
    throw new Error(error.message);
  }
};

// ========================= SESSION UTILITIES =========================

/**
 * Check if user is authenticated
 */
export const isAuthenticated = async (): Promise<boolean> => {
  const session = await getSession();
  return !!session?.access_token;
};

/**
 * Get access token for API requests
 */
export const getAccessToken = async (): Promise<string | null> => {
  const session = await getSession();
  return session?.access_token || null;
};

/**
 * Refresh access token
 */
export const refreshToken = async (): Promise<Session | null> => {
  const { data: { session }, error } = await supabase.auth.refreshSession();

  if (error) {
    console.error('Refresh token error:', error);
    return null;
  }

  return session as Session | null;
};

// ========================= ROLE AND PERMISSION UTILITIES =========================

/**
 * Check if user has specific role
 */
export const hasRole = (user: User | null, role: string): boolean => {
  if (!user?.app_metadata?.roles) return false;
  return user.app_metadata.roles.includes(role);
};

/**
 * Check if user is admin
 */
export const isAdmin = (user: User | null): boolean => {
  return hasRole(user, 'admin') || hasRole(user, 'super_admin');
};

/**
 * Check if user is recruiter
 */
export const isRecruiter = (user: User | null): boolean => {
  return hasRole(user, 'recruiter') || isAdmin(user);
};

// ========================= ERROR HANDLING =========================

/**
 * Handle Supabase auth errors
 */
export const handleAuthError = (error: any): string => {
  console.error('Supabase auth error:', error);

  // Map common error messages to user-friendly text
  const errorMessages: Record<string, string> = {
    'Invalid login credentials': 'Invalid email or password. Please try again.',
    'Email not confirmed': 'Please check your email and click the confirmation link.',
    'User already registered': 'An account with this email already exists.',
    'Password should be at least 6 characters': 'Password must be at least 6 characters long.',
    'Signup is disabled': 'Account registration is currently disabled.',
    'Invalid email': 'Please enter a valid email address.',
    'Token has expired or is invalid': 'Your session has expired. Please sign in again.',
  };

  return errorMessages[error.message] || error.message || 'An unexpected error occurred.';
};

// ========================= TYPES =========================

export interface AuthState {
  user: User | null;
  session: Session | null;
  loading: boolean;
  error: string | null;
}

export interface AuthContextValue extends AuthState {
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (email: string, password: string, metadata?: Record<string, any>) => Promise<void>;
  signInWithProvider: (provider: 'google' | 'github' | 'linkedin') => Promise<void>;
  signOut: () => Promise<void>;
  resetPassword: (email: string) => Promise<void>;
  updatePassword: (newPassword: string) => Promise<void>;
  updateUserMetadata: (metadata: Record<string, any>) => Promise<void>;
  refreshSession: () => Promise<void>;
}

// ========================= CONSTANTS =========================

export const AUTH_EVENTS = {
  SIGNED_IN: 'SIGNED_IN',
  SIGNED_OUT: 'SIGNED_OUT',
  TOKEN_REFRESHED: 'TOKEN_REFRESHED',
  USER_UPDATED: 'USER_UPDATED',
  PASSWORD_RECOVERY: 'PASSWORD_RECOVERY',
} as const;

export const ROLES = {
  ADMIN: 'admin',
  SUPER_ADMIN: 'super_admin',
  RECRUITER: 'recruiter',
  USER: 'user',
} as const;