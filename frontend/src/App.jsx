import { useEffect, useState } from "react";
import { Navigate, Outlet, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import Auth from "./pages/Auth";
import Events from "./pages/Events";
import MyBookings from "./pages/MyBookings";
import Admin from "./pages/Admin";
import { readSession, writeSession } from "./api";

export default function App() {
  const [session, setSession] = useState(readSession);
  const [expired, setExpired] = useState(false);

  function updateSession(value) {
    writeSession(value);
    setSession(value);
    setExpired(false);
  }

  useEffect(() => {
    function expireSession() {
      setSession(null);
      setExpired(true);
    }
    window.addEventListener("evently-session-expired", expireSession);
    return () => window.removeEventListener("evently-session-expired", expireSession);
  }, []);

  const user = session?.user;
  const home = user?.role === "admin" ? "/admin" : "/events";
  return (
    <Routes>
      <Route path="/auth" element={user
        ? <Navigate to={home} replace />
        : <Auth onSignIn={updateSession} expired={expired} />} />
      <Route element={user
        ? <><Navbar user={user} onSignOut={() => updateSession(null)} /><Outlet /></>
        : <Navigate to="/auth" replace />}>
        <Route path="/events" element={<Events />} />
        <Route path="/bookings" element={<MyBookings />} />
        <Route path="/admin" element={user?.role === "admin" ? <Admin /> : <Navigate to="/events" replace />} />
      </Route>
      <Route path="*" element={<Navigate to={user ? home : "/auth"} replace />} />
    </Routes>
  );
}
