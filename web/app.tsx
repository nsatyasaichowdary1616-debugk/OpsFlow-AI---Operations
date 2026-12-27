import React, { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/inter";
import "./styles.css";
import {
  LayoutDashboard,
  Files,
  ListChecks,
  Send,
  ChartNoAxesCombined,
  Building2,
  SlidersHorizontal,
  History,
  Plus,
  Mail,
  ScanText,
  BrainCircuit,
  Calculator,
  CopyCheck,
  ShieldCheck,
  Database,
  UserCheck,
  FileCheck2,
  Activity,
  Timer,
  CopyX,
  Inbox,
  UploadCloud,
  RotateCcw,
  ArrowUpRight,
  ChevronRight,
  ChevronLeft,
  ChevronDown,
  Search,
  FileText,
  Check,
  X,
  Menu,
  Play,
  Download,
  CloudUpload,
  Clock3,
  Layers,
  TriangleAlert,
  CircleCheck,
  ArrowLeft,
  RefreshCw,
  FileSearch,
  Paperclip,
  Workflow,
  Save,
  Info,
  SquarePen,
  ArrowRight,
  Settings2,
} from "lucide-react";
const showDemoBanner = import.meta.env.VITE_SHOW_DEMO_BANNER === "true";
import { portfolioApi, attachment } from "./portfolio";
const portfolio = import.meta.env.MODE === "portfolio";
const demoLabel = portfolio
  ? "Interactive demo · Simulated OCR and email"
  : "DEMO / SIMULATED MODE";
const base = (import.meta.env.VITE_API_BASE || "/api/v1").replace(/\/$/, "");
if (
  !/^\/(?!\/)[a-zA-Z0-9_/-]+$/.test(base) &&
  !/^https:\/\/[a-zA-Z0-9.-]+(:\d+)?\/api\/v1$/.test(base) &&
  !/^http:\/\/(localhost|127\.0\.0\.1):\d+\/api\/v1$/.test(base)
)
  throw Error("Use a same-origin path or an HTTPS API URL ending in /api/v1");
let accessToken = portfolio ? "" : sessionStorage.getItem("ops-session") || "";
if (!portfolio) sessionStorage.removeItem("opskey");
const routes: any = {
  "/": ["Overview", LayoutDashboard],
  "/documents": ["Documents", Files],
  "/reviews": ["Approval queue", ListChecks],
  "/outbox": ["Outbox", Send],
  "/analytics": ["Analytics", ChartNoAxesCombined],
  "/audit": ["Execution logs", History],
  "/vendors": ["Vendors", Building2],
  "/rules": ["Rules", SlidersHorizontal],
};
const stages = [
  ["Intake", Inbox],
  ["File hash", Paperclip],
  ["OCR", ScanText],
  ["Extract", BrainCircuit],
  ["Validate", Calculator],
  ["Duplicates", CopyCheck],
  ["Vendor", Building2],
  ["Store", Database],
  ["Approval", UserCheck],
  ["Email", Mail],
  ["Audit", Activity],
] as const;
const status: any = {
  approved: "Approved",
  needs_review: "In review",
  duplicate: "Duplicate",
  rejected: "Rejected",
};
const money = (v: number, c = "INR") =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: c,
    minimumFractionDigits: v % 100 ? 2 : 0,
  }).format(v / 100);
const amount = (n: number) =>
  Math.floor(n / 100) + "." + String(n % 100).padStart(2, "0");
