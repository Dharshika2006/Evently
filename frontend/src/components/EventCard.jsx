import { CalendarDays, MapPin } from "lucide-react";
import conference from "../assets/events/conference.jpg";
import crowd from "../assets/events/crowd.jpg";
import entertainment from "../assets/events/entertainment.jpg";
import music from "../assets/events/music.jpg";
import sports from "../assets/events/sports.jpg";
import theatre from "../assets/events/theatre.jpg";

const categoryPhotos = { music, conference, entertainment, sports, theatre };
const currency = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 0 });
const dateFormat = new Intl.DateTimeFormat("en-IN", { dateStyle: "medium", timeStyle: "short" });

export const money = (value) => currency.format(Number(value));
export const dateLabel = (value) => dateFormat.format(new Date(value));

export function EventArtwork({ category, small = false }) {
  const key = category.trim().toLowerCase();
  const photo = Object.hasOwn(categoryPhotos, key) ? categoryPhotos[key] : crowd;
  return (
    <img className={small ? "event-photo event-photo-small" : "event-photo"}
      src={photo} alt="" loading="lazy" decoding="async" />
  );
}

export default function EventCard({ event, onBook, now }) {
  const started = Date.parse(event.date_time) <= now;
  const soldOut = event.seats_available === 0;
  return (
    <article className="surface event-card">
      <EventArtwork category={event.category} />
      <div className="event-content">
        <p className="event-category">{event.category}</p>
        <h3>{event.name}</h3>
        <p><CalendarDays size={15} />{dateLabel(event.date_time)}</p>
        <p><MapPin size={15} />{event.venue}</p>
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
