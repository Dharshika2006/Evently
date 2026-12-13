import { ArrowUpRight, Clock3, MapPin } from "lucide-react";
import acoustic from "../assets/events/acoustic.jpg";
import conference from "../assets/events/conference.jpg";
import crowd from "../assets/events/crowd.jpg";
import design from "../assets/events/design.jpg";
import entertainment from "../assets/events/entertainment.jpg";
import music from "../assets/events/music.jpg";
import nightRun from "../assets/events/night-run.jpg";
import sports from "../assets/events/sports.jpg";
import theatre from "../assets/events/theatre.jpg";

const categoryPhotos = { music, conference, entertainment, sports, theatre };
const eventPhotos = {
  "INDIE-LIVE": music,
  "TECH-SUMMIT": conference,
  "COMEDY-NIGHT": entertainment,
  "CITY-DERBY": sports,
  "STAGE-LIGHTS": theatre,
  "ACOUSTIC-LIVE": acoustic,
  "DESIGN-FORUM": design,
  "NIGHT-RUN": nightRun,
};
const currency = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 0 });
const dateFormat = new Intl.DateTimeFormat("en-IN", { dateStyle: "medium", timeStyle: "short" });
const monthFormat = new Intl.DateTimeFormat("en-IN", { month: "short" });
const timeFormat = new Intl.DateTimeFormat("en-IN", { timeStyle: "short" });

export const money = (value) => currency.format(Number(value));
export const dateLabel = (value) => dateFormat.format(new Date(value));

export function EventArtwork({ category, eventCode, small = false }) {
  const key = category.trim().toLowerCase();
  const categoryPhoto = Object.hasOwn(categoryPhotos, key) ? categoryPhotos[key] : crowd;
  const photo = Object.hasOwn(eventPhotos, eventCode) ? eventPhotos[eventCode] : categoryPhoto;
  return (
    <img className={small ? "event-photo event-photo-small" : "event-photo"}
      src={photo} alt="" loading="lazy" decoding="async" />
  );
}

export default function EventCard({ event, onBook, now, signedIn }) {
  const date = new Date(event.date_time);
  const started = date.getTime() <= now;
  const soldOut = event.seats_available === 0;
  return (
    <article className="surface event-card">
      <div className="event-photo-frame">
        <EventArtwork category={event.category} eventCode={event.event_code} />
      </div>
      <div className="event-content">
        <time className="event-date" dateTime={event.date_time}>
          <span className="sr-only">{dateLabel(event.date_time)}</span>
          <strong aria-hidden="true">{date.getDate()}</strong>
          <span aria-hidden="true">{monthFormat.format(date)} {date.getFullYear()}</span>
        </time>
        <div className="event-details">
          <p className="event-category">{event.category}</p>
          <h3>{event.name}</h3>
          <p aria-hidden="true"><Clock3 size={13} />{timeFormat.format(date)}</p>
          <p><MapPin size={13} aria-hidden="true" />{event.venue}</p>
          <p className={`availability${soldOut || started ? " unavailable" : ""}`}>
            {started ? "Event started" : soldOut ? "Sold out" : `${event.seats_available} seats left`}
          </p>
        </div>
      </div>
      <div className="event-footer">
        <strong>{money(event.ticket_price)}</strong>
        <button className="button primary" disabled={started || soldOut} onClick={() => onBook(event)}>
          {started ? "Unavailable" : soldOut ? "Sold out" : signedIn ? "Book tickets" : "Sign in to book"}
          {!started && !soldOut && <ArrowUpRight aria-hidden="true" size={14} />}
        </button>
      </div>
    </article>
  );
}
