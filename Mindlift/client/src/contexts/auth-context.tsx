import { createContext, useContext, useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiRequest } from "@/lib/queryClient";
import type { User, LoginUser } from "@shared/schema";

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  isAdmin: boolean;
  login: (credentials: LoginUser) => Promise<User>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

// The admin is identified by a fixed email / username (also enforced server-side).
const ADMIN_EMAIL = "harshitvashisth76@gmail.com";
const ADMIN_USERNAME = "harshit72";

export function isAdminUser(user: User | null): boolean {
  if (!user) return false;
  return (
    user.email?.toLowerCase() === ADMIN_EMAIL ||
    user.username?.toLowerCase() === ADMIN_USERNAME
  );
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const queryClient = useQueryClient();

  // Check if user is already logged in (from localStorage)
  useEffect(() => {
    const savedUser = localStorage.getItem("currentUser");
    if (savedUser) {
      try {
        setUser(JSON.parse(savedUser));
      } catch (error) {
        localStorage.removeItem("currentUser");
      }
    }
  }, []);

  const login = async (credentials: LoginUser): Promise<User> => {
    const response = await apiRequest("POST", "/api/auth/login", credentials);
    const userData = await response.json();
    setUser(userData);
    localStorage.setItem("currentUser", JSON.stringify(userData));
    return userData;
  };

  const logout = async (): Promise<void> => {
    try {
      if (user) {
        await apiRequest("POST", "/api/auth/logout", { userId: user.id });
      }
    } catch (error) {
      console.error("Logout error:", error);
    } finally {
      setUser(null);
      localStorage.removeItem("currentUser");
      queryClient.clear();
    }
  };

  const value: AuthContextType = {
    user,
    isLoading: false,
    isAuthenticated: !!user,
    isAdmin: isAdminUser(user),
    login,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}