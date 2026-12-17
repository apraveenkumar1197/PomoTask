import { router } from 'expo-router';
import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { AppState } from 'react-native';
import { setLogoutHandler } from '../api/apiClient';
import LocalStorage from '../providers/LocalStorage';
import MyDayWidget, { refreshMyDayWidget } from '../providers/MyDayWidget';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  const logout = useCallback(async () => {
    LocalStorage.remove('accessToken');
    LocalStorage.remove('refreshToken');
    await MyDayWidget?.clearSession();
    setIsAuthenticated(false);
    router.replace('/login');
  }, []);


  useEffect(() => {
    const checkAuth = async () => {
      try {
        const legacy = LocalStorage.accessToken();
        if (!MyDayWidget) {
          setIsAuthenticated(Boolean(legacy));
          return;
        }
        const saved = await MyDayWidget.accessToken();
        if (!saved && legacy) {
          await MyDayWidget.startSession(legacy, null);
        }
        if (legacy) LocalStorage.remove('accessToken');
        setIsAuthenticated(Boolean(saved || legacy));
        if (saved) refreshMyDayWidget();
      } catch {
        setIsAuthenticated(false);
      } finally {
        setIsLoading(false);
      }
    };
    checkAuth();
  }, []);

  useEffect(() => {
    setLogoutHandler(logout);
    return () => setLogoutHandler(null);
  }, [logout]);

  useEffect(() => {
    if (!MyDayWidget || !isAuthenticated) return;
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') refreshMyDayWidget();
    });
    return () => subscription.remove();
  }, [isAuthenticated]);

  const login = async (token, refreshToken = null) => {
    if (MyDayWidget) {
      await MyDayWidget.startSession(token, refreshToken);
      LocalStorage.remove('accessToken');
    } else {
      LocalStorage.accessToken(token);
    }
    setIsAuthenticated(true);
    router.replace('/(tabs)');
  };

  return (
    <AuthContext.Provider value={{ isAuthenticated, isLoading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);

