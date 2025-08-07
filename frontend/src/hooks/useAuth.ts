/**
 * Authentication hook for managing user state and auth operations.
 * Provides a clean interface for authentication throughout the app.
 */

import { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { useRouter } from 'next/router';
import { toast } from 'react-hot-toast';
import {
  supabase,
  signIn as supabaseSignIn,
  signUp as supabaseSignUp,
  signInWithProvider as supabaseSignInWithProvider,
  signOut as supabaseSignOut,
  resetPassword as supabaseResetPassword,
  updatePassword as supabaseUpdatePassword,
  updateUserMetadata as supabaseUpdateUserMetadata,
  getCurrentUser,
  getSession,
  getAccessToken,
  handleAuthError,
  type AuthContextValue,
  type AuthState,
} from '@/lib/supabase';
import { api } from '@/lib/api-client';
import type { User, Session } from '@/types/api';

// ========================= AUTH CONTEXT =========================

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

// ========================= AUTH PROVIDER =========================

interface AuthProviderProps {
  children: ReactNode;
}

export const AuthProvider = ({ children }: AuthProviderProps) => {
  const router = useRouter();
  const [state, setState] = useState<AuthState>({
    user: null,
    session: null,
    loading: true,
    error: null,
  });

  // Initialize auth state
  useEffect(() => {
    let mounted = true;

    const initializeAuth = async () => {
      try {
        const [user, session] = await Promise.all([getCurrentUser(), getSession()]);

        if (mounted) {
          setState({
            user,
            session,
            loading: false,
            error: null,
          });

          // Set API client token
          if (session?.access_token) {
            api.setAccessToken(session.access_token);
          }
        }
      } catch (error) {
        console.error('Auth initialization error:', error);
        if (mounted) {
          setState({
            user: null,
            session: null,
            loading: false,
            error: 'Failed to initialize authentication',
          });
        }
      }
    };

    initializeAuth();

    return () => {
      mounted = false;
    };
  }, []);

  // Listen for auth state changes
  useEffect(() => {
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(async (event, session) => {
      console.log('Auth state changed:', event, session?.user?.email);

      setState((prev) => ({
        ...prev,
        session: session as Session | null,
        user: session?.user as User | null,
        loading: false,
      }));

      // Update API client token
      const token = session?.access_token || null;
      api.setAccessToken(token);

      // Handle different auth events
      switch (event) {
        case 'SIGNED_IN':
          toast.success('Successfully signed in!');
          break;
        case 'SIGNED_OUT':
          toast.success('Successfully signed out!');
          router.push('/auth/signin');
          break;
        case 'TOKEN_REFRESHED':
          console.log('Token refreshed successfully');
          break;
        case 'USER_UPDATED':
          toast.success('Profile updated successfully!');
          break;
        case 'PASSWORD_RECOVERY':
          toast.success('Password reset email sent!');
          break;
      }
    });

    return () => subscription.unsubscribe();
  }, [router]);

  // ========================= AUTH METHODS =========================

  const signIn = async (email: string, password: string) => {
    setState((prev) => ({ ...prev, loading: true, error: null }));

    try {
      await supabaseSignIn(email, password);
      // State will be updated by the auth state change listener
    } catch (error: any) {
      const errorMessage = handleAuthError(error);
      setState((prev) => ({ ...prev, loading: false, error: errorMessage }));
      toast.error(errorMessage);
      throw error;
    }
  };

  const signUp = async (email: string, password: string, metadata?: Record<string, any>) => {
    setState((prev) => ({ ...prev, loading: true, error: null }));

    try {
      await supabaseSignUp(email, password, metadata);
      toast.success('Account created! Please check your email for verification.');
    } catch (error: any) {
      const errorMessage = handleAuthError(error);
      setState((prev) => ({ ...prev, loading: false, error: errorMessage }));
      toast.error(errorMessage);
      throw error;
    }
  };

  const signInWithProvider = async (provider: 'google' | 'github' | 'linkedin') => {
    setState((prev) => ({ ...prev, loading: true, error: null }));

    try {
      await supabaseSignInWithProvider(provider);
      // Redirect will happen automatically
    } catch (error: any) {
      const errorMessage = handleAuthError(error);
      setState((prev) => ({ ...prev, loading: false, error: errorMessage }));
      toast.error(errorMessage);
      throw error;
    }
  };

  const signOut = async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));

    try {
      await supabaseSignOut();
      // State will be updated by the auth state change listener
    } catch (error: any) {
      const errorMessage = handleAuthError(error);
      setState((prev) => ({ ...prev, loading: false, error: errorMessage }));
      toast.error(errorMessage);
      throw error;
    }
  };

  const resetPassword = async (email: string) => {
    try {
      await supabaseResetPassword(email);
      toast.success('Password reset email sent! Check your inbox.');
    } catch (error: any) {
      const errorMessage = handleAuthError(error);
      toast.error(errorMessage);
      throw error;
    }
  };

  const updatePassword = async (newPassword: string) => {
    try {
      await supabaseUpdatePassword(newPassword);
      toast.success('Password updated successfully!');
    } catch (error: any) {
      const errorMessage = handleAuthError(error);
      toast.error(errorMessage);
      throw error;
    }
  };

  const updateUserMetadata = async (metadata: Record<string, any>) => {
    try {
      await supabaseUpdateUserMetadata(metadata);
      // State will be updated by the auth state change listener
    } catch (error: any) {
      const errorMessage = handleAuthError(error);
      toast.error(errorMessage);
      throw error;
    }
  };

  const refreshSession = async () => {
    try {
      const { data: { session }, error } = await supabase.auth.refreshSession();
      if (error) throw error;

      setState((prev) => ({
        ...prev,
        session: session as Session | null,
        user: session?.user as User | null,
      }));

      // Update API client token
      api.setAccessToken(session?.access_token || null);
    } catch (error: any) {
      console.error('Session refresh error:', error);
      toast.error('Session expired. Please sign in again.');
      await signOut();
    }
  };

  // ========================= CONTEXT VALUE =========================

  const value: AuthContextValue = {
    ...state,
    signIn,
    signUp,
    signInWithProvider,
    signOut,
    resetPassword,
    updatePassword,
    updateUserMetadata,
    refreshSession,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

// ========================= UTILITY HOOKS =========================

/**
 * Hook to check if user is authenticated
 */
export const useIsAuthenticated = () => {
  const { user, session, loading } = useAuth();
  return {
    isAuthenticated: !loading && !!user && !!session,
    loading,
  };
};

/**
 * Hook to get user roles
 */
export const useUserRoles = () => {
  const { user } = useAuth();
  const roles = user?.app_metadata?.roles || [];

  return {
    roles,
    isAdmin: roles.includes('admin') || roles.includes('super_admin'),
    isRecruiter: roles.includes('recruiter') || roles.includes('admin') || roles.includes('super_admin'),
    hasRole: (role: string) => roles.includes(role),
  };
};

/**
 * Hook to require authentication
 */
export const useRequireAuth = (redirectTo = '/auth/signin') => {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) {
      router.push(redirectTo);
    }
  }, [user, loading, router, redirectTo]);

  return { user, loading };
};

/**
 * Hook to get access token for API calls
 */
export const useAccessToken = () => {
  const { session } = useAuth();
  return session?.access_token || null;
};