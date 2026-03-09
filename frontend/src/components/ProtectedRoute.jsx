// frontend/src/components/ProtectedRoute.jsx
import React from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute({ children }) {
  const { auth } = useAuth();

  // If not logged in, send to login
  if (!auth?.access) {
    return <Navigate to="/login" replace />;
  }

  return children;
}