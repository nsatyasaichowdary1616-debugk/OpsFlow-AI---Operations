// Execute the exported n8n Code nodes with synthetic inputs, without a live n8n host.
const crypto = require("node:crypto"),
  assert = require("node:assert/strict");
const key = crypto.randomBytes(32).toString("hex");
for (const [path, type] of [
  ["ingestion", "ingest"],
  ["hitl-callback", "decision"],
]) {
  const flow = require("../workflows/opsflow-" + path + ".json");
  const verify = new Function(
    "require",
    "$input",
    "$env",
    flow.nodes[1].parameters.jsCode,
  );
  function check(event = type, age = 0, suffix = "") {
    const payload = JSON.stringify({
      type: event,
      timestamp: Math.floor(Date.now() / 1000) - age,
    });
    const signature = crypto
      .createHmac("sha256", key)
      .update(payload)
      .digest("hex");
    const item = verify(
      require,
      {
        first: () => ({
          json: {
            body: { payload },
            headers: { "x-signature": signature + suffix },
          },
        }),
      },
      { WEBHOOK_SECRET: key },
    );
    assert.deepEqual(item[0].json, { payload, signature });
  }
  check();
  assert.throws(() => check("other"));
  assert.throws(() => check(type, 301));
  assert.throws(() => check(type, 0, "!"));
  assert.equal(flow.nodes[2].retryOnFail, type === "ingest");
  console.log(path, "HMAC and expiry checks passed");
}
