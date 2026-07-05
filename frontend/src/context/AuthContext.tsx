import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';

interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  role: 'super_admin' | 'org_admin' | 'analyst' | 'viewer';
  org_id: number;
}

interface OrganizationDetails {
  id: number;
  name: string;
  domain?: string;
  branding_config?: {
    primaryColor?: string;
    logoUrl?: string;
    themeMode?: string;
  };
}

interface AuthContextType {
  token: string | null;
  user: UserProfile | null;
  org: OrganizationDetails | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (token: string) => Promise<void>;
  logout: () => void;
  refreshOrgDetails: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

// Self-contained, robust base64 JWT payload decoder
const decodeJwt = (token: string): any => {
  try {
    const base64Url = token.split('.')[1];
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    const jsonPayload = decodeURIComponent(
      window
        .atob(base64)
        .split('')
        .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
        .join('')
    );
    return JSON.parse(jsonPayload);
  } catch (e) {
    console.error('Failed decoding JWT token string:', e);
    return null;
  }
};

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(localStorage.getItem('insight_os_token'));
  const [user, setUser] = useState<UserProfile | null>(null);
  const [org, setOrg] = useState<OrganizationDetails | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

  const logout = () => {
    localStorage.removeItem('insight_os_token');
    setToken(null);
    setUser(null);
    setOrg(null);
    delete axios.defaults.headers.common['Authorization'];
    setIsLoading(false);
  };

  const loadDetails = async (authToken: string) => {
    try {
      axios.defaults.headers.common['Authorization'] = `Bearer ${authToken}`;
      
      // Fetch user profile
      const userRes = await axios.get(`${API_URL}/auth/profile`);
      setUser(userRes.data);

      // Fetch organization details
      const orgRes = await axios.get(`${API_URL}/organizations/current`);
      setOrg(orgRes.data);
    } catch (err) {
      console.error('Error fetching user profile/org details, logging out:', err);
      logout();
    } finally {
      setIsLoading(false);
    }
  };

  const login = async (newToken: string) => {
    setIsLoading(true);
    localStorage.setItem('insight_os_token', newToken);
    setToken(newToken);
    await loadDetails(newToken);
  };

  const refreshOrgDetails = async () => {
    if (!token) return;
    try {
      const orgRes = await axios.get(`${API_URL}/organizations/current`);
      setOrg(orgRes.data);
    } catch (err) {
      console.error('Error refreshing org details:', err);
    }
  };

  useEffect(() => {
    if (token) {
      loadDetails(token);
    } else {
      setIsLoading(false);
    }
  }, [token]);

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        org,
        isAuthenticated: !!token && !!user,
        isLoading,
        login,
        logout,
        refreshOrgDetails,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within an AuthProvider');
  return context;
};
