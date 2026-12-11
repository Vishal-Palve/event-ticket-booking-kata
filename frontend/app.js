function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const {
  useEffect,
  useRef,
  useState
} = React;
const money = paise => new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: paise % 100 ? 2 : 0
}).format(paise / 100);
const ticketCount = count => count + (count === 1 ? " ticket" : " tickets");
const when = value => new Date(value).toLocaleString("en-IN", {
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "numeric",
  minute: "2-digit"
});
const localTime = value => {
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
};
async function api(path, token, method = "GET", data, signal) {
  const headers = token ? {
    Authorization: "Bearer " + token
  } : {};
  if (data) headers["Content-Type"] = "application/json";
  const res = await fetch("/api" + path, {
    method,
    headers,
    body: JSON.stringify(data),
    signal
  });
  const body = res.status === 204 ? null : await res.json();
  if (!res.ok) {
    const detail = body?.detail;
    const error = new Error(Array.isArray(detail) ? detail.map(e => e.loc.slice(1).join(" ") + " — " + e.msg).join(". ") : detail || "Request failed");
    error.status = res.status;
    throw error;
  }
  return body;
}
function Field({
  label,
  ...props
}) {
  return /*#__PURE__*/React.createElement("label", null, label, /*#__PURE__*/React.createElement("input", props));
}
function Brand() {
  return /*#__PURE__*/React.createElement("div", {
    className: "brand flex items-center gap-2"
  }, /*#__PURE__*/React.createElement("i", {
    "aria-hidden": "true"
  }, "\u25D2"), "Doorlist");
}
function Poster({
  event
}) {
  const kinds = {
    concert: "wave",
    conference: "gridart",
    theatre: "orbit",
    sports: "track"
  };
  return /*#__PURE__*/React.createElement("div", {
    className: "poster " + (kinds[event.category.toLowerCase()] || "gridart")
  }, /*#__PURE__*/React.createElement("span", {
    className: "poster-code"
  }, event.code), /*#__PURE__*/React.createElement("div", {
    className: "art",
    "aria-hidden": "true"
  }, Array.from({
    length: 13
  }, (_, i) => /*#__PURE__*/React.createElement("i", {
    key: i,
    style: {
      "--i": i
    }
  }))), /*#__PURE__*/React.createElement("span", {
    className: "poster-type"
  }, event.category));
}
function Auth({
  enter
}) {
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
  return /*#__PURE__*/React.createElement("div", {
    className: "auth-wrap"
  }, /*#__PURE__*/React.createElement(Brand, null), /*#__PURE__*/React.createElement("main", {
    className: "auth"
  }, /*#__PURE__*/React.createElement(Poster, {
    event: {
      category: "Concert",
      code: "DOORLIST / ADMIT ONE"
    }
  }), /*#__PURE__*/React.createElement("form", {
    onSubmit: submit
  }, /*#__PURE__*/React.createElement("h1", null, register ? "Create your account" : "Welcome back"), register && /*#__PURE__*/React.createElement("p", {
    className: "muted"
  }, "Use at least 8 characters for your password."), /*#__PURE__*/React.createElement(Field, {
    label: "Email",
    name: "email",
    type: "email",
    required: true,
    autoComplete: "email"
  }), /*#__PURE__*/React.createElement(Field, {
    label: "Password",
    name: "password",
    type: "password",
    minLength: "8",
    required: true,
    autoComplete: register ? "new-password" : "current-password"
  }), error && /*#__PURE__*/React.createElement("p", {
    role: "alert"
  }, error), /*#__PURE__*/React.createElement("button", {
    className: "primary",
    disabled: busy
  }, register ? "Register" : "Sign in"), /*#__PURE__*/React.createElement("button", {
    type: "button",
    className: "link",
    onClick: () => {
      setRegister(!register);
      setError("");
    }
  }, register ? "Back to sign in" : "Create account"))));
}
function Filters({
  apply
}) {
  const [fields, setFields] = useState({});
  function input(name) {
    return {
      name,
      value: fields[name] || "",
      onChange: event => {
        const value = event.target.value;
        setFields(previous => ({
          ...previous,
          [name]: value
        }));
      }
    };
  }
  function submit(e) {
    e.preventDefault();
    const params = new URLSearchParams();
    for (const [key, val] of new FormData(e.currentTarget)) {
      if (!val) continue;
      let value = val;
      if (key.startsWith("date_")) value = new Date(val + (key === "date_to" ? "T23:59:59.999" : "T00:00:00")).toISOString();
      if (key.endsWith("_price")) value = Math.round(Number(val) * 100);
      params.set(key, value);
    }
    apply(params.toString());
  }
  return /*#__PURE__*/React.createElement("form", {
    className: "filters",
    onSubmit: submit
  }, /*#__PURE__*/React.createElement("div", {
    className: "searchrow"
  }, /*#__PURE__*/React.createElement(Field, _extends({
    label: "Event name"
  }, input("name"), {
    placeholder: "Search by event name"
  })), /*#__PURE__*/React.createElement(Field, _extends({
    label: "Venue"
  }, input("venue"), {
    placeholder: "Any venue"
  })), /*#__PURE__*/React.createElement(Field, _extends({
    label: "Category"
  }, input("category"), {
    list: "categories",
    placeholder: "All categories"
  })), /*#__PURE__*/React.createElement("datalist", {
    id: "categories"
  }, ["Concert", "Conference", "Sports", "Theatre"].map(c => /*#__PURE__*/React.createElement("option", {
    key: c
  }, c))), /*#__PURE__*/React.createElement("button", {
    className: "secondary"
  }, "Search")), /*#__PURE__*/React.createElement("details", null, /*#__PURE__*/React.createElement("summary", null, "Date and price filters"), /*#__PURE__*/React.createElement("div", {
    className: "range"
  }, /*#__PURE__*/React.createElement(Field, _extends({
    type: "date",
    label: "From date"
  }, input("date_from"))), /*#__PURE__*/React.createElement(Field, _extends({
    type: "date",
    label: "Through date"
  }, input("date_to"))), /*#__PURE__*/React.createElement(Field, _extends({
    type: "number",
    min: "0",
    step: ".01",
    label: "Min price (\u20B9)"
  }, input("min_price"))), /*#__PURE__*/React.createElement(Field, _extends({
    type: "number",
    min: "0",
    step: ".01",
    label: "Max price (\u20B9)"
  }, input("max_price"))), /*#__PURE__*/React.createElement("button", {
    type: "button",
    onClick: () => {
      setFields({});
      apply("");
    }
  }, "Reset filters"))));
}
function EventCard({
  event,
  manage,
  opened,
  clock
}) {
  const unavailable = event.seats === 0 || Date.parse(event.starts_at) <= clock;
  return /*#__PURE__*/React.createElement("article", {
    className: "card"
  }, /*#__PURE__*/React.createElement(Poster, {
    event: event
  }), /*#__PURE__*/React.createElement("section", null, /*#__PURE__*/React.createElement("small", null, when(event.starts_at)), /*#__PURE__*/React.createElement("h2", null, event.name), /*#__PURE__*/React.createElement("p", {
    className: "muted"
  }, event.venue), /*#__PURE__*/React.createElement("div", {
    className: "price"
  }, /*#__PURE__*/React.createElement("b", null, money(event.price_paise)), /*#__PURE__*/React.createElement("span", null, event.seats ? event.seats + " seats left" : "Sold out")), /*#__PURE__*/React.createElement("button", {
    className: "primary",
    disabled: unavailable,
    onClick: () => opened("book", event)
  }, "Book tickets"), manage && /*#__PURE__*/React.createElement("div", {
    className: "actions"
  }, [["edit", "Edit"], ["seats", "Add seats"], ["delete", "Delete"]].map(([type, text]) => /*#__PURE__*/React.createElement("button", {
    key: type,
    onClick: () => opened(type, event)
  }, text)))));
}
function Modal({
  action,
  close,
  perform
}) {
  const {
    type,
    item
  } = action;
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
    cancel: "Cancel booking"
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
        await perform("/events" + (type === "new" ? "" : "/" + item.id), type === "new" ? "POST" : "PUT", f);
      } else if (type === "cancel") await perform("/bookings/" + item.id + "/cancel", "POST");else if (type === "delete") await perform("/events/" + item.id, "DELETE");else await perform("/events/" + item.id + (type === "book" ? "/book" : "/add-seats"), "POST", type === "book" ? {
        tickets: Number(qty)
      } : {
        seats: Number(qty)
      });
      close();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }
  return /*#__PURE__*/React.createElement("dialog", {
    ref: dialog,
    "aria-labelledby": "dialog-title",
    onCancel: e => {
      e.preventDefault();
      if (!busy) close();
    }
  }, /*#__PURE__*/React.createElement("form", {
    onSubmit: submit
  }, /*#__PURE__*/React.createElement("h2", {
    id: "dialog-title"
  }, titles[type]), !edit && /*#__PURE__*/React.createElement("p", null, item.name), edit && /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement(Field, {
    label: "Event code",
    name: "code",
    defaultValue: item.code,
    required: true
  }), /*#__PURE__*/React.createElement(Field, {
    label: "Name",
    name: "name",
    defaultValue: item.name,
    required: true
  }), /*#__PURE__*/React.createElement(Field, {
    label: "Venue",
    name: "venue",
    defaultValue: item.venue,
    required: true
  }), /*#__PURE__*/React.createElement(Field, {
    label: "Category",
    name: "category",
    defaultValue: item.category,
    required: true
  }), /*#__PURE__*/React.createElement(Field, {
    label: "Starts at (local time)",
    name: "starts_at",
    type: "datetime-local",
    defaultValue: item.starts_at && localTime(item.starts_at),
    required: true
  }), /*#__PURE__*/React.createElement(Field, {
    label: "Ticket price (\u20B9)",
    name: "price",
    type: "number",
    min: "0",
    step: ".01",
    defaultValue: item.price_paise != null ? item.price_paise / 100 : "",
    required: true
  }), type === "new" && /*#__PURE__*/React.createElement(Field, {
    label: "Available seats",
    name: "seats",
    type: "number",
    min: "0",
    required: true
  })), ["book", "seats"].includes(type) && /*#__PURE__*/React.createElement(Field, {
    label: type === "book" ? "Tickets" : "Seats to add",
    type: "number",
    min: "1",
    max: type === "book" ? item.seats : 1000000,
    value: qty,
    onChange: e => setQty(e.target.value),
    required: true
  }), type === "book" && /*#__PURE__*/React.createElement("p", {
    className: "price"
  }, "Total ", /*#__PURE__*/React.createElement("b", null, money(item.price_paise * Number(qty)))), type === "cancel" && /*#__PURE__*/React.createElement("p", null, "This returns ", ticketCount(item.tickets), " to the event."), error && /*#__PURE__*/React.createElement("p", {
    role: "alert"
  }, error), /*#__PURE__*/React.createElement("div", {
    className: "actions"
  }, /*#__PURE__*/React.createElement("button", {
    type: "button",
    disabled: busy,
    onClick: close
  }, "Close"), /*#__PURE__*/React.createElement("button", {
    className: "primary",
    disabled: busy
  }, {
    book: "Confirm booking",
    cancel: "Confirm cancellation",
    delete: "Confirm deletion"
  }[type] || "Save"))));
}
function Dashboard({
  session,
  exit
}) {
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
    api(page === "events" ? "/events/search?" + filters : "/bookings/me", session.token, "GET", undefined, controller.signal).then(setItems).catch(err => {
      if (err.name === "AbortError") return;
      if (err.status === 401) exit();else setError(err.message);
    });
    return () => controller.abort();
  }, [page, filters, revision, session.token]);
  const manage = session.role === "admin";
  const open = (type, item = {}) => {
    setNotice("");
    setAction({
      type,
      item
    });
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
    setNotice({
      book: "Booking confirmed.",
      cancel: "Booking cancelled.",
      delete: "Event deleted.",
      seats: "Seats added.",
      edit: "Event updated.",
      new: "Event added."
    }[action.type]);
    reload(v => v + 1);
  }
  return /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement("header", null, /*#__PURE__*/React.createElement("div", {
    className: "shell top"
  }, /*#__PURE__*/React.createElement(Brand, null), /*#__PURE__*/React.createElement("nav", {
    "aria-label": "Main navigation"
  }, [["events", "Discover"], ["bookings", "My bookings"]].map(([id, text]) => /*#__PURE__*/React.createElement("button", {
    className: page === id ? "active" : "",
    key: id,
    onClick: () => nav(id)
  }, text))), /*#__PURE__*/React.createElement("button", {
    className: "signout",
    onClick: exit
  }, "Sign out"))), /*#__PURE__*/React.createElement("main", {
    className: "shell main"
  }, /*#__PURE__*/React.createElement("div", {
    className: "titleline"
  }, /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("h1", null, page === "events" ? "Upcoming events" : "My bookings")), manage && page === "events" && /*#__PURE__*/React.createElement("button", {
    className: "primary",
    onClick: () => open("new")
  }, "Add event")), /*#__PURE__*/React.createElement("div", {
    hidden: page !== "events"
  }, /*#__PURE__*/React.createElement(Filters, {
    apply: apply
  })), notice && /*#__PURE__*/React.createElement("p", {
    role: "status",
    className: "notice"
  }, notice), error ? /*#__PURE__*/React.createElement("p", {
    role: "alert"
  }, error, " ", /*#__PURE__*/React.createElement("button", {
    onClick: () => reload(v => v + 1)
  }, "Retry")) : items === null ? /*#__PURE__*/React.createElement("p", null, "Loading\u2026") : items.length === 0 ? /*#__PURE__*/React.createElement("p", {
    className: "empty"
  }, page === "events" ? "No upcoming events match your search." : "Your booked tickets will appear here.") : page === "events" ? /*#__PURE__*/React.createElement("div", {
    className: "cards"
  }, items.map(event => /*#__PURE__*/React.createElement(EventCard, {
    key: event.id,
    event: event,
    manage: manage,
    opened: open,
    clock: clock
  }))) : /*#__PURE__*/React.createElement("div", {
    className: "tickets"
  }, items.map(b => /*#__PURE__*/React.createElement("article", {
    className: "ticket",
    key: b.id
  }, /*#__PURE__*/React.createElement("div", {
    className: "stub"
  }, /*#__PURE__*/React.createElement("small", null, "BOOKING"), /*#__PURE__*/React.createElement("b", null, "#", String(b.id).padStart(4, "0"))), /*#__PURE__*/React.createElement("div", null, /*#__PURE__*/React.createElement("small", null, when(b.starts_at)), /*#__PURE__*/React.createElement("h2", null, b.name), /*#__PURE__*/React.createElement("p", null, b.venue), /*#__PURE__*/React.createElement("p", null, ticketCount(b.tickets), " \xB7 ", money(b.total_paise), " \xB7 Booked", " ", when(b.booked_at))), /*#__PURE__*/React.createElement("div", {
    className: "ticket-end"
  }, /*#__PURE__*/React.createElement("strong", null, b.status === "confirmed" ? "Confirmed" : "Cancelled"), b.status === "confirmed" && Date.parse(b.starts_at) > clock && /*#__PURE__*/React.createElement("button", {
    className: "link",
    onClick: () => open("cancel", b)
  }, "Cancel booking")))))), action && /*#__PURE__*/React.createElement(Modal, {
    action: action,
    close: () => setAction(null),
    perform: perform
  }));
}
function App() {
  const [session, setSession] = useState(() => JSON.parse(sessionStorage.getItem("doorlist") || "null"));
  function enter(s) {
    sessionStorage.setItem("doorlist", JSON.stringify(s));
    setSession(s);
  }
  function exit() {
    sessionStorage.removeItem("doorlist");
    setSession(null);
  }
  return session ? /*#__PURE__*/React.createElement(Dashboard, {
    session: session,
    exit: exit
  }) : /*#__PURE__*/React.createElement(Auth, {
    enter: enter
  });
}
ReactDOM.createRoot(document.getElementById("root")).render(/*#__PURE__*/React.createElement(App, null));
