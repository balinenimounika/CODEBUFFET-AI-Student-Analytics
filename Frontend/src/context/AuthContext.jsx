import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import api from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [currentUser, setCurrentUser] = useState(() => {
    try {
      const stored = sessionStorage.getItem('codebuffet_user');
      return stored ? JSON.parse(stored) : null;
    } catch {
      return null;
    }
  });

  const [backendStatus, setBackendStatus] = useState('checking'); // 'connected' | 'offline' | 'checking'
  const [authLoading, setAuthLoading] = useState(false);
  const [isInitialChecking, setIsInitialChecking] = useState(true);

  // Validate session against backend on mount
  useEffect(() => {
    let isMounted = true;
    async function validateSession() {
      const token = sessionStorage.getItem('codebuffet_access_token');
      if (token) {
        try {
          const profile = await api.getMe();
          if (isMounted && profile?.email) {
            setCurrentUser(profile);
            sessionStorage.setItem('codebuffet_user', JSON.stringify(profile));
          }
        } catch {
          if (isMounted) {
            setCurrentUser(null);
            sessionStorage.removeItem('codebuffet_access_token');
            sessionStorage.removeItem('codebuffet_user');
          }
        }
      } else {
        if (isMounted) {
          setCurrentUser(null);
          sessionStorage.removeItem('codebuffet_user');
        }
      }
      if (isMounted) {
        setIsInitialChecking(false);
      }
    }
    validateSession();
    return () => { isMounted = false; };
  }, []);

  // Check backend health on initial load
  const checkBackend = useCallback(async () => {
    try {
      const health = await api.checkHealth();
      if (health?.status === 'healthy') {
        setBackendStatus('connected');
      } else {
        setBackendStatus('offline');
      }
    } catch {
      setBackendStatus('offline');
    }
  }, []);

  useEffect(() => {
    checkBackend();
  }, [checkBackend]);

  // Synchronize state with sessionStorage
  useEffect(() => {
    if (currentUser) {
      try {
        sessionStorage.setItem('codebuffet_user', JSON.stringify(currentUser));
      } catch {
        // Ignore quota errors
      }
    } else {
      sessionStorage.removeItem('codebuffet_user');
    }
  }, [currentUser]);

  /**
   * Secure Sign In with Backend API
   * Authenticates against FastAPI backend via PBKDF2 hash verification.
   */
  /**
   * Register with Backend API
   */
  const register = async (registrationData) => {
    setAuthLoading(true);
    try {
      const response = await api.register(registrationData);
      return response;
    } finally {
      setAuthLoading(false);
    }
  };

  const login = async (identifier, password, role) => {
    setAuthLoading(true);
    try {
      const response = await api.login(identifier, password, role);
      if (response?.user) {
        try {
          sessionStorage.setItem('codebuffet_user', JSON.stringify(response.user));
        } catch {}
        setCurrentUser(response.user);
        return { success: true, user: response.user };
      }
      throw new Error('Authentication response did not contain user record.');
    } catch (err) {
      throw err;
    } finally {
      setAuthLoading(false);
    }
  };

  /**
   * Quick Demo Login Helper
   * Allows evaluation switching across verified seed accounts:
   * 'admin' | 'mentor' | 'tpo' | 'student'
   */
  const loginWithDemo = async (roleKey) => {
    const demoUsers = {
      admin: {
        id: 1,
        email: 'admin@codebuffet.edu',
        roll_no: 'EMP-ADMIN-01',
        name: 'Dr. R. Kumar',
        full_name: 'Dr. R. Kumar',
        role: 'admin',
        roleLabel: 'Institution Admin',
        department: 'Institutional Planning & Academics',
      },
      mentor: {
        id: 2,
        email: 'rajesh.kumar@codebuffet.edu',
        roll_no: 'FAC-CSE-104',
        name: 'Prof. Rajesh Kumar',
        full_name: 'Prof. Rajesh Kumar',
        role: 'mentor',
        roleLabel: 'Faculty Mentor',
        department: 'Computer Science & Engineering',
      },
      tpo: {
        id: 3,
        email: 'vikram.tpo@codebuffet.edu',
        roll_no: 'TPO-OFFICER-02',
        name: 'Vikram Malhotra',
        full_name: 'Vikram Malhotra',
        role: 'tpo',
        roleLabel: 'Placement Director',
        department: 'Career & Corporate Relations',
      },
      student: {
        id: 4,
        email: '241fa04a16@gmail.com',
        roll_no: '241FA04A16',
        name: 'B.Sai Mahitha',
        full_name: 'B.Sai Mahitha',
        role: 'student',
        roleLabel: 'Student (B.Tech CSE)',
        department: 'Computer Science & Engineering',
      },
    };
    const credentials = {
      admin: { identifier: 'admin@codebuffet.edu', password: 'CodeBuffet@2026!', portalRole: 'admin' },
      mentor: { identifier: 'rajesh.kumar@codebuffet.edu', password: 'Mentor@2026!', portalRole: 'admin' },
      tpo: { identifier: 'vikram.tpo@codebuffet.edu', password: 'TPO@2026!', portalRole: 'admin' },
      student: { identifier: '241fa04a16@gmail.com', password: '241FA04A16', portalRole: 'student' },
    };
    const cred = credentials[roleKey] || credentials.admin;
    try {
      return await login(cred.identifier, cred.password, cred.portalRole);
    } catch (err) {
      console.error(`Authentication failed for ${roleKey}:`, err);
      throw err;
    }
  };

  /**
   * Secure Sign Out
   */
  const logout = async () => {
    try {
      await api.logout();
    } catch {
      // Ignore network errors
    } finally {
      setCurrentUser(null);
      sessionStorage.removeItem('codebuffet_access_token');
      sessionStorage.removeItem('codebuffet_user');
    }
  };

  return (
    <AuthContext.Provider
      value={{
        currentUser,
        setCurrentUser,
        isAuthenticated: !!currentUser,
        login,
        logout,
        loginWithDemo,
        register,
        authLoading,
        isInitialChecking,
        backendStatus,
        checkBackend,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
