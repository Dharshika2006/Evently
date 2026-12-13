import { useEffect, useRef, useState } from "react";
import { Navigate, Outlet, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import Auth from "./pages/Auth";
import Events from "./pages/Events";
import MyBookings from "./pages/MyBookings";
import Admin from "./pages/Admin";
import { api, readSession, writeSession } from "./api";

export default function App() {
  const [session, setSession] = useState(readSession);
  const [expired, setExpired] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [signOutError, setSignOutError] = useState("");
  const signingOutRef = useRef(false);

  function updateSession(value) {
    writeSession(value);
    setSession(value);
    setExpired(false);
    setSignOutError("");
  }

  async function signOut() {
    if (signingOutRef.current) return;
    signingOutRef.current = true;
    setSigningOut(true);
    setSignOutError("");
    try {
      await api("/auth/logout", { method: "POST" });
      updateSession(null);
    } catch {
      if (readSession()) setSignOutError("Could not sign out. Check your connection and try again.");
    } finally {
      signingOutRef.current = false;
      setSigningOut(false);
    }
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
      <Route element={
        <>
          <Navbar user={user} onSignOut={signOut} signingOut={signingOut} />
          {signOutError && <p className="shell error" role="alert">{signOutError}</p>}
          <Outlet key={user?.id ?? "guest"} />
        </>}>
        <Route path="/events" element={<Events signedIn={Boolean(user)} />} />
        <Route path="/bookings" element={user ? <MyBookings /> : <Navigate to="/auth" replace />} />
        <Route path="/admin" element={!user ? <Navigate to="/auth" replace />
          : user.role === "admin" ? <Admin /> : <Navigate to="/events" replace />} />
      </Route>
      <Route path="*" element={<Navigate to="/events" replace />} />
    </Routes>
  );
}
