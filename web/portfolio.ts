// Browser-only edition. No credentials, API writes, OCR provider or mail transport.
type Row = Record<string, any>;
let seed: Row, current: Row;
const attachments = new Map<string, File>();
const norm = (x: string) => x.trim().toUpperCase().replace(/\s+/g, " ");
const uid = () => crypto.randomUUID().replaceAll("-", "");
const now = () => new Date().toISOString();
function fresh() {
  const s = structuredClone(seed);
  const offset = Date.now() - Date.parse(s.documents[0].created) - 120000;
  for (const d of s.documents)
    d.created = new Date(Date.parse(d.created) + offset).toISOString();
  for (const l of s.logs)
    l.time = new Date(Date.parse(l.time) + offset).toISOString();
  return s;
}
function store(s: Row) {
  try {
    localStorage.setItem("opsflow-portfolio", JSON.stringify(s));
  } catch {
    s.database = "Memory only";
  }
  current = s;
}
async function init() {
  if (current) return;
  seed = await (await fetch("/fixtures/seed.json")).json();
  try {
    const saved = JSON.parse(
      localStorage.getItem("opsflow-portfolio") || "null",
    );
    if (saved?.epoch === seed.epoch && Array.isArray(saved.documents)) {
      current = saved;
      return;
    }
  } catch {}
  store(fresh());
}
function business(d: Row, r: Row) {
  const n = norm(d.doc_number);
  return JSON.stringify([
    norm(d.vendor_id),
    r.normalize ? n.replace(/[^A-Z0-9]/g, "") : n,
    d.doc_date,
    d.totals.total,
  ]);
}
function assess(s: Row, d: Row) {
  const t = d.totals,
    v = s.vendors[norm(d.vendor_id)],
    r = s.rules;
  const errors = [];
  if (
    !d.vendor_id.trim() ||
    !/^[A-Z]{3}$/.test(d.currency) ||
    !d.doc_number.trim() ||
    !/^\d{4}-\d\d-\d\d$/.test(d.doc_date) ||
    !Object.values(t).every((x) => Number.isSafeInteger(x) && Number(x) >= 0) ||
    !t.subtotal ||
    !t.total
  )
    throw Error("Check the invoice fields and amounts");
  if (Math.abs(t.subtotal + t.tax - t.total) > r.tolerance)
    errors.push("Subtotal and tax do not match total");
  if (d.currency !== "INR") errors.push("Only INR is enabled");
  if (!v?.active) errors.push("Unknown or inactive vendor");
  d.validation = errors;
  d.vendor_verification = { verified: !!v?.active, gstin: v?.gstin };
  d.automatic =
    !errors.length &&
    r.auto &&
    d.doc_type === "invoice" &&
    d.model_version === "Sample fixture" &&
    t.total <= v.threshold &&
    Math.min(...Object.values<number>(d.confidence)) >= r.confidence;
  d.status = d.automatic ? "approved" : "needs_review";
}
function draft(s: Row, d: Row) {
  const status = d.status.replaceAll("_", " ");
  const due = new Date(d.doc_date);
  due.setUTCDate(due.getUTCDate() + 15);
  const amount = (d.totals.total / 100).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  d.mail = {
    subject: d.doc_number + " · " + status,
    recipient: s.vendors[norm(d.vendor_id)]?.email || "",
    status: "Draft",
    body: `Hello ${d.vendor_id},\n\nInvoice ${d.doc_number} dated ${d.doc_date}\nAmount: ${d.currency} ${amount}\nNet 15 · due ${due.toISOString().slice(0, 10)}\nStatus: ${status}. ${d.reason || ""}\n\nRegards,\nOperations`,
  };
}
function record(s: Row, event: string, d?: Row) {
  if (d) {
    d.steps = Array(11).fill("complete");
    if (d.status === "duplicate")
      d.steps.splice(5, 6, "blocked", ...Array(5).fill("skipped"));
    else if (d.status === "needs_review")
      d.steps.splice(8, 3, "waiting", "draft", "pending");
    else d.steps[8] = d.status;
    if (d.validation.length) d.steps[4] = "exception";
    if (!d.vendor_verification.verified) d.steps[6] = "exception";
  }
  s.logs.unshift({
    epoch: s.epoch,
    time: now(),
    event,
    actor: s.actor,
    doc: d?.id,
    number: d?.doc_number,
    correlation_id: d?.correlation_id,
    file_sha256: d?.file_sha256,
    model_version: d?.model_version,
    fallback_reason: d?.fallback_reason,
    status: d?.status,
    errors: d?.validation,
    steps: d?.steps,
  });
  store(s);
  return d || {};
}
async function ingest(s: Row, file?: File) {
  const start = performance.now();
  const samples = [...seed.documents, ...seed.samples];
  let base =
    seed.samples[
      s.documents.filter((x: Row) => !x.seeded && x.source === "Email").length %
        seed.samples.length
    ];
  let hash = base.file_sha256;
  if (file) {
    const bytes = await file.arrayBuffer();
    const sig = Array.from(
      new Uint8Array(bytes, 0, Math.min(bytes.byteLength, 8)),
      (x) => x.toString(16).padStart(2, "0"),
    ).join("");
    if (
      !sig.startsWith(
        file.name.toLowerCase().endsWith(".pdf")
          ? "255044462d"
          : file.name.toLowerCase().endsWith(".png")
            ? "89504e470d0a1a0a"
            : "ffd8ff",
      )
    )
      throw Error("File contents do not match the extension");
    hash = Array.from(
      new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
      (x) => x.toString(16).padStart(2, "0"),
    ).join("");
    base =
      samples.find((x) => x.file_sha256 === hash) ||
      samples.find(
        (x) =>
          file.name.match(/INV-\d{4}-\d+/i)?.[0].toUpperCase() === x.doc_number,
      );
  }
  const d: Row = {
    ...structuredClone(base || seed.documents[0]),
    asset: base?.file_sha256 === hash ? base.id : null,
    id: uid(),
    correlation_id: uid(),
    file_sha256: hash,
    source: file ? "Upload" : "Email",
    filename: file?.name || base.filename,
    seeded: false,
    created: now(),
    version: 1,
    duplicate_check: {},
    extraction_ms: 0,
  };
  if (file) {
    d.model_version = "Simulated OCR";
    d.fallback_reason = "Browser demo · no live OCR";
    if (!base)
      d.doc_number =
        file.name.match(/INV-\d{4}-\d+/i)?.[0].toUpperCase() ||
        "SIM-" + hash.slice(0, 8).toUpperCase();
    if (!base && ["INV-2026-250", "INV-2026-251"].includes(d.doc_number)) {
      const mismatch = d.doc_number.endsWith("250");
      d.doc_date = "2026-04-14";
      d.vendor_id = mismatch ? "Atlas Supplies" : "Unlisted Trading";
      d.totals = mismatch
        ? { subtotal: 3580508, tax: 654492, total: 4225000 }
        : { subtotal: 3609068, tax: 649632, total: 4258700 };
      d.line_items[0].amount = d.totals.subtotal;
    } else if (/mismatch/i.test(file.name) && !base) d.totals.tax += 20000;
  }
  const originals = s.documents.filter((x: Row) => x.status !== "duplicate");
  const exact = originals.find((x: Row) => x.file_sha256 === hash);
  const orig =
    exact ||
    originals.find((x: Row) => business(x, s.rules) === business(d, s.rules));
  assess(s, d);
  if (orig) {
    d.duplicate_check = {
      original: orig.id,
      method: exact ? "Exact hash" : "Composite key",
    };
    d.status = "duplicate";
    d.automatic = false;
  }
  draft(s, d);
  d.duration = Math.round(performance.now() - start);
  if (file && !d.asset) attachments.set(d.id, file);
  s.documents.unshift(d);
  return record(s, orig ? "Duplicate blocked" : "Ingested", d);
}
export function attachment(id: string) {
  return attachments.get(id);
}
export async function portfolioApi(path: string, data: any) {
  await init();
  if (path === "/state") return current;
  if (path === "/reset") {
    attachments.clear();
    store(fresh());
    return {};
  }
  const s = structuredClone(current);
  if (path === "/export") {
    const rows = s.documents.map((d: Row) =>
      [d.id, d.correlation_id, d.status, d.totals.total, d.file_sha256].join(
        ",",
      ),
    );
    return new Blob(
      [
        "id,correlation_id,status,total_paise,file_sha256\r\n" +
          rows.join("\r\n"),
      ],
      { type: "text/csv" },
    );
  }
  if (path === "/rules") {
    if (
      ![data.tolerance, data.confidence].every(
        (n) => Number.isInteger(n) && n >= 0 && n <= 100,
      )
    )
      throw Error("Use whole numbers from 0 to 100");
    s.rules = data;
    return record(s, "Rules saved");
  }
  if (path === "/vendors") {
    if (
      !data.name.trim() ||
      !/^\S+@\S+\.\S+$/.test(data.email) ||
      !Number.isSafeInteger(data.threshold) ||
      data.threshold < 0
    )
      throw Error("Check vendor, email and limit");
    s.vendors[norm(data.name)] = data;
    return record(s, "Vendor saved");
  }
  if (path === "/simulate" || path === "/ingestions")
    return ingest(s, data.get?.("file"));
  const [, , id, action] = path.split(/[/?]/);
  const d = s.documents.find((x: Row) => x.id === id);
  if (
    !d ||
    d.status === "duplicate" ||
    d.version !== (data.version ?? Number(path.split("=")[1]))
  )
    throw Error("Refresh to view the latest revision");
  d.version++;
  if (action === "mail") {
    if (
      d.mail.status === "Simulated send" ||
      (data.action !== "save" && d.status !== "approved")
    )
      throw Error("Delivery locked");
    const { recipient, subject, body } = data;
    if (!/^\S+@\S+\.\S+$/.test(recipient) || !subject.trim() || !body.trim())
      throw Error("Check the draft and recipient");
    d.mail = {
      recipient,
      subject,
      body,
      status:
        data.action === "send"
          ? "Simulated send"
          : data.action === "dry-run"
            ? "Dry-run"
            : "Draft",
    };
    return record(s, "Email · " + d.mail.status, d);
  }
  if (d.status !== "needs_review") throw Error("This review is closed");
  if (action === "edit") {
    Object.assign(d, data.fields, { model_version: "Human revision" });
    if (
      s.documents.some(
        (x: Row) =>
          x.id !== id &&
          x.status !== "duplicate" &&
          business(x, s.rules) === business(d, s.rules),
      )
    )
      throw Error("A matching invoice already exists");
  }
  assess(s, d);
  if (action === "decision") {
    if (data.decision === "approved" && d.validation.length)
      throw Error("Resolve validation issues first");
    if (data.decision === "rejected" && !data.reason?.trim())
      throw Error("Enter a reason");
    d.status = data.decision;
    d.reason = data.reason;
    d.automatic = false;
  } else if (action === "edit") {
    d.status = "needs_review";
    d.automatic = false;
  } else if (action !== "replay") throw Error("Unknown operation");
  draft(s, d);
  return record(
    s,
    action === "decision"
      ? "Invoice " + d.status
      : action === "edit"
        ? "Fields saved"
        : "Checks replayed",
    d,
  );
}
