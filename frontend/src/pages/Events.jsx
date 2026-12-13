import { useEffect, useState } from "react";
import { ArrowDown, CalendarDays, Search, Ticket } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import EventCard from "../components/EventCard";
import BookingModal from "../components/BookingModal";
import festival from "../assets/events/festival.jpg";

const emptyFilters = { term: "", category: "", days: "", price: "" };

function searchParams({ term, category, days, price }) {
  const params = new URLSearchParams();
  if (term.trim()) params.set("q", term.trim());
  if (category) params.set("category", category);
  if (days) {
    const end = new Date();
    end.setDate(end.getDate() + Number(days));
    end.setHours(23, 59, 59, 999);
    params.set("date_to", end.toISOString());
  }
  if (price) {
    const [min, max] = price.split("-");
    if (min) params.set("min_price", min);
    if (max) params.set("max_price", max);
  }
  return params;
}

export default function Events({ signedIn }) {
  const navigate = useNavigate();
  const [filters, setFilters] = useState(emptyFilters);
  const [categories, setCategories] = useState([]);
  const [events, setEvents] = useState([]);
  const [selected, setSelected] = useState(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);
  const [now, setNow] = useState(Date.now);

  useEffect(() => {
    const controller = new AbortController();
    api(signedIn ? "/events" : "/events/catalog", { signal: controller.signal })
      .then((items) => setCategories([...new Set(items.map((event) => event.category))].sort()))
      .catch((failure) => { if (failure.name !== "AbortError") setCategories([]); });
    return () => controller.abort();
  }, [refresh, signedIn]);

  useEffect(() => {
    const interval = setInterval(() => setNow(Date.now()), 15000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    const timer = setTimeout(async () => {
      try {
        const path = signedIn ? "/events/search" : "/events/catalog";
        const items = await api(`${path}?${searchParams(filters)}`, { signal: controller.signal });
        if (!controller.signal.aborted) setEvents(items);
      } catch (failure) {
        if (!controller.signal.aborted) setError(failure.message);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }, 180);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [filters, refresh, signedIn]);

  function changeFilter(event) {
    setFilters({ ...filters, [event.target.name]: event.target.value });
  }

  return (
    <main className="shell page">
      <section className="hero">
        <div className="hero-content">
          <h1>Find your next experience.</h1>
          <p>From live music to local theatre, discover what’s happening near you.</p>
          <a href="#upcoming" className="button hero-button">Explore events <ArrowDown size={15} /></a>
        </div>
        <div className="hero-media">
          <img className="hero-photo" src={festival} alt="" fetchPriority="high" />
          <span className="hero-stamp" aria-hidden="true"><Ticket size={21} /> Admit one</span>
        </div>
      </section>
      <div className="filters" role="search" aria-label="Filter events">
        <label className="search-field">
          <Search size={18} aria-hidden="true" />
          <input name="term" aria-label="Search events or venues" placeholder="Search events or venues…"
            value={filters.term} onChange={changeFilter} />
        </label>
        <select name="category" aria-label="Category" value={filters.category} onChange={changeFilter}>
          <option value="">Category</option>
          {categories.map((category) => <option key={category}>{category}</option>)}
        </select>
        <select name="days" aria-label="Date range" value={filters.days} onChange={changeFilter}>
          <option value="">Date range</option><option value="0">Today</option>
          <option value="7">Next 7 days</option><option value="30">Next 30 days</option>
        </select>
        <select name="price" aria-label="Price range" value={filters.price} onChange={changeFilter}>
          <option value="">Price range</option><option value="-499.99">Under ₹500</option>
          <option value="500-999.99">₹500–₹999.99</option><option value="1000-">₹1,000 and up</option>
        </select>
        <button className="text-button clear-filters" disabled={!Object.values(filters).some(Boolean)}
          onClick={() => setFilters(emptyFilters)}>Clear filters</button>
      </div>
      {notice && <p className="success" role="status">{notice}</p>}
      <section id="upcoming" aria-labelledby="upcoming-heading">
        <div className="space-between section-heading">
          <h2 id="upcoming-heading">Upcoming events</h2>
          {!loading && !error && <span aria-live="polite">{events.length} {events.length === 1 ? "event" : "events"} found</span>}
        </div>
        {loading ? <p className="surface empty-state" role="status">Loading events…</p>
          : error ? <div className="surface empty-state"><p className="error" role="alert">{error}</p>
            <button className="button secondary" onClick={() => setRefresh(refresh + 1)}>Try again</button></div>
          : events.length === 0 ? <div className="surface empty-state"><CalendarDays /><h3>No matching events</h3>
            <p>Try changing your filters or search terms.</p></div>
          : <div className="event-grid">{events.map((event) => (
            <EventCard key={event.id} event={event} now={now} signedIn={signedIn}
              onBook={signedIn ? setSelected : () => navigate("/auth")} />
          ))}</div>}
      </section>
      {selected && <BookingModal event={selected} onClose={() => {
        setSelected(null);
        setRefresh(refresh + 1);
      }} onBooked={(event) => {
        setSelected(null);
        setNotice(`Booking confirmed for ${event.name}.`);
        setRefresh(refresh + 1);
      }} />}
    </main>
  );
}
