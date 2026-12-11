import { CalendarDays, Drama, MapPin, Mic, Monitor, Music, Trophy } from "lucide-react";

const categoryIcons = { music: Music, conference: Monitor, entertainment: Mic, sports: Trophy, theatre: Drama };
const currency = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 0 });
const dateFormat = new Intl.DateTimeFormat("en-IN", { dateStyle: "medium", timeStyle: "short" });

export const money = (value) => currency.format(Number(value));
export const dateLabel = (value) => dateFormat.format(new Date(value));

export function EventArtwork({ category, small = false }) {
  const key = category.toLowerCase();
  const Icon = categoryIcons[key] || CalendarDays;
  return (
    <div className={`artwork art-${Object.hasOwn(categoryIcons, key) ? key : "default"}${small ? " art-small" : ""}`}>
      {!small && <span>{category}</span>}
      <Icon size={small ? 24 : 54} strokeWidth={1.4} aria-hidden="true" />
    </div>
  );
}

export default function EventCard({ event, onBook, now }) {
  const started = Date.parse(event.date_time) <= now;
  const soldOut = event.seats_available === 0;
  return (
    <article className="surface event-card">
      <EventArtwork category={event.category} />
      <div className="event-content">
        <h3>{event.name}</h3>
        <p><MapPin size={15} />{event.venue}</p>
        <p><CalendarDays size={15} />{dateLabel(event.date_time)}</p>
        <p className={`availability${soldOut || started ? " unavailable" : ""}`}>
          {started ? "Event started" : soldOut ? "Sold out" : `${event.seats_available} seats left`}
        </p>
        <div className="event-footer">
          <strong>{money(event.ticket_price)}</strong>
          <button className="button primary" disabled={started || soldOut} onClick={() => onBook(event)}>
            {started ? "Unavailable" : soldOut ? "Sold out" : "Book tickets"}
          </button>
        </div>
      </div>
    </article>
  );
}
