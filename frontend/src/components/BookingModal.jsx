import { useEffect, useRef, useState } from "react";
import { Minus, Plus, X } from "lucide-react";
import { api } from "../api";
import { dateLabel, money } from "./EventCard";

export function Modal({ title, onClose, busy, children }) {
  const dialog = useRef();
  useEffect(() => { dialog.current.showModal(); }, []);
  return (
    <dialog ref={dialog} className="modal" aria-labelledby="modal-title" onCancel={(event) => {
      event.preventDefault();
      if (!busy) onClose();
    }}>
      <header className="modal-heading">
        <h2 id="modal-title">{title}</h2>
        <button className="icon-button" aria-label="Close dialog" disabled={busy} onClick={onClose}><X size={20} /></button>
      </header>
      {children}
    </dialog>
  );
}

export default function BookingModal({ event, onClose, onBooked }) {
  const [quantity, setQuantity] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const cents = Math.round(Number(event.ticket_price) * 100);

  async function confirm() {
    setBusy(true);
    setError("");
    try {
      await api(`/events/${event.id}/book`, { method: "POST", body: { tickets: quantity } });
      onBooked(event);
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal title="Book your tickets" onClose={onClose} busy={busy}>
      <div className="modal-event">
        <strong>{event.name}</strong>
        <p>{event.venue} · {dateLabel(event.date_time)}</p>
        <p>{money(event.ticket_price)} per ticket</p>
      </div>
      <div className="space-between quantity-row">
        <span>Number of tickets</span>
        <div className="stepper">
          <button className="icon-button" type="button" aria-label="Remove one ticket" disabled={busy || quantity === 1}
            onClick={() => setQuantity(quantity - 1)}><Minus size={16} /></button>
          <output aria-live="polite">{quantity}</output>
          <button className="icon-button" type="button" aria-label="Add one ticket" disabled={busy || quantity >= event.seats_available}
            onClick={() => setQuantity(quantity + 1)}><Plus size={16} /></button>
        </div>
      </div>
      <p className="availability">{event.seats_available} seats available</p>
      <div className="space-between total-row"><span>Total price</span><strong>{money(cents * quantity / 100)}</strong></div>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="button primary full-width" disabled={busy} onClick={confirm}>
        {busy ? "Confirming…" : "Confirm booking"}
      </button>
    </Modal>
  );
}
