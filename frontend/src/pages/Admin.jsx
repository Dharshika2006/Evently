import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, CalendarDays, Layers, Pencil, Plus, Ticket, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Modal } from "../components/BookingModal";
import { dateLabel, money } from "../components/EventCard";

function localDateTime(value) {
  if (!value) return "";
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export default function Admin() {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  const [action, setAction] = useState(null);
  const [busy, setBusy] = useState(false);
  const inFlight = useRef(false);
  const [actionError, setActionError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    api("/events?include_past=true", { signal: controller.signal })
      .then(setEvents)
      .catch((failure) => { if (!controller.signal.aborted) setError(failure.message); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [refresh]);

  function open(kind, event = null) {
    setAction({ kind, event });
    setActionError("");
  }

  async function submit(event) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    const path = action.event ? `/events/${action.event.id}` : "/events";
    if (inFlight.current) return;
    inFlight.current = true;
    setBusy(true);
    setActionError("");
    try {
      switch (action.kind) {
        case "delete":
          await api(path, { method: "DELETE" });
          setNotice("Event deleted.");
          break;
        case "seats":
          await api(path + "/add-seats", { method: "POST", body: { seats: Number(data.seats) } });
          setNotice("Seats added.");
          break;
        default:
          await api(path, {
            method: action.kind === "create" ? "POST" : "PUT",
            body: {
              ...data, date_time: new Date(data.date_time).toISOString(),
              seats_available: Number(data.seats_available),
            },
          });
          setNotice(action.kind === "create" ? "Event created." : "Event updated.");
      }
      setAction(null);
      setRefresh(refresh + 1);
    } catch (failure) {
      setActionError(failure.message);
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  }

  const categories = [...new Set(events.map((event) => event.category))].sort();
  const summary = [
    ["Total events", events.length, CalendarDays],
    ["Seats available", events.reduce((total, event) => total + event.seats_available, 0), Ticket],
    ["Categories", categories.length, Layers],
  ];
  const title = { create: "Add event", edit: "Edit event", seats: "Add seats", delete: "Delete event?" };
  const selected = action?.event;

  return (
    <main className="admin-layout">
      <aside className="admin-sidebar" aria-label="Admin navigation">
        <p>Admin panel</p>
        <Link to="/admin" className="selected" aria-current="page"><CalendarDays size={17} /> Events</Link>
        <Link to="/events"><ArrowUpRight size={17} /> View site</Link>
      </aside>
      <div className="admin-content">
        <header className="page-heading space-between">
          <div><h1>Manage events</h1><p>View and update your event listings.</p></div>
          <button className="button primary" onClick={() => open("create")}><Plus size={17} /> Add event</button>
        </header>
        <dl className="admin-summary">{summary.map(([label, value, Icon]) => (
          <div className="surface summary-card" key={label}>
            <dt>{label}</dt><dd>{loading || error ? "—" : value}</dd><Icon size={20} aria-hidden="true" />
          </div>
        ))}</dl>
        {notice && <p className="success" role="status">{notice}</p>}
        {loading ? <p className="surface empty-state" role="status">Loading events…</p>
          : error ? <div className="surface empty-state"><p className="error" role="alert">{error}</p>
            <button className="button secondary" onClick={() => setRefresh(refresh + 1)}>Try again</button></div>
          : events.length === 0 ? <div className="surface empty-state"><CalendarDays /><h2>No events yet</h2>
            <button className="button secondary" onClick={() => open("create")}>Add an event</button></div>
          : <div className="surface admin-table-wrap" role="region" aria-label="Event listings" tabIndex={0}>
            <table>
              <thead><tr>{["Code", "Event name", "Category", "Venue", "Date", "Price", "Seats", "Actions"].map((item) =>
                <th key={item} scope="col">{item}</th>)}</tr></thead>
              <tbody>{events.map((event) => <tr key={event.id}>
                <td>{event.event_code}</td><th scope="row">{event.name}</th><td>{event.category}</td>
                <td>{event.venue}</td><td>{dateLabel(event.date_time)}</td><td>{money(event.ticket_price)}</td>
                <td>{event.seats_available}</td>
                <td><div className="table-actions">
                  <button className="icon-button" aria-label={`Edit ${event.name}`} title="Edit event" onClick={() => open("edit", event)}><Pencil size={16} /></button>
                  <button className="icon-button" aria-label={`Add seats to ${event.name}`} title="Add seats" onClick={() => open("seats", event)}><Plus size={18} /></button>
                  <button className="icon-button red" aria-label={`Delete ${event.name}`} title="Delete event" onClick={() => open("delete", event)}><Trash2 size={16} /></button>
                </div></td>
              </tr>)}</tbody>
            </table>
          </div>}
      </div>
      {action && <Modal title={title[action.kind]} busy={busy} onClose={() => setAction(null)}>
        <form className="form-stack" onSubmit={submit}>
          {action.kind === "delete" ? <p className="modal-description">Delete {selected.name}?</p>
            : action.kind === "seats" ? <>
              <p className="modal-description">{selected.name} · {selected.seats_available} seats available</p>
              <label>Additional seats<input name="seats" required type="number" min="1" max="2147483647" step="1" /></label>
            </> : <>
              <div className="form-columns">
                <label>Event code<input name="event_code" required maxLength={32} defaultValue={selected?.event_code} /></label>
                <label>Category<input name="category" list="admin-categories" required maxLength={60} defaultValue={selected?.category} /></label>
              </div>
              <datalist id="admin-categories">{categories.map((category) => <option key={category} value={category} />)}</datalist>
              <label>Event name<input name="name" required maxLength={140} defaultValue={selected?.name} /></label>
              <label>Venue<input name="venue" required maxLength={180} defaultValue={selected?.venue} /></label>
              <label>Date and time<input name="date_time" type="datetime-local" required defaultValue={localDateTime(selected?.date_time)} /></label>
              <div className="form-columns">
                <label>Ticket price (₹)<input name="ticket_price" required type="number" min="0" max="99999999.99" step="0.01" defaultValue={selected?.ticket_price} /></label>
                <label>Available seats<input name="seats_available" required type="number" min="0" max="2147483647" step="1" defaultValue={selected?.seats_available} /></label>
              </div>
            </>}
          {actionError && <p className="error" role="alert">{actionError}</p>}
          <div className="dialog-actions">
            <button type="button" className="button secondary" disabled={busy} onClick={() => setAction(null)}>Cancel</button>
            <button className={`button ${action.kind === "delete" ? "danger" : "primary"}`} disabled={busy}>
              {busy ? "Working…" : action.kind === "delete" ? "Delete event" : action.kind === "edit" ? "Save changes" : title[action.kind]}
            </button>
          </div>
        </form>
      </Modal>}
    </main>
  );
}
