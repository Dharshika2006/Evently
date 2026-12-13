import { LogOut, Ticket } from "lucide-react";
import { Link, NavLink } from "react-router-dom";

export function Brand() {
  return <span className="brand"><Ticket size={25} aria-hidden="true" />evently<span>.</span></span>;
}

export default function Navbar({ user, onSignOut, signingOut }) {
  return (
    <header className="site-header">
      <div className="shell header-inner">
        <Link to="/events" aria-label="Evently home"><Brand /></Link>
        <nav aria-label="Main navigation" className="main-nav">
          <NavLink to="/events">Explore events</NavLink>
          {user && <NavLink to="/bookings">My bookings</NavLink>}
          {user?.role === "admin" && <NavLink to="/admin">Admin</NavLink>}
        </nav>
        {user ? <div className="profile">
          <span className="avatar" aria-hidden="true">{user.name.trim().charAt(0).toUpperCase()}</span>
          <span className="profile-name">{user.name}</span>
          <button className="icon-button" onClick={onSignOut} disabled={signingOut} aria-label="Sign out" title="Sign out">
            <LogOut size={18} />
          </button>
        </div> : <div className="profile"><Link className="button primary" to="/auth">Sign in</Link></div>}
      </div>
    </header>
  );
}
