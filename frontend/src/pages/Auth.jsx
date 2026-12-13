import { useRef, useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Brand } from "../components/Navbar";

export default function Auth({ onSignIn, expired }) {
  const [mode, setMode] = useState("user");
  const register = mode === "register";
  const admin = mode === "admin";
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  const inFlight = useRef(false);
  const [error, setError] = useState("");

  function switchMode(nextMode) {
    setMode(nextMode);
    setError("");
    setVisible(false);
  }

  async function submit(event) {
    event.preventDefault();
    const { name, email, password } = Object.fromEntries(new FormData(event.currentTarget));
    if (inFlight.current) return;
    inFlight.current = true;
    setBusy(true);
    setError("");
    try {
      if (register) {
        await api("/auth/register", { method: "POST", body: { name, email, password } });
        setMode("user");
      }
      const session = await api("/auth/login", { method: "POST", body: { email, password } });
      if (admin && session.user.role !== "admin") {
        setError("Use an administrator account here, or switch to user sign-in.");
        return;
      }
      onSignIn(session);
    } catch (failure) {
      setError(failure.message);
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  }

  return (
    <main className="auth-layout">
      <Link to="/events" aria-label="Back to events"><Brand /></Link>
      <section className="surface auth-card">
        <div className="auth-intro">
          <h1>{admin ? "Admin sign-in" : register ? "Create your account" : "Welcome back"}</h1>
          <p>{admin ? "Use your administrator account to manage events."
            : register ? "Find your next experience with Evently." : "Sign in to discover your next event."}</p>
        </div>
        {expired && <p className="notice" role="status">Your session expired. Sign in again to continue.</p>}
        <form key={mode} onSubmit={submit} className="form-stack">
          {register && <label>Name<input name="name" autoComplete="name" required maxLength={100} /></label>}
          <label>Email address<input name="email" type="email" autoComplete="email" placeholder="you@example.com" required /></label>
          <div>
            <label htmlFor="password">Password</label>
            <div className="password-field">
              <input id="password" name="password" type={visible ? "text" : "password"}
                autoComplete={register ? "new-password" : "current-password"} required
                minLength={register ? 8 : undefined} maxLength={128} />
              <button type="button" className="icon-button" aria-label={visible ? "Hide password" : "Show password"}
                onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={17} /> : <Eye size={17} />}</button>
            </div>
          </div>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="button primary" disabled={busy}>
            {busy ? "Please wait…" : admin ? "Sign in as admin" : register ? "Create account" : "Sign in"}
          </button>
        </form>
        {admin ? <p className="auth-switch">
          <button className="text-button" disabled={busy} onClick={() => switchMode("user")}>Back to user sign-in</button>
        </p> : <>
          <p className="auth-switch">
            {register ? "Already have an account? " : "New here? "}
            <button className="text-button" disabled={busy} onClick={() => switchMode(register ? "user" : "register")}>
              {register ? "Sign in" : "Create an account"}
            </button>
          </p>
          {!register && <p className="auth-switch">
            <button className="text-button" disabled={busy} onClick={() => switchMode("admin")}>Admin sign-in</button>
          </p>}
        </>}
      </section>
    </main>
  );
}
