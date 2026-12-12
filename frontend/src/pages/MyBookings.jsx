import { useEffect, useRef, useState } from "react";
import { Ticket } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { dateLabel, EventArtwork, money } from "../components/EventCard";
import { Modal } from "../components/BookingModal";

export default function MyBookings() {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  const [now, setNow] = useState(Date.now);
  const [selected, setSelected] = useState(null);
  const [busy, setBusy] = useState(false);
  const inFlight = useRef(false);
  const [actionError, setActionError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const interval = setInterval(() => setNow(Date.now()), 15000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    api("/bookings/me", { signal: controller.signal })
      .then(setBookings)
      .catch((failure) => { if (!controller.signal.aborted) setError(failure.message); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [refresh]);

  async function cancelBooking() {
    if (inFlight.current) return;
    inFlight.current = true;
    setBusy(true);
    setActionError("");
    try {
      await api(`/bookings/${selected.id}/cancel`, { method: "POST" });
      setSelected(null);
      setNotice("Booking cancelled. Your tickets were released.");
      setRefresh(refresh + 1);
    } catch (failure) {
      setActionError(failure.message);
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  }

  return (
    <main className="shell page bookings-page">
      <header className="page-heading">
        <h1>My bookings</h1>
        <p>Manage your upcoming experiences.</p>
      </header>
      {notice && <p className="success" role="status">{notice}</p>}
      {loading ? <p className="surface empty-state" role="status">Loading bookings…</p>
        : error ? <div className="surface empty-state"><p className="error" role="alert">{error}</p>
          <button className="button secondary" onClick={() => setRefresh(refresh + 1)}>Try again</button></div>
        : bookings.length === 0 ? <div className="surface empty-state">
          <Ticket /><h2>No bookings yet</h2><p>Find an event you’d like to attend.</p>
          <Link to="/events" className="button primary">Explore events</Link>
        </div>
        : <ul className="booking-list">{bookings.map(({ event, ...booking }) => (
          <li key={booking.id} className="surface booking-card">
            <EventArtwork category={event.category} eventCode={event.event_code} small />
            <div className="booking-details">
              <h2>{event.name}</h2>
              <p>{event.category} · {event.venue}</p>
              <p>{dateLabel(event.date_time)}</p>
              <p><strong>{money(booking.total_price)}</strong> · {booking.ticket_count} {booking.ticket_count === 1 ? "ticket" : "tickets"}</p>
              <p className="booking-timestamp">Booked {dateLabel(booking.booked_at)}</p>
            </div>
            <div className="booking-actions">
              <span className={`status ${booking.status}`}>{booking.status}</span>
              {booking.status === "confirmed" && Date.parse(event.date_time) > now && (
                <button className="button danger-outline" onClick={() => { setSelected({ ...booking, event }); setActionError(""); }}>
                  Cancel booking
                </button>
              )}
            </div>
          </li>
        ))}</ul>}
      {selected && <Modal title="Cancel booking?" busy={busy} onClose={() => setSelected(null)}>
        <p className="modal-description">Release your tickets for {selected.event.name}?</p>
        {actionError && <p className="error" role="alert">{actionError}</p>}
        <div className="dialog-actions">
          <button className="button secondary" disabled={busy} onClick={() => setSelected(null)}>Keep booking</button>
          <button className="button danger" disabled={busy} onClick={cancelBooking}>{busy ? "Cancelling…" : "Cancel booking"}</button>
        </div>
      </Modal>}
    </main>
  );
}
