const { useEffect, useRef, useState } = React;
const money = (paise) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: paise % 100 ? 2 : 0,
  }).format(paise / 100);
const ticketCount = (count) => count + (count === 1 ? " ticket" : " tickets");
const when = (value) =>
  new Date(value).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
const localTime = (value) => {
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
};
async function api(path, token, method = "GET", data, signal) {
  const headers = token ? { Authorization: "Bearer " + token } : {};
  if (data) headers["Content-Type"] = "application/json";
  const res = await fetch("/api" + path, {
    method,
    headers,
    body: JSON.stringify(data),
    signal,
  });
  const body = res.status === 204 ? null : await res.json();
  if (!res.ok) {
    const detail = body?.detail;
    const error = new Error(
      Array.isArray(detail)
        ? detail.map((e) => e.loc.slice(1).join(" ") + " — " + e.msg).join(". ")
        : detail || "Request failed",
    );
    error.status = res.status;
    throw error;
  }
  return body;
}
function Field({ label, ...props }) {
  return (
    <label>
      {label}
      <input {...props} />
    </label>
  );
}
function Brand() {
  return (
    <div className="brand flex items-center gap-2">
      <i aria-hidden="true">◒</i>Doorlist
    </div>
  );
}
function Poster({ event }) {
  const kinds = {
    concert: "wave",
    conference: "gridart",
    theatre: "orbit",
    sports: "track",
  };
  return (
    <div
      className={"poster " + (kinds[event.category.toLowerCase()] || "gridart")}
    >
      <span className="poster-code">{event.code}</span>
      <div className="art" aria-hidden="true">
        {Array.from({ length: 13 }, (_, i) => (
          <i key={i} style={{ "--i": i }} />
        ))}
      </div>
      <span className="poster-type">{event.category}</span>
    </div>
  );
}
function Auth({ enter }) {
  const [register, setRegister] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const data = Object.fromEntries(new FormData(e.currentTarget));
    try {
      if (register) await api("/auth/register", null, "POST", data);
      enter(await api("/auth/login", null, "POST", data));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="auth-wrap">
      <Brand />
      <main className="auth">
        <Poster event={{ category: "Concert", code: "DOORLIST / ADMIT ONE" }} />
        <form onSubmit={submit}>
          <h1>{register ? "Create your account" : "Welcome back"}</h1>
          {register && (
            <p className="muted">
              Use at least 8 characters for your password.
            </p>
          )}
          <Field
            label="Email"
            name="email"
            type="email"
            required
            autoComplete="email"
          />
          <Field
            label="Password"
            name="password"
            type="password"
            minLength="8"
            required
            autoComplete={register ? "new-password" : "current-password"}
          />
          {error && <p role="alert">{error}</p>}
          <button className="primary" disabled={busy}>
            {register ? "Register" : "Sign in"}
          </button>
          <button
            type="button"
            className="link"
            onClick={() => {
              setRegister(!register);
              setError("");
            }}
          >
            {register ? "Back to sign in" : "Create account"}
          </button>
        </form>
      </main>
    </div>
  );
}
function Filters({ apply }) {
  const [fields, setFields] = useState({});
  function input(name) {
    return {
      name,
      value: fields[name] || "",
      onChange: (event) => {
        const value = event.target.value;
        setFields((previous) => ({ ...previous, [name]: value }));
      },
    };
  }
  function submit(e) {
    e.preventDefault();
    const params = new URLSearchParams();
    for (const [key, val] of new FormData(e.currentTarget)) {
      if (!val) continue;
      let value = val;
      if (key.startsWith("date_"))
        value = new Date(
          val + (key === "date_to" ? "T23:59:59.999" : "T00:00:00"),
        ).toISOString();
      if (key.endsWith("_price")) value = Math.round(Number(val) * 100);
      params.set(key, value);
    }
    apply(params.toString());
  }
  return (
    <form className="filters" onSubmit={submit}>
      <div className="searchrow">
        <Field
          label="Event name"
          {...input("name")}
          placeholder="Search by event name"
        />
        <Field label="Venue" {...input("venue")} placeholder="Any venue" />
        <Field
          label="Category"
          {...input("category")}
          list="categories"
          placeholder="All categories"
        />
        <datalist id="categories">
          {["Concert", "Conference", "Sports", "Theatre"].map((c) => (
            <option key={c}>{c}</option>
          ))}
        </datalist>
        <button className="secondary">Search</button>
      </div>
      <details>
        <summary>Date and price filters</summary>
        <div className="range">
          <Field type="date" label="From date" {...input("date_from")} />
          <Field type="date" label="Through date" {...input("date_to")} />
          <Field
            type="number"
            min="0"
            step=".01"
            label="Min price (₹)"
            {...input("min_price")}
          />
          <Field
            type="number"
            min="0"
            step=".01"
            label="Max price (₹)"
            {...input("max_price")}
          />
          <button
            type="button"
            onClick={() => {
              setFields({});
              apply("");
            }}
          >
            Reset filters
          </button>
        </div>
      </details>
    </form>
  );
}
function EventCard({ event, manage, opened, clock }) {
  const unavailable = event.seats === 0 || Date.parse(event.starts_at) <= clock;
  return (
    <article className="card">
      <Poster event={event} />
      <section>
        <small>{when(event.starts_at)}</small>
        <h2>{event.name}</h2>
        <p className="muted">{event.venue}</p>
        <div className="price">
          <b>{money(event.price_paise)}</b>
          <span>{event.seats ? event.seats + " seats left" : "Sold out"}</span>
        </div>
        <button
          className="primary"
          disabled={unavailable}
          onClick={() => opened("book", event)}
        >
          Book tickets
        </button>
        {manage && (
          <div className="actions">
            {[
              ["edit", "Edit"],
              ["seats", "Add seats"],
              ["delete", "Delete"],
            ].map(([type, text]) => (
              <button key={type} onClick={() => opened(type, event)}>
                {text}
              </button>
            ))}
          </div>
        )}
      </section>
    </article>
  );
}
function Modal({ action, close, perform }) {
  const { type, item } = action;
  const dialog = useRef(null);
  const [qty, setQty] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    dialog.current.showModal();
  }, []);
  const edit = type === "edit" || type === "new";
  const titles = {
    edit: "Edit event",
    new: "Add event",
    book: "Book tickets",
    seats: "Add seats",
    delete: "Delete event",
    cancel: "Cancel booking",
  };
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const f = Object.fromEntries(new FormData(e.currentTarget));
    try {
      if (edit) {
        f.price_paise = Math.round(Number(f.price) * 100);
        delete f.price;
        f.starts_at = new Date(f.starts_at).toISOString();
        if (type === "new") f.seats = Number(f.seats);
        await perform(
          "/events" + (type === "new" ? "" : "/" + item.id),
          type === "new" ? "POST" : "PUT",
          f,
        );
      } else if (type === "cancel")
        await perform("/bookings/" + item.id + "/cancel", "POST");
      else if (type === "delete") await perform("/events/" + item.id, "DELETE");
      else
        await perform(
          "/events/" + item.id + (type === "book" ? "/book" : "/add-seats"),
          "POST",
          type === "book" ? { tickets: Number(qty) } : { seats: Number(qty) },
        );
      close();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }
  return (
    <dialog
      ref={dialog}
      aria-labelledby="dialog-title"
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <form onSubmit={submit}>
        <h2 id="dialog-title">{titles[type]}</h2>
        {!edit && <p>{item.name}</p>}
        {edit && (
          <>
            <Field
              label="Event code"
              name="code"
              defaultValue={item.code}
              required
            />
            <Field label="Name" name="name" defaultValue={item.name} required />
            <Field
              label="Venue"
              name="venue"
              defaultValue={item.venue}
              required
            />
            <Field
              label="Category"
              name="category"
              defaultValue={item.category}
              required
            />
            <Field
              label="Starts at (local time)"
              name="starts_at"
              type="datetime-local"
              defaultValue={item.starts_at && localTime(item.starts_at)}
              required
            />
            <Field
              label="Ticket price (₹)"
              name="price"
              type="number"
              min="0"
              step=".01"
              defaultValue={
                item.price_paise != null ? item.price_paise / 100 : ""
              }
              required
            />
            {type === "new" && (
              <Field
                label="Available seats"
                name="seats"
                type="number"
                min="0"
                required
              />
            )}
          </>
        )}
        {["book", "seats"].includes(type) && (
          <Field
            label={type === "book" ? "Tickets" : "Seats to add"}
            type="number"
            min="1"
            max={type === "book" ? item.seats : 1000000}
            value={qty}
            onChange={(e) => setQty(e.target.value)}
            required
          />
        )}
        {type === "book" && (
          <p className="price">
            Total <b>{money(item.price_paise * Number(qty))}</b>
          </p>
        )}
        {type === "cancel" && (
          <p>This returns {ticketCount(item.tickets)} to the event.</p>
        )}
        {error && <p role="alert">{error}</p>}
        <div className="actions">
          <button type="button" disabled={busy} onClick={close}>
            Close
          </button>
          <button className="primary" disabled={busy}>
            {{
              book: "Confirm booking",
              cancel: "Confirm cancellation",
              delete: "Confirm deletion",
            }[type] || "Save"}
          </button>
        </div>
      </form>
    </dialog>
  );
}
function Dashboard({ session, exit }) {
  const [page, setPage] = useState("events"),
    [filters, apply] = useState("");
  const [items, setItems] = useState(null),
    [revision, reload] = useState(0);
  const [action, setAction] = useState(null),
    [error, setError] = useState(""),
    [notice, setNotice] = useState("");
  const [clock, tick] = useState(Date.now);
  useEffect(() => {
    const timer = setInterval(() => tick(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    setItems(null);
    setError("");
    api(
      page === "events" ? "/events/search?" + filters : "/bookings/me",
      session.token,
      "GET",
      undefined,
      controller.signal,
    )
      .then(setItems)
      .catch((err) => {
        if (err.name === "AbortError") return;
        if (err.status === 401) exit();
        else setError(err.message);
      });
    return () => controller.abort();
  }, [page, filters, revision, session.token]);
  const manage = session.role === "admin";
  const open = (type, item = {}) => {
    setNotice("");
    setAction({ type, item });
  };
  function nav(target) {
    if (target === page) return;
    setItems(null);
    setPage(target);
    setNotice("");
  }
  async function perform(path, method, data) {
    try {
      await api(path, session.token, method, data);
    } catch (err) {
      if (err.status === 401) exit();
      throw err;
    }
    setNotice(
      {
        book: "Booking confirmed.",
        cancel: "Booking cancelled.",
        delete: "Event deleted.",
        seats: "Seats added.",
        edit: "Event updated.",
        new: "Event added.",
      }[action.type],
    );
    reload((v) => v + 1);
  }
  return (
    <>
      <header>
        <div className="shell top">
          <Brand />
          <nav aria-label="Main navigation">
            {[
              ["events", "Discover"],
              ["bookings", "My bookings"],
            ].map(([id, text]) => (
              <button
                className={page === id ? "active" : ""}
                key={id}
                onClick={() => nav(id)}
              >
                {text}
              </button>
            ))}
          </nav>
          <button className="signout" onClick={exit}>
            Sign out
          </button>
        </div>
      </header>
      <main className="shell main">
        <div className="titleline">
          <div>
            <h1>{page === "events" ? "Upcoming events" : "My bookings"}</h1>
          </div>
          {manage && page === "events" && (
            <button className="primary" onClick={() => open("new")}>
              Add event
            </button>
          )}
        </div>
        <div hidden={page !== "events"}>
          <Filters apply={apply} />
        </div>
        {notice && (
          <p role="status" className="notice">
            {notice}
          </p>
        )}
        {error ? (
          <p role="alert">
            {error} <button onClick={() => reload((v) => v + 1)}>Retry</button>
          </p>
        ) : items === null ? (
          <p>Loading…</p>
        ) : items.length === 0 ? (
          <p className="empty">
            {page === "events"
              ? "No upcoming events match your search."
              : "Your booked tickets will appear here."}
          </p>
        ) : page === "events" ? (
          <div className="cards">
            {items.map((event) => (
              <EventCard
                key={event.id}
                event={event}
                manage={manage}
                opened={open}
                clock={clock}
              />
            ))}
          </div>
        ) : (
          <div className="tickets">
            {items.map((b) => (
              <article className="ticket" key={b.id}>
                <div className="stub">
                  <small>BOOKING</small>
                  <b>#{String(b.id).padStart(4, "0")}</b>
                </div>
                <div>
                  <small>{when(b.starts_at)}</small>
                  <h2>{b.name}</h2>
                  <p>{b.venue}</p>
                  <p>
                    {ticketCount(b.tickets)} · {money(b.total_paise)} · Booked{" "}
                    {when(b.booked_at)}
                  </p>
                </div>
                <div className="ticket-end">
                  <strong>
                    {b.status === "confirmed" ? "Confirmed" : "Cancelled"}
                  </strong>
                  {b.status === "confirmed" &&
                    Date.parse(b.starts_at) > clock && (
                      <button
                        className="link"
                        onClick={() => open("cancel", b)}
                      >
                        Cancel booking
                      </button>
                    )}
                </div>
              </article>
            ))}
          </div>
        )}
      </main>
      {action && (
        <Modal
          action={action}
          close={() => setAction(null)}
          perform={perform}
        />
      )}
    </>
  );
}
function App() {
  const [session, setSession] = useState(() =>
    JSON.parse(sessionStorage.getItem("doorlist") || "null"),
  );
  function enter(s) {
    sessionStorage.setItem("doorlist", JSON.stringify(s));
    setSession(s);
  }
  function exit() {
    sessionStorage.removeItem("doorlist");
    setSession(null);
  }
  return session ? (
    <Dashboard session={session} exit={exit} />
  ) : (
    <Auth enter={enter} />
  );
}
ReactDOM.createRoot(document.getElementById("root")).render(<App />);
