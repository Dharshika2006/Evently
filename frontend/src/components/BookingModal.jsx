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
  const [availability, setAvailability] = useState(null);
  const [availabilityError, setAvailabilityError] = useState("");
  const [busy, setBusy] = useState(false);
  const inFlight = useRef(false);
  const [error, setError] = useState("");
  const cents = Math.round(Number(event.ticket_price) * 100);
  const availabilityPath = `/events/${event.id}/booking-availability`;
  const maximum = Math.min(availability?.seats_available ?? 0, availability?.tickets_remaining ?? 0);
  const selectedQuantity = Math.min(quantity, maximum);

  useEffect(() => {
    const controller = new AbortController();
    api(availabilityPath, { signal: controller.signal })
      .then(setAvailability)
      .catch((failure) => {
        if (!controller.signal.aborted) setAvailabilityError(failure.message);
      });
    return () => controller.abort();
  }, [availabilityPath]);

  async function confirm() {
    if (inFlight.current || selectedQuantity < 1) return;
    inFlight.current = true;
    setBusy(true);
    setError("");
    try {
      await api(`/events/${event.id}/book`, { method: "POST", body: { tickets: selectedQuantity } });
      onBooked(event);
    } catch (failure) {
      setError(failure.message);
      try {
        const updated = await api(availabilityPath);
        setAvailability(updated);
        setQuantity(Math.max(1, Math.min(selectedQuantity, updated.seats_available, updated.tickets_remaining)));
      } catch {
        setAvailability(null);
        setAvailabilityError("Availability could not be refreshed. Close and reopen this dialog to try again.");
      }
    } finally {
      inFlight.current = false;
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
          <button className="icon-button" type="button" aria-label="Remove one ticket" disabled={busy || selectedQuantity <= 1}
            onClick={() => setQuantity(selectedQuantity - 1)}><Minus size={16} /></button>
          <output aria-live="polite">{selectedQuantity}</output>
          <button className="icon-button" type="button" aria-label="Add one ticket" disabled={busy || selectedQuantity >= maximum}
            onClick={() => setQuantity(selectedQuantity + 1)}><Plus size={16} /></button>
        </div>
      </div>
      {availability ? <>
        <p className="availability">{availability.seats_available} seats available</p>
        <p className="modal-description" role="status">
          Limit: {availability.ticket_limit} tickets per person per event.
          {availability.tickets_remaining === 0 && " You’ve reached your limit."}
        </p>
      </> : availabilityError
        ? <p className="error" role="alert">{availabilityError}</p>
        : <p className="modal-description" role="status">Checking availability…</p>}
      <div className="space-between total-row"><span>Total price</span><strong>{money(cents * selectedQuantity / 100)}</strong></div>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="button primary full-width" disabled={busy || selectedQuantity < 1} onClick={confirm}>
        {busy ? "Confirming…" : "Confirm booking"}
      </button>
    </Modal>
  );
}
