import { useState, useEffect, createContext, useContext } from 'react';

const AuthContext = createContext(null);

export const useAuth = () => useContext(AuthContext);

// Get a safe API base URL - handles undefined, "undefined" string, and empty values
const getApiBaseUrl = () => {
  const envUrl = process.env.REACT_APP_BACKEND_URL;
  // Return empty string (relative URL) if env var is missing, undefined, or "undefined" string
  if (!envUrl || envUrl === 'undefined' || envUrl === 'null') {
    return '';
  }
  // Remove trailing slash if present
  return envUrl.replace(/\/$/, '');
};

export const AuthProvider = ({ children }) => {
  const [token, setToken] = useState(() => localStorage.getItem('adminToken'));
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [loading, setLoading] = useState(true);

  const API = getApiBaseUrl();

  useEffect(() => {
    const verifyToken = async () => {
      if (!token) {
        setLoading(false);
        return;
      }

      try {
        const response = await fetch(`${API}/api/admin/me`, {
          headers: { Authorization: `Bearer ${token}` }
        });

        if (response.ok) {
          setIsAuthenticated(true);
        } else {
          logout();
        }
      } catch (error) {
        logout();
      } finally {
        setLoading(false);
      }
    };

    verifyToken();
  }, [token, API]);

  const login = async (username, password) => {
    try {
      const loginUrl = `${API}/api/admin/login`;
      
      const response = await fetch(loginUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Login failed');
      }

      const data = await response.json();
      localStorage.setItem('adminToken', data.access_token);
      setToken(data.access_token);
      setIsAuthenticated(true);
      return data;
    } catch (error) {
      // Provide more helpful error messages for network issues
      if (error.name === 'TypeError') {
        if (error.message === 'Load failed' || error.message.includes('pattern')) {
          throw new Error('Connection error: Unable to reach the server. Please try refreshing the page.');
        }
        if (error.message === 'Failed to fetch') {
          throw new Error('Connection failed: Unable to reach the server. Please try again.');
        }
      }
      throw error;
    }
  };

  const logout = () => {
    localStorage.removeItem('adminToken');
    setToken(null);
    setIsAuthenticated(false);
  };

  return (
    <AuthContext.Provider value={{ token, isAuthenticated, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export default AuthContext;