function minor(v: any) {
  const [a, b = ""] = String(v).split(".");
  return /^\d{1,11}(\.\d{0,2})?$/.test(v)
    ? Number(a) * 100 + Number(b.padEnd(2, "0"))
    : NaN;
}
function since(t: string) {
  const n = Math.max(0, Math.floor((Date.now() - Date.parse(t)) / 60000));
  return n < 1
    ? "Just now"
    : n < 60
      ? n + "m ago"
      : n < 1440
        ? Math.floor(n / 60) + "h ago"
        : Math.floor(n / 1440) + "d ago";
}
const api = async (path: string, data?: any, key?: string, raw = false) => {
  if (portfolio) return portfolioApi(path, data);
  const file = data instanceof FormData;
  const res = await fetch(base + path, {
    method: data ? "POST" : "GET",
    headers: {
      ...(accessToken ? { Authorization: "Bearer " + accessToken } : {}),
      ...(key ? { "Idempotency-Key": key } : {}),
      ...(data && !file ? { "Content-Type": "application/json" } : {}),
    },
    body: file ? data : JSON.stringify(data),
    signal: AbortSignal.timeout(35000),
  });
  if (res.status === 401) {
    accessToken = "";
    sessionStorage.removeItem("ops-session");
    throw Error("Sign in");
  }
  if (!res.ok) {
    let x = await res.json().catch(() => ({}));
    throw Error(
      typeof x.detail === "string"
        ? x.detail
        : x.detail?.[0]?.msg || "Request failed. Please retry.",
    );
  }
  return raw ? res.blob() : res.json();
};
const Badge = ({ d }: any) => (
  <span className={"badge " + d.status}>
    <i />
    {status[d.status]}
  </span>
);
const Logo = () => (
  <div className="logo">
    <svg width="32" height="34" viewBox="0 0 32 34">
      <path fill="#818CF8" d="M16 0 32 9 16 18 0 9Z" />
      <path fill="#4F46E5" d="m0 14 16 9 16-9v6l-16 9L0 20Z" />
      <path fill="#312E81" d="m0 23 16 9 16-9v3l-16 8L0 26Z" />
    </svg>
    OpsFlow <em>AI</em>
  </div>
);
function Spark({ values, color }: any) {
  let pts = values.map((v: number, i: number) => [
    (i * 102) / (values.length - 1),
    31 - (26 * v) / Math.max(...values, 1),
  ]);
  const line = pts
    .map(([x, y]: any, i: number) =>
      i ? " S" + (x - 4) + " " + y + " " + x + " " + y : "M" + x + " " + y,
    )
    .join("");
  return (
    <svg className="spark" viewBox="0 0 103 36">
      <defs>
        <linearGradient id={color.slice(1)} x2="0" y2="1">
          <stop stopColor={color} stopOpacity=".22" />
          <stop offset="1" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={line + " L102 36 H0Z"} fill={"url(" + color + ")"} />
      <path d={line} stroke={color} strokeWidth="2.2" fill="none" />
    </svg>
  );
}
function Stats({ docs }: any) {
  const groups = Array.from({ length: 12 }, (_, i) =>
    docs.filter(
      (d: any) =>
        Math.floor((Date.now() - Date.parse(d.created)) / 28800000) === 11 - i,
    ),
  );
  return (
    <div className="stats">
      {[
        ["Docs processed", Files, "#4F46E5", (a: any) => a.length, ""],
        [
          "Auto-approval",
          CircleCheck,
          "#0D9488",
          (a: any) =>
            Math.round(
              (100 * a.filter((d: any) => d.automatic).length) /
                (a.length || 1),
            ),
          "%",
        ],
        [
          "Avg. processing",
          Timer,
          "#8359dc",
          (a: any) =>
            +(
              a.reduce((s: number, d: any) => s + d.duration, 0) /
              (a.length || 1) /
              1000
            ).toFixed(2),
          "s",
        ],
        [
          "Duplicates blocked",
          CopyX,
          "#eb6378",
          (a: any) => a.filter((d: any) => d.status === "duplicate").length,
          "",
        ],
        [
          "Pending review",
          Clock3,
          "#D97706",
          (a: any) => a.filter((d: any) => d.status === "needs_review").length,
          "",
        ],
      ].map(([label, I, color, fn, suffix]: any) => (
        <section
          key={label}
          title="Total across all records · Trend in 8-hour intervals over 4 days"
        >
          <div className="metric">
            <I size={17} color={color} />
            {label}
          </div>
          <div className="between">
            <strong>
              {fn(docs)}
              {suffix}
            </strong>
            <Spark color={color} values={groups.map(fn)} />
          </div>
        </section>
      ))}
    </div>
  );
}
function Pipeline({ d, open, seq }: any) {
  const [step, set] = useState(-1);
  if (!d) return null;
  const flags = d.steps || [];
  const end =
    d.status === "duplicate" ? 5 : d.status === "needs_review" ? 8 : 11;
  const detail = [
    d.source + " · " + d.filename,
    d.file_sha256,
    d.model_version,
    JSON.stringify(d.confidence),
    d.validation.join(", ") || "Amounts verified",
    d.duplicate_check.method || "No prior match",
    d.vendor_verification.gstin || "Unknown vendor",
    d.correlation_id,
    status[d.status],
    d.mail.status,
    "Review the execution log for this run.",
  ];
  return (
    <section className="pipeline">
      <div className="between">
        <h3>
          <Workflow />
          Workflow ledger
        </h3>
        <button className="text" onClick={() => open(d)}>
          {d.doc_number} <ChevronRight />
        </button>
      </div>
      <div className="steps" key={String(seq) + d.id + d.version}>
        {stages.map(([name, I], i) => (
          <button
            key={i}
            className={
              (flags[i] === "exception" || flags[i] === "rejected"
                ? "blocked"
                : i < end
                  ? "done"
                  : i === end
                    ? end === 8
                      ? "waiting"
                      : "blocked"
                    : "") + (step === i ? " selected" : "")
            }
            style={{ animationDelay: i * 75 + "ms" }}
            onClick={() => set(step === i ? -1 : i)}
          >
            <span>
              <I />
            </span>
            <small>[{String(i + 1).padStart(2, "0")}]</small>
            {name}
          </button>
        ))}
      </div>
      {step >= 0 && (
        <p className="note">
          {stages[step][0]} · {flags[step]} ·{" "}
          {step > end ? "Awaiting previous step" : detail[step]}
        </p>
      )}
    </section>
  );
}
function Table({
  docs,
  open,
  full = false,
  title = "Live ingestion stream",
  more,
}: any) {
  const [q, search] = useState(""),
    [filter, set] = useState("");
  const rows = docs.filter(
    (d: any) =>
      (!filter || filter === d.status) &&
      (d.vendor_id + " " + d.doc_number)
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
  return (
    <section className="table">
      <div className="between">
        <h3>
          {!full && <i className="pulse" />}
          {title}
        </h3>
        {more && (
          <button className="text" onClick={more}>
            View all <ArrowRight />
          </button>
        )}
      </div>
      {full && (
        <div className="row filters">
          <input
            aria-label="Search document or vendor"
            placeholder="Search document or vendor"
            value={q}
            onChange={(e) => search(e.target.value)}
          />
          <select
            aria-label="Document status"
            value={filter}
            onChange={(e) => set(e.target.value)}
          >
            <option value="">All statuses</option>
            {Object.keys(status).map((k) => (
              <option key={k} value={k}>
                {status[k]}
              </option>
            ))}
          </select>
        </div>
      )}
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Document</th>
              <th>Vendor</th>
              <th>Amount</th>
              <th>Status</th>
              <th>Received</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rows.map((d: any, i: number) => (
              <tr
                key={d.id}
                onClick={() => open(d)}
                tabIndex={0}
                onKeyDown={(e) => {
                  if (["Enter", " "].includes(e.key)) {
                    e.preventDefault();
                    open(d);
                  }
                }}
              >
                <td>
                  <div className="row">
                    <FileText color="#7c8c98" />
                    <b>{d.doc_number}</b>
                  </div>
                </td>
                <td>
                  <div className="row">
                    <em className={"avatar a" + (i % 5)}>{d.vendor_id[0]}</em>
                    {d.vendor_id}
                  </div>
                </td>
                <td>
                  <b>{money(d.totals.total, d.currency)}</b>
                </td>
                <td>
                  <Badge d={d} />
                </td>
                <td>{since(d.created)}</td>
                <td>
                  <ChevronRight />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!rows.length && <p className="pad">No matching documents.</p>}
      </div>
    </section>
  );
}
function Drop({ upload, sampleId }: any) {
  const ref = useRef<HTMLInputElement>(null),
    [drag, set] = useState(false);
  return (
    <section className="dropper">
      <h3>Quick upload</h3>
      {portfolio && (
        <p>
          Use sample files only. Simulated fields and filenames stay in this
          browser.{" "}
          <a
            href={"/fixtures/" + sampleId + ".pdf"}
            download="INV-2026-245.pdf"
          >
            Download duplicate sample
          </a>
        </p>
      )}
      <button
        className={"drop " + (drag ? "drag" : "")}
        onClick={() => ref.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          set(true);
        }}
        onDragLeave={() => set(false)}
        onDrop={(e) => {
          e.preventDefault();
          set(false);
          upload(e.dataTransfer.files[0]);
        }}
      >
        <span className="cloud">
          <CloudUpload />
        </span>
        <b>Drop your invoice here</b>
        <span>
          or <u>browse files</u> to upload
        </span>
        <small>PDF, PNG, JPG · Max 5 MB</small>
      </button>
      <input
        hidden
        type="file"
        accept=".pdf,.jpg,.png"
        ref={ref}
        onChange={(e) => {
          upload(e.target.files?.[0]);
          e.target.value = "";
        }}
      />
    </section>
  );
}
function BrowserSource({ d }: any) {
  const asset = d.seeded ? d.id : d.asset;
  const file = attachment(d.id);
  const [src, set] = useState("");
  useEffect(() => {
    if (!file) return;
    const url = URL.createObjectURL(file);
    set(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  return (
    <section>
      <h3>
        <FileText /> Source document
      </h3>
      <small>{d.filename}</small>
      {asset ? (
        <>
          <img src={"/fixtures/" + asset + ".png"} alt="Source preview" />
          <a href={"/fixtures/" + asset + ".pdf"} download={d.filename}>
            Download source
          </a>
        </>
      ) : src ? (
        <>
          {/\.(png|jpg)$/i.test(d.filename) ? (
            <img alt="Source preview" src={src} />
          ) : (
            <p>PDF stays in this tab. Download to inspect the original.</p>
          )}
          <a href={src} download={d.filename}>
            Download source
          </a>
        </>
      ) : (
        <p>
          Original files are kept only until reload. Simulated fields remain in
          this browser.
        </p>
      )}
    </section>
  );
}
function Viewer({ d }: any) {
  const [url, set] = useState("");
  const pdf = d.filename.toLowerCase().endsWith(".pdf");
  const [image, show] = useState("");
  useEffect(() => {
    let active = true;
    const urls: string[] = [];
    function request(type: string, apply: (src: string) => void) {
      api("/documents/" + d.id + "/" + type, undefined, undefined, true)
        .then((blob) => {
          if (active) {
            const src = URL.createObjectURL(blob);
            urls.push(src);
            apply(src);
          }
        })
        .catch(() => {
          if (active) apply("error");
        });
    }
    request("file", set);
    if (pdf) request("preview", show);
    return () => {
      active = false;
      urls.forEach((x) => URL.revokeObjectURL(x));
    };
  }, [d.id, pdf]);
  return (
    <section>
      <h3>
        <FileText /> Source document
      </h3>
      <small>
        {d.filename}
        {pdf ? " · First page" : ""}
      </small>
      {url === "error" ? (
        <p>Document unavailable</p>
      ) : (
        url &&
        (pdf && image === "error" ? (
          <iframe title="Invoice preview" src={url + "#toolbar=0&view=FitH"} />
        ) : (pdf ? image : url) ? (
          <img src={pdf ? image : url} alt="Source preview" />
        ) : (
          <p>Rendering preview…</p>
        ))
      )}
      {url && url !== "error" && (
        <a href={url} download={d.filename}>
          Download source
        </a>
      )}
    </section>
  );
}
function Mailbox({ d, act, state }: any) {
  const [m, set] = useState(d.mail),
    [send, toggle] = useState(false);
  const locked =
    ["operator", "viewer"].includes(state.role) ||
    ["Simulated send", "Sent", "Sending", "Delivery uncertain"].includes(
      d.mail.status,
    ) ||
    d.status === "duplicate";
  const submit = (action: string) =>
    act(
      "/documents/" + d.id + "/mail",
      { ...m, status: undefined, version: d.version, action },
      (res: any) => "Outbox · " + res.mail.status,
    );
  return (
    <section>
      <div className="between">
        <h3>
          <Mail />
          Email draft
        </h3>
        <b>{d.mail.status}</b>
      </div>
      {["recipient", "subject", "body"].map((k) => (
        <label key={k}>
          {k}
          {k === "body" ? (
            <textarea
              disabled={locked}
              rows={7}
              value={m[k]}
              onChange={(e) => set({ ...m, [k]: e.target.value })}
            />
          ) : (
            <input
              disabled={locked}
              value={m[k]}
              onChange={(e) => set({ ...m, [k]: e.target.value })}
            />
          )}
        </label>
      ))}
      <div className="actions">
        <button disabled={locked} onClick={() => submit("save")}>
          Save draft
        </button>
        <button disabled={locked} onClick={() => toggle(!send)}>
          {send ? "Send" : "Dry-run"} <RefreshCw />
        </button>
        <button
          className="primary"
          disabled={
            locked ||
            d.status !== "approved" ||
            (send && !state.demo && !state.smtp)
          }
          onClick={() => {
            if (
              !send ||
              state.demo ||
              confirm("Send email to " + m.recipient + "?")
            )
              submit(send ? "send" : "dry-run");
          }}
        >
          <Send />
          {send ? (state.demo ? "Simulate send" : "Send email") : "Run dry-run"}
        </button>
      </div>
      <p>
        {d.status !== "approved"
          ? "Delivery locked until approval."
          : state.demo
            ? "Demo deliveries stay in this workspace."
            : state.smtp
              ? "Live SMTP configured"
              : "SMTP disabled"}
      </p>
    </section>
  );
}
function Inspector({ d, state, act, open }: any) {
  const [edit, toggle] = useState(false),
    [reject, setReject] = useState(false),
    [reason, setReason] = useState(""),
    [f, set] = useState<any>({
      ...d,
      subtotal: amount(d.totals.subtotal),
      tax: amount(d.totals.tax),
      total: amount(d.totals.total),
    });
  const orig = state.documents.find(
    (x: any) => x.id === d.duplicate_check.original,
  );
  const url = "/documents/" + d.id,
    sub = minor(f.subtotal),
    tax = minor(f.tax);
  const fields = [
    "vendor_id",
    "doc_number",
    "doc_date",
    "currency",
    "subtotal",
    "tax",
    "total",
  ];
  function save() {
    let { vendor_id, doc_number, doc_date, currency, doc_type, line_items } = f;
    if (line_items.length === 1)
      line_items = [{ ...line_items[0], amount: sub }];
    act(
      url + "/edit",
      {
        version: d.version,
        fields: {
          vendor_id,
          doc_number,
          doc_date,
          currency,
          doc_type,
          line_items,
          totals: { subtotal: sub, tax, total: sub + tax },
        },
      },
      "Fields saved",
    );
  }
  return (
    <>
      <Pipeline d={d} open={open} />
      {orig && (
        <section className="warning">
          <h3>
            <TriangleAlert />
            Duplicate blocked · {d.duplicate_check.method}
          </h3>
          <div className="two">
            {[d, orig].map((x, i) => (
              <div key={i}>
                <b>
                  {i ? "Original" : "Incoming"} · {x.doc_number}
                </b>
                <p>
                  {x.vendor_id} · {x.doc_date} ·{" "}
                  {money(x.totals.total, x.currency)}
                </p>
                <code>{x.file_sha256.slice(0, 24)}…</code>
              </div>
            ))}
          </div>
          <button onClick={() => open(orig)}>
            Open original <ArrowUpRight />
          </button>
        </section>
      )}
      {["operator", "viewer"].includes(state.role) && (
        <p className="note">
          Restricted view · A reviewer or admin must decide this document.
        </p>
      )}
      <div className="two">
        {portfolio ? <BrowserSource d={d} /> : <Viewer d={d} />}
        <section>
          <div className="between">
            <h3>Extracted fields</h3>
            <Badge d={d} />
          </div>
          <p>
            {d.model_version} · {d.doc_type.replace("_", " ")}
          </p>
          <small>
            {d.model_version === "Human revision"
              ? "Human correction"
              : d.model_version.includes("/")
                ? "Model-reported confidence"
                : d.model_version.includes("parser")
                  ? "Template heuristics · OCR quality unmeasured"
                  : "Illustrative field scores"}
          </small>
          {d.model_version === "Simulated OCR" && (
            <p className="warning">
              Illustrative values only ·{" "}
              {d.fallback_reason || "Simulated extraction"}
            </p>
          )}
          {fields.map((k) => (
            <div key={k} className="field">
              <small>{k.replace("_", " ")}</small>
              {edit && k !== "total" ? (
                <input
                  aria-label={k}
                  type={k === "doc_date" ? "date" : "text"}
                  value={f[k]}
                  onChange={(e) => set({ ...f, [k]: e.target.value })}
                />
              ) : (
                <b>
                  {edit
                    ? Number.isFinite(sub + tax)
                      ? money(sub + tax, d.currency)
                      : "Invalid amount"
                    : k in d.totals
                      ? money(d.totals[k], d.currency)
                      : d[k]}
                </b>
              )}
              <small className={d.confidence[k] >= 90 ? "good" : ""}>
                {edit || d.confidence[k] == null ? "—" : d.confidence[k] + "%"}
              </small>
            </div>
          ))}
          {portfolio &&
            d.validation.includes("Subtotal and tax do not match total") && (
              <p className="warning">
                Edit tax to{" "}
                {((d.totals.total - d.totals.subtotal) / 100).toFixed(2)}, save,
                then replay checks and approve.
              </p>
            )}
          <p className="note">
            {d.vendor_verification.gstin || "Vendor unverified"} ·{" "}
            {d.validation.join(" · ") || "Validation passed"}
            <br />
            {edit
              ? Number.isFinite(sub + tax)
                ? money(sub, d.currency) +
                  " + " +
                  money(tax, d.currency) +
                  " = " +
                  money(sub + tax, d.currency)
                : "Enter valid amounts"
              : money(d.totals.subtotal, d.currency) +
                " + " +
                money(d.totals.tax, d.currency) +
                " = " +
                money(d.totals.subtotal + d.totals.tax, d.currency)}
          </p>
          {d.status === "needs_review" &&
            !["operator", "viewer"].includes(state.role) && (
              <>
                {edit ? (
                  <div className="actions">
                    <button onClick={() => toggle(false)}>Cancel</button>
                    <button
                      className="primary"
                      disabled={!Number.isFinite(sub + tax)}
                      onClick={save}
                    >
                      Save fields
                    </button>
                  </div>
                ) : reject ? (
                  <>
                    <textarea
                      aria-label="Reason for rejection"
                      placeholder="Reason for rejection"
                      value={reason}
                      onChange={(e) => setReason(e.target.value)}
                    />
                    <div className="actions">
                      <button onClick={() => setReject(false)}>Cancel</button>
                      <button
                        disabled={!reason.trim()}
                        onClick={() =>
                          act(
                            url + "/decision",
                            {
                              decision: "rejected",
                              reason,
                              version: d.version,
                            },
                            "Rejected · Notice drafted",
                          )
                        }
                      >
                        Confirm rejection
                      </button>
                    </div>
                  </>
                ) : (
                  <div className="actions">
                    <button onClick={() => toggle(true)}>Edit Fields</button>
                    <button
                      className="primary"
                      onClick={() =>
                        act(
                          url + "/replay?version=" + d.version,
                          {},
                          "Workflow replayed",
                        )
                      }
                    >
                      Replay
                    </button>
                    <button className="red" onClick={() => setReject(true)}>
                      Reject Invoice
                    </button>
                    <button
                      className="primary"
                      disabled={!!d.validation.length}
                      onClick={() =>
                        act(
                          url + "/decision",
                          { decision: "approved", version: d.version },
                          "Approved · Workflow resumed",
                        )
                      }
                    >
                      <Check />
                      Approve & Resume Workflow
                    </button>
                  </div>
                )}
              </>
            )}
          {d.reason && <p>{d.reason}</p>}
          <details>
            <summary>Extracted JSON & revisions</summary>
            <pre>
              {JSON.stringify(
                [
                  d,
                  ...state.logs
                    .filter((l: any) => l.doc === d.id && l.revision)
                    .map((l: any) => l.revision),
                ],
                null,
                2,
              )}
            </pre>
          </details>
        </section>
      </div>
      <Mailbox d={d} act={act} state={state} />
    </>
  );
}
function Config({ state, act, vendors }: any) {
  const [v, set] = useState({
      name: "",
      gstin: "",
      email: "",
      threshold: 3500000,
      active: true,
    }),
    [r, rule] = useState(state.rules);
  return vendors ? (
    <div className="two">
      <section>
        <h3>Vendor master</h3>
        {!Object.keys(state.vendors).length && <p>No vendors configured.</p>}
        {Object.values(state.vendors).map((x: any) => (
          <button className="list" key={x.name} onClick={() => set(x)}>
            {x.name}
            <small>{x.active ? money(x.threshold) : "Inactive"}</small>
          </button>
        ))}
      </section>
      <section>
        <h3>Register or update vendor</h3>
        {["name", "email", "gstin", "threshold"].map((k) => (
          <label key={k}>
            {k === "threshold" ? "Auto-approval limit (paise)" : k}
            <input
              value={(v as any)[k]}
              onChange={(e) =>
                set({
                  ...v,
                  [k]:
                    k === "threshold" ? Number(e.target.value) : e.target.value,
                })
              }
            />
          </label>
        ))}
        <label>
          <input
            type="checkbox"
            checked={v.active}
            onChange={() => set({ ...v, active: !v.active })}
          />{" "}
          Active
        </label>
        <button
          className="primary"
          onClick={() =>
            act("/vendors", v, "Vendor saved · Replay pending checks")
          }
        >
          Save vendor
        </button>
      </section>
    </div>
  ) : (
    <section>
      <h3>Approval policy</h3>
      <p>
        Verified high-confidence fixtures can auto-approve. Live template
        auto-approval also requires server opt-in.
      </p>
      {["auto", "normalize", "tolerance", "confidence"].map((k, i) => (
        <label key={k}>
          {
            [
              "Auto-approve eligible invoices",
              "Ignore punctuation in duplicate numbers",
              "Arithmetic tolerance (0–100 paise)",
              "Minimum confidence (%)",
            ][i]
          }{" "}
          <input
            type={i < 2 ? "checkbox" : "number"}
            checked={!!r[k]}
            value={r[k]}
            onChange={(e) =>
              rule({ ...r, [k]: i < 2 ? !r[k] : Number(e.target.value) })
            }
          />
        </label>
      ))}
      <button
        className="primary"
        onClick={() => act("/rules", r, "Rules saved")}
      >
        Save rules
      </button>
    </section>
  );
}
function Operations({ state }: any) {
  const m = state.operations;
  if (!m) return null;
  const ms = (n: number | null) => (n == null ? "—" : n + " ms");
  const pct = (n: number | null) =>
    n == null ? "—" : (n * 100).toFixed(1) + "%";
  return (
    <section className="ops">
      <div className="between">
        <h3>
          <Activity /> System health
        </h3>
        <span className="online">DB · {m.database}</span>
      </div>
      <p>
        Workspace since reset · excludes seed records and legacy rows. Charts
        below include examples.
      </p>
      <div className="opsgrid">
        {Object.entries({
          "New documents": m.documents,
          "Pending review": m.pending,
          Duplicates: m.duplicate,
          Fallbacks: pct(m.fallback_rate),
          "Median time": ms(m.median_ms),
          "P95 time": ms(m.p95_ms),
          "Validation issues": pct(m.validation_failure_rate),
          "Replay pass": pct(m.successful_replay_rate),
        }).map(([label, value]) => (
          <div key={label}>
            <small>{label}</small>
            <b>{String(value)}</b>
          </div>
        ))}
      </div>
      <div className="opsfoot">
        <span>
          Provider · {m.provider.provider} / {m.provider.last_request}
        </span>
        <span>CSV · {state.mirror.status}</span>
        <span>
          Worker ·{" "}
          {m.heartbeat_age_s == null
            ? "No heartbeat"
            : m.heartbeat_age_s + "s ago"}
        </span>
      </div>
    </section>
  );
}

function Analytics({ docs: all }: any) {
  const [source, choose] = useState("");
  const docs = all.filter((x: any) => !source || source === x.source);
  const day = 86400000;
  return (
    <>
      <div className="between breakdown">
        <b>{docs.length} records · Daily activity</b>
        <select
          aria-label="Intake source"
          value={source}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">All sources</option>
          {Array.from(new Set<string>(all.map((x: any) => x.source))).map(
            (x) => (
              <option key={x}>{x}</option>
            ),
          )}
        </select>
      </div>
      <Stats docs={docs} />
      <div className="two">
        {[
          "Volume · last 7 days",
          "Processing time · seconds",
          "Mean field confidence",
          "Duplicate rate",
        ].map((title, i) => {
          const data = Array.from({ length: 7 }, (_, j) => {
            const date = new Date(Date.now() - day * (6 - j)),
              list = docs.filter(
                (d: any) =>
                  new Date(d.created).toDateString() === date.toDateString(),
              );
            const scores = list.flatMap((d: any) =>
              Object.values(d.confidence),
            );
            return [
              date.toLocaleDateString("en-GB", {
                day: "numeric",
                month: "short",
              }),
              [
                list.length,
                list.reduce((s: number, d: any) => s + d.duration, 0) /
                  1000 /
                  (list.length || 1),
                scores.reduce((a: number, b: number) => a + b, 0) /
                  (scores.length || 1),
                (list.filter((d: any) => d.status === "duplicate").length *
                  100) /
                  (list.length || 1),
              ][i],
            ];
          });
          return (
            <section className={"chart c" + i} key={title}>
              <h3>{title}</h3>
              {data.map(([label, n]: any) => (
                <div className="bar" key={label}>
                  {label}
                  <div>
                    <div
                      style={{
                        width:
                          (100 * n) / Math.max(1, ...data.map((x) => +x[1])) +
                          "%",
                      }}
                    />
                  </div>
                  <b>
                    {+n.toFixed(2)}
                    {i > 1 ? "%" : ""}
                  </b>
                </div>
              ))}
            </section>
          );
        })}
      </div>
      <section>
        <h3>Field confidence distribution</h3>
        {[0, 50, 70, 90].map((x, i) => (
          <p key={x}>
            {x}–{[49, 69, 89, 100][i]}% ·{" "}
            {
              docs
                .flatMap((d: any) => Object.values(d.confidence))
                .filter((n: number) => n >= x && n < [50, 70, 90, 101][i])
                .length
            }{" "}
            fields
          </p>
        ))}
      </section>
    </>
  );
}
function Execution({ state, docs, act, open, query, Q, notify }: any) {
  const [filter, setFilter] = useState("");
  const m = state.mirror;
  const records = new Map<string, any>(docs.map((d: any) => [d.id, d]));
  const rows = state.logs.filter(
    (x: any) =>
      x.epoch === state.epoch &&
      (!filter ||
        (filter === "issues"
          ? x.errors?.length ||
            x.fallback_reason ||
            x.state === "dead-letter" ||
            x.status === "dead-letter"
          : x.actor === filter)) &&
      JSON.stringify(x).toLowerCase().includes(query.toLowerCase()),
  );
  async function download() {
    try {
      const a = document.createElement("a");
      a.download = "opsflow.csv";
      a.href = URL.createObjectURL(
        await api("/export", undefined, undefined, true),
      );
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      notify("CSV snapshot downloaded");
    } catch {
      notify("Export failed", "error");
    }
  }
  return (
    <>
      <section className="between mirror">
        <div>
          <h3>
            <Database />
            {portfolio ? "Workspace CSV" : "Post-commit CSV mirror"}
          </h3>
          <small>
            {m?.status || "Status unavailable"}
            {m?.written_at &&
              " · " +
                new Date(m.written_at).toLocaleString() +
                " · " +
                m.rows +
                " rows"}{" "}
            · {state.database} → documents.csv
          </small>
          <p>
            {portfolio
              ? "Download local IDs, statuses, totals in paise and file hashes. No worker or database is connected."
              : "The worker exports committed rows only. A manual download is a separate snapshot."}
          </p>
        </div>
        <button onClick={download}>
          <Download />
          Download CSV
        </button>
      </section>
      <section className="runs">
        <div className="row filters">
          <input
            aria-label="Search logs"
            placeholder="Correlation ID, SHA-256, document, event…"
            value={query}
            onChange={(e) => Q(e.target.value)}
          />
          <select
            aria-label="Log filter"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          >
            <option value="">All events</option>
            <option value="issues">Errors & fallbacks</option>
            <option value="system">System</option>
            <option value={state.actor}>My actions</option>
          </select>
          <button
            onClick={() => {
              Q("");
              setFilter("");
            }}
          >
            Clear
          </button>
        </div>
        {!rows.length && <p className="pad">No matching events</p>}
        {rows.map((x: any) => {
          const doc = records.get(x.doc);
          return (
            <details key={x.time + x.event}>
              <summary>
                <div className="logline">
                  <b>{x.event}</b>
                  <code>{x.number}</code>
                  <small>{x.actor}</small>
                  <code>{x.correlation_id?.slice(0, 12)}</code>
                  <small>{since(x.time)}</small>
                </div>
              </summary>
              <dl>
                {Object.entries({
                  correlation_id: x.correlation_id,
                  file_sha256: x.file_sha256,
                  model_version: x.model_version || doc?.model_version,
                  fallback_reason: x.fallback_reason || "None recorded",
                  status: x.state || x.status,
                  errors: x.errors?.join(" · "),
                  job: x.job,
                  timestamp: x.time,
                }).map(([key, value]) => (
                  <React.Fragment key={key}>
                    <dt>{key}</dt>
                    <dd>{String(value || "—")}</dd>
                  </React.Fragment>
                ))}
              </dl>
              <div className="actions">
                {state.role !== "viewer" &&
                  x.job &&
                  x.state === "dead-letter" && (
                    <button
                      onClick={() =>
                        act("/jobs/" + x.job + "/retry", {}, "Queued for retry")
                      }
                    >
                      Retry mailbox job
                    </button>
                  )}
                {doc && (
                  <>
                    <button onClick={() => open(doc)}>Inspect run</button>
                    <button
                      onClick={async () => {
                        try {
                          await navigator.clipboard.writeText(
                            doc.correlation_id,
                          );
                          notify("Trace ID copied");
                        } catch {
                          notify(
                            "Select the correlation ID above to copy it",
                            "info",
                          );
                        }
                      }}
                    >
                      Copy trace ID
                    </button>
                    <button
                      onClick={() => {
                        setFilter("");
                        Q(doc.correlation_id);
                      }}
                    >
                      Filter trace
                    </button>
                    {state.role !== "viewer" &&
                      doc.status === "needs_review" && (
                        <button
                          className="primary"
                          onClick={() =>
                            act(
                              "/documents/" +
                                doc.id +
                                "/replay?version=" +
                                doc.version,
                              {},
                              "Workflow replayed",
                            )
                          }
                        >
                          <RotateCcw />
                          Replay current revision
                        </button>
                      )}
                  </>
                )}
              </div>
            </details>
          );
        })}
      </section>
    </>
  );
}
function App() {
  const [path, route] = useState(location.pathname),
    [state, S] = useState<any>(),
    [loading, L] = useState(""),
    [toast, T] = useState<{
      message: string;
      tone: "success" | "error" | "info";
    } | null>(null),
    [modal, M] = useState(""),
    [query, Q] = useState(""),
    [side, A] = useState(false),
    [login, auth] = useState(false),
    [seq, B] = useState(0);
  const timer = useRef<any>(null);
  const latest = useRef(0);
  const [failure, setFailure] = useState("");
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const dialog = document.querySelector<HTMLElement>(".dialog");
    if (dialog)
      (
        dialog.querySelector<HTMLElement>(
          "input:not([hidden]), button:not(.close)",
        ) || dialog
      ).focus();
    function key(e: KeyboardEvent) {
      if (e.key === "Escape") {
        M("");
        A(false);
        return;
      }
      if (!dialog) return;
      if (
        e.key === "Enter" &&
        e.target instanceof HTMLInputElement &&
        modal === "search"
      ) {
        e.preventDefault();
        dialog.querySelector<HTMLButtonElement>(".list")?.click();
      }
      if (e.key !== "Tab") return;
      const controls = Array.from(
        dialog.querySelectorAll<HTMLElement>(
          "button:not(:disabled),input:not([hidden])",
        ),
      );
      const first = controls[0],
        last = controls[controls.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
    window.addEventListener("keydown", key);
    return () => {
      window.removeEventListener("keydown", key);
      if (dialog) previous?.focus();
    };
  }, [modal]);

  function notify(
    message: string,
    tone: "success" | "error" | "info" = "success",
  ) {
    T({ message, tone });
    clearTimeout(timer.current);
    timer.current = setTimeout(() => T(null), 4200);
  }
  function go(p: string) {
    history.pushState(null, "", p);
    route(p);
    M("");
    Q("");
    A(false);
    window.scrollTo(0, 0);
  }
  function open(d: any) {
    go("/documents/" + d.id);
  }
  async function load() {
    const request = ++latest.current;
    try {
      let x = await api("/state");
      if (request !== latest.current) return;
      setFailure("");
      S(x);
      auth(false);
    } catch (e: any) {
      if (request !== latest.current) return;
      if (e.message === "Sign in") {
        auth(true);
        setFailure("Enter a valid workspace key.");
      } else setFailure("Unable to refresh. Check the server and retry.");
    }
  }
  useEffect(() => {
    load();
    window.onpopstate = () => route(location.pathname);
    const loop = setInterval(() => {
      if (!document.hidden) load();
    }, 15000);
    return () => clearInterval(loop);
  }, []);
  async function act(p: string, data: any, msg: any, key?: string) {
    if (loading) return;
    if (failure) {
      notify("Refresh before saving changes.", "error");
      return;
    }
    L(p);
    try {
      const d = await api(p, data, key);
      await load();
      M("");
      notify(
        d?.status === "duplicate"
          ? "Duplicate blocked · Original linked"
          : typeof msg === "function"
            ? msg(d)
            : msg,
        d?.status === "duplicate" ? "info" : "success",
      );
      if (p === "/ingestions") open(d);
      if (p === "/simulate" || p === "/reset") {
        B((s) => s + 1);
        go("/");
      }
    } catch (e: any) {
      notify(e.message, "error");
      await load();
    } finally {
      L("");
    }
  }
  function upload(f: File) {
    if (!f) return;
    if (!/\.(pdf|png|jpg)$/i.test(f.name) || !f.size || f.size > 5242880)
      return notify("Choose a PDF, PNG or JPG up to 5 MB", "error");
    let fd = new FormData();
    fd.append("file", f);
    act(
      "/ingestions",
      fd,
      "Document processed",
      Array.from(crypto.getRandomValues(new Uint32Array(4))).join("-"),
    );
  }
  if (login)
    return (
      <section className="signin">
        <Logo />
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (loading) return;
            L("login");
            const form = e.currentTarget;
            try {
              const response = await fetch(base + "/session", {
                method: "POST",
                headers: { "X-API-Key": String(new FormData(form).get("key")) },
                body: "{}",
                signal: AbortSignal.timeout(15000),
              });
              if (!response.ok) throw Error();
              const { token } = await response.json();
              if (!token) throw Error();
              accessToken = token;
              sessionStorage.setItem("ops-session", token);
              await load();
            } catch {
              setFailure("Unable to sign in. Check the access key and server.");
            } finally {
              form.reset();
              L("");
            }
          }}
        >
          <label>
            Workspace API key
            <input required name="key" type="password" />
          </label>
          <button disabled={!!loading}>
            {loading ? "Signing in…" : "Sign in"}
          </button>
          {failure && <p role="alert">{failure}</p>}
        </form>
      </section>
    );
  if (!state)
    return (
      <section className="signin">
        <Logo />
        {!failure && <div className="skeleton" aria-hidden="true" />}
        <p role="status">{failure || "Loading workspace…"}</p>
        <button onClick={load}>Retry</button>
      </section>
    );
  const docs = state.documents,
    pending = docs.filter((x: any) => x.status === "needs_review"),
    d = docs.find((x: any) => path === "/documents/" + x.id),
    home = path === "/",
    title = d?.doc_number || routes[path]?.[0] || "Document missing";
  const current = d || docs[0];
  const drop =
    state.role === "viewer" ? null : (
      <Drop
        upload={upload}
        sampleId={
          portfolio
            ? docs.find(
                (x: any) => x.seeded && x.filename === "INV-2026-245.pdf",
              )?.id
            : null
        }
      />
    );
  return (
    <>
      <aside inert={!!loading} className={side ? "show" : ""}>
        <Logo />
        <div className="org">
          <span>
            <Building2 />
          </span>
          <div>
            OpsFlow India
            <small>{state.demo ? "Demo workspace" : state.actor}</small>
          </div>
        </div>
        {Object.entries(routes).map(([p, [label, I]]: any, i) => (
          <React.Fragment key={p}>
            {[0, 4, 6].includes(i) && (
              <small className="group">
                {i === 0 ? "Workspace" : i === 4 ? "Insights" : "Configuration"}
              </small>
            )}
            <button
              className={
                path === p || (d && p === "/documents") ? "active" : ""
              }
              aria-current={path === p ? "page" : undefined}
              onClick={() => go(p)}
            >
              <I />
              {label}
              {p === "/reviews" && <em>{pending.length}</em>}
            </button>
          </React.Fragment>
        ))}
        <div className="bottom">
          {state.reset_enabled && (
            <button
              title="Reset & Seed Demo Data"
              onClick={() => {
                A(false);
                M("reset");
              }}
            >
              <RotateCcw />
              Reset & Seed Demo Data
            </button>
          )}
          {state.auth_required && (
            <button
              onClick={() => {
                api("/logout", {})
                  .catch(() => {})
                  .finally(() => {
                    sessionStorage.removeItem("ops-session");
                    accessToken = "";
                    location.reload();
                  });
              }}
            >
              Sign out
            </button>
          )}
          <div className="org person">
            <span>OP</span>
            <div>
              Operations<small>{state.actor}</small>
            </div>
          </div>
        </div>
      </aside>
      {side && <div className="shade" onClick={() => A(false)} />}
      <main inert={!!loading}>
        <header>
          <div className="row">
            <button
              aria-label="Open navigation"
              className="mobile"
              onClick={() => A(true)}
            >
              <Menu />
            </button>
            <span className="crumb">Workspace</span>
            <ChevronRight />
            <b>{d ? "Documents" : title}</b>
          </div>
          <div className="row">
            <button
              aria-label="Search documents"
              className="find"
              onClick={() => {
                Q("");
                M("search");
              }}
            >
              <Search />
              <span>Search documents</span>
            </button>
            {(!state.demo || showDemoBanner) && (
              <span className={state.demo ? "online simulation" : "online"}>
                <i className="pulse" />
                {state.demo ? demoLabel : "Live mode"}
              </span>
            )}
          </div>
        </header>
        {failure && (
          <div className="between warning" role="alert">
            {failure} Displaying the last successful snapshot.
            <button onClick={load}>Retry</button>
          </div>
        )}
        <div className="content" aria-busy={!!loading}>
          {portfolio && (
            <div className="visit">
              <strong>Interactive demo</strong>
              <span>Simulated OCR &amp; email · Synthetic data</span>
              <a
                href="/tour/index.html#walkthrough"
                target="_blank"
                rel="noreferrer"
              >
                85s walkthrough ↗
              </a>
              <a
                href="https://github.com/nsatyasaichowdary1616-debugk/OpsFlow-AI---Operations"
                target="_blank"
                rel="noreferrer"
              >
                Source &amp; tests ↗
              </a>
            </div>
          )}
          {!d && !routes[path] && (
            <section>
              <h3>Document or page unavailable</h3>
              <button onClick={() => go("/")}>Back to overview</button>
            </section>
          )}
          {home && !docs.length && (
            <section role="status">
              No records yet. Upload a PDF, PNG or JPG to start.
            </section>
          )}
          {home ? (
            <div className="command">
              <div className="between">
                <h1>Operations overview</h1>
                <div className="actions">
                  {state.reset_enabled && (
                    <button onClick={() => M("reset")}>
                      <RotateCcw />
                      Reset &amp; Seed Demo Data
                    </button>
                  )}
                  {state.demo &&
                    !["viewer", "operator"].includes(state.role) && (
                      <button
                        onClick={() =>
                          act("/simulate", {}, "Email received · Invoice added")
                        }
                      >
                        <Mail />
                        Simulate Email Drop
                      </button>
                    )}
                  <button
                    disabled={state.role === "viewer"}
                    className="primary"
                    onClick={() => M("upload")}
                  >
                    <Plus />
                    Upload Invoice
                  </button>
                </div>
              </div>
              {portfolio && (
                <div className="visit cases">
                  <strong>Try a workflow</strong>
                  <button
                    onClick={() =>
                      open(
                        docs.find(
                          (x: any) =>
                            x.seeded && x.filename === "INV-2026-245.pdf",
                        ),
                      )
                    }
                  >
                    Review ₹48,500
                  </button>
                  <button
                    onClick={() =>
                      open(
                        docs.find(
                          (x: any) =>
                            x.seeded && x.filename === "INV-2026-243.pdf",
                        ),
                      )
                    }
                  >
                    Fix ₹200 mismatch
                  </button>
                  <button
                    onClick={() =>
                      open(
                        docs.find(
                          (x: any) => x.seeded && x.status === "duplicate",
                        ),
                      )
                    }
                  >
                    Inspect duplicate
                  </button>
                </div>
              )}
              <div className="telemetry">
                {current && (
                  <>
                    <button
                      className="trace"
                      title={current.correlation_id}
                      onClick={() => {
                        go("/audit");
                        Q(current.correlation_id);
                      }}
                    >
                      <Activity />
                      correlation_id <code>{current.correlation_id}</code>
                    </button>
                    <span title={current.file_sha256}>
                      <ShieldCheck /> SHA-256{" "}
                      <code>{current.file_sha256.slice(0, 10)}…</code>
                    </span>
                  </>
                )}
                <span>
                  <Database />
                  {portfolio
                    ? state.database === "Browser"
                      ? "Saved in browser"
                      : "Memory only"
                    : (state.database || "DB") + " connected"}
                </span>
                <span>
                  <CopyCheck />
                  {portfolio ? "Duplicate checks on" : "Idempotency on"}
                </span>
              </div>
            </div>
          ) : (
            <div className="between">
              <h1>
                {d && (
                  <button
                    aria-label="Back to documents"
                    onClick={() => go("/documents")}
                  >
                    <ArrowLeft />
                  </button>
                )}{" "}
                {d ? "Document workbench · " + title : title}
              </h1>
              <button
                disabled={state.role === "viewer"}
                className="primary"
                onClick={() => M("upload")}
              >
                <Plus />
                Upload
              </button>
            </div>
          )}
          {home && (
            <>
              <Stats docs={docs} />
              <Pipeline d={docs[0]} open={open} seq={seq} />
              <div className="grid">
                <Table
                  docs={docs.slice(0, 7)}
                  open={open}
                  more={() => go("/documents")}
                />
                <div className="stack">
                  {current && (
                    <section className="focus">
                      <h3>
                        <FileSearch />
                        Document workbench
                      </h3>
                      <div className="between">
                        <code>{current.doc_number}</code>
                        <Badge d={current} />
                      </div>
                      <b>{current.vendor_id}</b>
                      <div className="sum">
                        {money(current.totals.total, current.currency)}
                      </div>
                      <button className="primary" onClick={() => open(current)}>
                        Open workbench <ArrowRight />
                      </button>
                    </section>
                  )}
                  {drop}
                </div>
              </div>
            </>
          )}
          {d && (
            <Inspector key={d.id + d.version} {...{ state, act, d, open }} />
          )}
          {["/documents", "/reviews"].includes(path) && (
            <Table
              full
              title={title}
              docs={path === "/reviews" ? pending : docs}
              open={open}
            />
          )}
          {path === "/analytics" &&
            (docs.length ? (
              <>
                <Operations state={state} />
                <Analytics docs={docs} />
              </>
            ) : (
              <section role="status">No activity to chart yet.</section>
            ))}
          {path === "/outbox" && (
            <section>
              {!docs.some((x: any) => x.status !== "duplicate") && (
                <p role="status">No email drafts yet.</p>
              )}
              {docs
                .filter((x: any) => x.status !== "duplicate")
                .map((x: any) => (
                  <button className="list" key={x.id} onClick={() => open(x)}>
                    <span>
                      {x.mail.subject}
                      <small>
                        {x.mail.recipient || "No verified recipient"}
                      </small>
                    </span>
                    {x.mail.status}
                    <ChevronRight />
                  </button>
                ))}
            </section>
          )}
          {["/vendors", "/rules"].includes(path) &&
            (state.role && state.role !== "admin" ? (
              <section>
                Administrator access required to change vendor and rule
                settings.
              </section>
            ) : (
              <Config
                key={path}
                {...{ act, state }}
                vendors={path === "/vendors"}
              />
            ))}
          {path === "/audit" && (
            <Execution {...{ state, docs, act, open, query, Q, notify }} />
          )}
        </div>
        {state.demo && !showDemoBanner && (
          <footer className="demo-status">{demoLabel}</footer>
        )}
      </main>
      {modal && (
        <div inert={!!loading} className="shade front" onClick={() => M("")}>
          <div
            role="dialog"
            aria-modal="true"
            aria-label={modal + " dialog"}
            className="dialog"
            onClick={(e) => e.stopPropagation()}
          >
            <button className="close" aria-label="Close" onClick={() => M("")}>
              <X />
            </button>
            {modal === "upload" ? (
              drop
            ) : modal === "reset" && state.reset_enabled ? (
              <section>
                <h3>Reset & Seed Demo Data</h3>
                <p>
                  Replace documents, drafts, settings and test runs with the
                  sample workspace.{" "}
                  {portfolio
                    ? "This clears your local activity in this browser only."
                    : "Previous audit events remain archived."}
                </p>
                <div className="actions">
                  <button onClick={() => M("")}>Cancel</button>
                  <button
                    className="primary"
                    disabled={!!loading}
                    onClick={() => act("/reset", {}, "Demo restored")}
                  >
                    Reset & Seed Demo Data
                  </button>
                </div>
              </section>
            ) : (
              <section>
                <h3>Search documents</h3>
                <input
                  aria-label="Search invoice or vendor"
                  value={query}
                  onChange={(e) => Q(e.target.value)}
                />
                {!docs.some((x: any) =>
                  (x.doc_number + x.vendor_id)
                    .toLowerCase()
                    .includes(query.toLowerCase()),
                ) && <p role="status">No matching documents.</p>}
                {docs
                  .filter((x: any) =>
                    (x.doc_number + x.vendor_id)
                      .toLowerCase()
                      .includes(query.toLowerCase()),
                  )
                  .slice(0, 10)
                  .map((x: any) => (
                    <button key={x.id} className="list" onClick={() => open(x)}>
                      {x.doc_number} · {x.vendor_id}
                    </button>
                  ))}
              </section>
            )}
          </div>
        </div>
      )}
      {loading && (
        <div role="status" className="shade busy">
          <section>
            <RefreshCw className="spin" />{" "}
            {loading === "/ingestions"
              ? "Processing document…"
              : "Updating workflow…"}
          </section>
        </div>
      )}
      {toast && (
        <div
          role={toast.tone === "error" ? "alert" : "status"}
          className={`toast ${toast.tone}`}
        >
          {toast.tone === "error" ? (
            <TriangleAlert />
          ) : toast.tone === "info" ? (
            <Info />
          ) : (
            <CircleCheck />
          )}
          {toast.message}
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
