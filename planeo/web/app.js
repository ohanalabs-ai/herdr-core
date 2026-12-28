const $ = (x) => document.querySelector(x);
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (k) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[k],
  );
const b = (name, action = "", value = "", cls = "") =>
  `<button class="${cls}" data-action="${action}" data-v="${esc(value)}">${esc(name)}</button>`;
const go = (name, id, cl = "") => b(name, "go", id, cl);
const chip = (x, cl = x) => `<span class="badge ${esc(cl)}">${esc(x)}</span>`;
const tag = (x) => `<div class="tiny dim">${esc(x)}</div>`;
const avatar = (x) =>
  `<span class="avatar">${esc(
    x
      .split(" ")
      .map((a) => a[0])
      .join("")
      .slice(0, 2),
  )}</span>`;
const title = (x, sub = "") => `<div class="story"><h1>${esc(x)}</h1><p class="dim">${esc(sub)}</p></div>`;
const options = (a, active) =>
  a.map((i) => `<option ${active === i ? "selected" : ""}>${esc(i)}</option>`).join("");
const pre = (x) => `<pre>${esc(JSON.stringify(x, null, 2))}</pre>`;
const list = (a) => a.join("");
const text = (name, label, example = "", max = 400) =>
  `<label>${label}<textarea required name="${name}" maxlength="${max}">${esc(example)}</textarea></label>`;
const input = (name, label, val = "", max = 40) =>
  `<label>${label}<input required name="${name}" maxlength="${max}" value="${esc(val)}"></label>`;
let p,
  view,
  nonce,
  tab = location.hash.slice(1) || "home",
  busy = false,
  catalog,
  page = 0,
  query = "",
  role = "all",
  level = "all",
  type = "all",
  timer;
const toast = (msg) => {
  $("#toast").textContent = msg;
  clearTimeout(timer);
  timer = setTimeout(() => ($("#toast").textContent = ""), 5300);
};
const example = {
  engineering: [
    "Release manager",
    "Vote looks healthy, but I can’t tell if it’s running the exact build that we reviewed.",
    "Match the runtime digest, SBOM, build provenance, remediation, tests and PR approval to the candidate. Require human release review.",
  ],
  farm: [
    "Farm owner",
    "Our weight and movement notes are split across ledgers.",
    "Check the selected tag, weight, origin, destination and SOP before the manager reviews the lot.",
  ],
  art: [
    "Gallery manager",
    "I need to know which pieces are ready before promising an exhibition date.",
    "Confirm sketch sign-off, painting, kiln record and the gallery handoff.",
  ],
  custom: ["Customer", "", ""],
};
const menu = () => [
  [
    "home",
    "◫",
    { engineering: "Supply chain", farm: "Farm map", art: "Atelier", custom: "Workspace" }[view.layout],
  ],
  ["interview", "◎", "Interviews"],
  ["design", "⑂", "Architecture"],
  ["board", "▥", "Work board"],
  ["evidence", "◇", "Evidence"],
  ...(p.id === "vote" ? [["coverage", "◈", "Security coverage"]] : []),
  ["staff", "◉", "Crew & roles"],
  ["desk", "✧", "Ask the lead"],
  ["access", "⊞", "Data access"],
  ["catalog", "▦", "Herdr gallery"],
  ["new", "+", "New workspace"],
];
const phase = () =>
  ["intake", "discovery", "design", "ready", "working", "blocked", "review", "accepted"].indexOf(p.status);
function shell() {
  const pages = {
    coverage,
    home: () => (view.layout === "engineering" ? factory() : view.layout === "custom" ? custom() : scene()),
    interview,
    design,
    board,
    evidence,
    staff,
    desk,
    access,
    catalog: gallery,
    new: create,
  };
  if (!Object.hasOwn(pages, tab)) tab = "home";
  $("#app").innerHTML = `<nav><div class="brand"><b></b>planeo<small>LAB</small></div>
 ${p.profiles.map((a, i) => `<button class="${p.id === a.id ? "on" : ""}" data-action="switch" data-v="${a.id}"><i>${String(i + 1).padStart(2, "0")}</i>${esc(a.title)}</button>`).join("")}
 ${menu()
   .map(
     ([id, icon, name], i) =>
       (i === 0 ? tag("Workspace") : id === "catalog" ? tag("Explore") : "") +
       `<button data-action="go" data-v="${id}" class="${tab === id ? "on" : ""}"><i>${icon}</i>${name}</button>`,
   )
   .join("")}
 <footer>● &nbsp; Loopback only<br>AG-UI · Local fixtures</footer></nav><div style="min-width:0">
 <header><div class="row"><strong>${esc(p.title)}</strong><span class="dim">/</span>${menu().find((a) => a[0] === tab)[2]}</div>
 <div class="row">${chip("Synthetic data", "")}${chip(p.status)}${go("Ask lead →", "desk", "station")}</div></header>
 <main class="stack">${pages[tab]()}</main></div>`;
  if (tab === "catalog") results();
}
function hero(button = go("Ask a question →", "desk")) {
  return `<section class="hero"><div>${tag({ farm: "Farm operations", art: "Studio", engineering: "Distinguished Engineer", custom: "Operations" }[p.kind] + "  /  " + (p.mode === "solo" ? "Solo assistant" : "Crew brief"))}<p>${esc(p.brief)}</p></div>${button}</section>`;
}
function next() {
  const manual = p.tasks.find(
    (t, i) => ["working", "ready"].includes(t.state) && (p.kind !== "engineering" || i < p.tasks.length - 5),
  );
  if (p.status === "intake") return go("Start interview →", "interview", "primary");
  if (p.status === "discovery") return b("Draft architecture →", "design", "", "primary");
  if (p.status === "design")
    return tab === "design"
      ? b("Approve design →", "approve_design", "", "primary")
      : go("Review architecture →", "design", "primary");
  if (p.status === "blocked")
    return tab === "evidence"
      ? b("Load corrected fixture", "remediate", "", "primary")
      : go("Inspect gaps →", "evidence", "primary");
  if (p.status === "review")
    return tab === "evidence"
      ? b("Accept rehearsal", "signoff", "", "primary")
      : go("Human review →", "evidence", "primary");
  if (manual)
    return b((manual.state === "ready" ? "Start " : "Finish ") + manual.id, "advance", manual.id, "primary");
  if (p.status === "ready")
    return b(p.corrected ? "Recheck evidence" : "Run seven checks", "run", "", "primary");
  return go("New interview", "interview");
}
function pipeline() {
  const idx = [0, 1, 1, 2, 2, 3, 4, 4][phase()];
  return `<div class="pipe">${["Interview", "Architecture", "Specialists", "Verification", "Decision"].map((s, i) => go("0" + (i + 1) + "  " + s, ["interview", "design", "board", "evidence", "evidence"][i], idx === i ? "current" : idx > i ? "past" : "")).join("")}</div>`;
}
function brief() {
  let r = p.requirement;
  return r
    ? `<article class="sheet stack"><div class="row between"><div class="row">${chip(r.id)}<strong>${esc(r.who)}</strong></div>${next()}</div>
 <h2>“${esc(r.problem)}”</h2><p class="dim"><b>Acceptance</b> &nbsp; ${esc(r.accept)}</p></article>`
    : "";
}
function factory() {
  return (
    title("Software supply chain", "Vote  /  VOTE-18    ·    Verify the build before a release decision.") +
    pipeline() +
    hero(next()) +
    (p.report ? stats() : "") +
    (p.tasks.length
      ? lanes()
      : brief() ||
        `<div class="sheet stack">${tag("01 / Interview prompt")}<h2>“${example.engineering[1]}”</h2><p>Record the customer’s acceptance criteria before delegating the work.</p><div>${next()}</div></div>`) +
    `<div class="row between">${go("See architecture", "design")}${go("View full evidence", "evidence")}</div>`
  );
}
function stats() {
  let r = p.report;
  return `<div class="grid three">${[
    ["Evidence matched", r.checks.filter((c) => c.status === "pass").length + " / 7"],
    ["Signed handoffs", p.verified ? r.receipts.length + " verified" : "Invalid signature"],
    [
      "Human decision",
      p.status === "accepted" ? "Rehearsal accepted" : p.status === "blocked" ? "On hold" : "Pending",
    ],
  ]
    .map(([k, v]) => `<div class="item">${tag(k)}<div class="large">${esc(v)}</div></div>`)
    .join("")}</div>`;
}
function interview() {
  let [who, problem, accept] = example[p.kind],
    r = p.requirement;
  return (
    title(
      "Customer interview",
      "Capture the problem in the customer’s words. The example is synthetic and editable.",
    ) +
    `<form data-op="interview" class="stack sheet">${input("who", "Interviewee or responsibility", r?.who || who, 70)}
 ${text("text", "What is difficult today?", r?.problem || problem, 1000)}${text("accept", "How will the customer know it is solved?", r?.accept || accept, 480)}
 <div class="row"><button class="primary">${r ? "Save as new requirement" : "Capture requirement"} →</button>${r ? "<small>Restarts design and approval. Prior evidence is archived.</small>" : ""}</div></form>` +
    history()
  );
}
function history() {
  return p.history.length
    ? `<section class="sheet stack"><h2>Prior reviews</h2>${p.history.map((h) => `<details><summary>${esc(h.requirement?.id || h.report?.ticket)} · ${esc(h.status)}</summary>${pre(h)}</details>`).join("")}</section>`
    : "";
}
function design() {
  let d = p.design;
  let node = (t) =>
    `<div class="item">${tag(t.id)}<strong>${esc(t.owner)}</strong><span>${esc(t.title)}</span></div>`;
  let graph =
    p.kind === "engineering" && p.tasks.length === 5
      ? `<div class="graph">${node(p.tasks[0])}<span>→</span><div class="stack">${node(p.tasks[1])}${node(p.tasks[2])}</div><span>→</span>${node(p.tasks[3])}<span>→</span>${node(p.tasks[4])}</div>`
      : `<div class="flow">${p.tasks.map((t) => node(t)).join("<span>→</span>")}</div>`;
  return (
    title("Architecture review", "Trace the delegation path. The human reviewer retains the decision.") +
    pipeline() +
    (brief() || next()) +
    (d
      ? `<section class="sheet stack"><div class="row between"><h2>Handoff graph</h2>${chip(p.approved ? "Design approved" : "Awaiting design review")}</div>${graph}
 <div class="row">${d.archify ? '<a class="cta primary" href="/diagram" target="_blank" rel="noopener">Archify sequence →</a>' : "<small>Archify is optional. Set PLANEO_ARCHIFY before drafting to render.</small>"}
 <a class="cta" href="/plan" target="_blank">Architect plan →</a><a href="/sequence" target="_blank">Sequence JSON</a></div><details><summary>D2 source</summary><pre>${esc(d.diagram)}</pre></details></section>`
      : "")
  );
}
function lanes() {
  return `<div class="row between"><h2>Specialist board</h2><small>${p.tasks.length} tasks · ${esc(p.requirement.id)}</small></div><div class="board">${[
    ["Queue", ["waiting", "ready"]],
    ["Active", ["working", "blocked"]],
    ["Review", ["review"]],
    ["Complete", ["done"]],
  ]
    .map(([s, st]) => {
      const items = p.tasks.filter((t) => st.includes(t.state));
      return `<div class="lane"><h3 class="row between">${s} ${chip(items.length)}</h3>${items.map((t) => `<article class="item"><div class="row between">${tag(t.id)}${chip(t.state)}</div><strong>${esc(t.title)}</strong><div class="row">${avatar(t.owner)}${esc(t.owner)}</div><small class="line">${t.depends.length ? "After " + t.depends.join(" + ") : "From " + t.source}</small></article>`).join("") || "<small>Nothing here</small>"}</div>`;
    })
    .join("")}</div>`;
}
function board() {
  return (
    title("Work board", "Tasks advance through dependencies. Terminal exits cannot approve work.") +
    pipeline() +
    (brief() || next()) +
    (p.tasks.length ? lanes() : "") +
    `<details class="sheet"><summary>Activity log · ${p.activities.length} events</summary>${pre(p.activities)}</details>`
  );
}
function evidence() {
  let r = p.report;
  return (
    title("Evidence & decision", "No production deployment is available in this lab.") +
    hero(next()) +
    (r
      ? stats() +
        `<section class="sheet stack"><div class="row between"><h2>Vote release checks</h2><a href="/report" target="_blank">Signed report →</a></div>
 ${r.checks.map((c) => `<div class="line"><div class="row">${chip(c.status)}<strong>${esc(c.title)}</strong>${tag(c.role)}</div><p>${esc(c.evidence)}</p>${c.status !== "pass" ? "<small>" + esc(c.action) + "</small>" : ""}</div>`).join("")}</section>
 <section class="sheet stack"><h2>Receipt chain</h2><small>One local Ed25519 recorder signs the rehearsal. Each receipt references its predecessor.</small>${r.handoffs.map((h, i) => `<details class="line"><summary>${h.step} &nbsp; ${esc(h.role)} → ${esc(h.to)} &nbsp; · &nbsp; ${esc(h.summary)}</summary>${pre(r.receipts[i])}</details>`).join("")}</section>`
      : p.kind === "engineering"
        ? '<div class="sheet">Run the specialist review to collect release evidence.</div>'
        : board()) +
    history()
  );
}
function staff() {
  return (
    title("Crew & roles", "Roles are local assignments. Data access is granted separately.") +
    `<div class="grid">${view.groups
      .map(
        (g) =>
          `<section class="sheet stack"><h2>${esc(g)}</h2>${
            p.roles
              .filter((r) => r.group === g)
              .map(
                (r) =>
                  `<article class="line"><div class="row">${avatar(r.name)}<strong>${esc(r.name)}</strong></div><p>${esc(r.mission)}</p></article>`,
              )
              .join("") || "<small>No active roles</small>"
          }</section>`,
      )
      .join("")}</div>` +
    (p.mode === "solo" || phase() > 1
      ? "<p>Use team mode and capture a new interview to change assignments.</p>"
      : `<form data-op="assign" class="sheet stack"><h2>Assign a specialist</h2><div class="grid">${input("name", "Role name")}<label>Group<select name="group">${options(p.groups)}</select></label></div>${text("mission", "What must this role solve?", "", 240)}<div><button class="primary">Add specialist</button></div></form>`)
  );
}
function desk() {
  return (
    title(
      "Ask the Distinguished Engineer",
      "A rule-based briefing from this workspace’s records. No external model receives this data.",
    ) +
    hero(go("Crew & roles", "staff")) +
    `<section class="sheet stack">${p.discussion.map((a) => `<div><strong>${esc(a.question)}</strong><p class="answer">${esc(a.answer)}</p></div>`).join("")}
 <div class="row">${["Who owns the next handoff?", ...(p.design ? ["Explain the architecture"] : []), p.kind === "farm" ? "Compare this herd record and sire" : p.kind === "art" ? "When is this piece due?" : "Can we release Vote?"].map((q) => b(q, "ask", q, "station")).join("")}</div>
 @{p.design?'<div>'+go('Open diagram','design')+'</div>':''}<form data-op="ask" class="row query"><input name="text" aria-label="Question" required maxlength="350" placeholder="Ask about this workspace"><button class="primary">Ask</button></form></section>`
  );
}
function create() {
  return (
    title(
      "Generate a workspace",
      "Start with a description. The local parser recognizes farm, studio and software terms, with a general workspace for other domains.",
    ) +
    `<form class="sheet stack" data-op="create">
 ${input("title", "Workspace name", "North Ridge", 48)}
 ${text("text", "Describe the setting, teams and responsibilities", "A farm with several herds. Groups: Field, Office. Agents: Range scout, Records lead, Sales lead. Stations: Gate, Scale, Office.", 1200)}
 <small>Use “Groups”, “Agents” and “Stations” followed by a colon, comma-separated names and a period. Include “solo” for one active artist. Security work always includes five required roles. Custom domains start without a connector.</small>
 <div><button class="primary">Create workspace →</button></div></form>`
  );
}
function custom() {
  return (
    title(p.title, p.prompt) +
    hero() +
    `<div class="grid">${view.stations.map((s, i) => `<article class="sheet stack">${tag("Station " + (i + 1))}<h2>${esc(s)}</h2>${esc(p.roles[i % p.roles.length]?.name)}${b("Focus station", "station", i, i === p.station ? "active" : "")}</article>`).join("")}</div><div class="row">${next()}${go("Staff this workspace", "staff")}</div>`
  );
}
const records = {
  farm: ["Lua", "Iris", "Rio", "Atlas", "Sol", "Nina"],
  art: ["Cobalt Garden", "Wild Iris", "Blue Finch", "Poppy Study"],
  engineering: ["Vote"],
};
const subject = (i) => ({ farm: "cow", art: "piece", engineering: "service" })[p.kind] + "-0" + (i + 1);
function connector() {
  const c = p.connector;
  if (!c)
    return '<div class="sheet">No reviewed connector. Define an approved read-only projection before granting access.</div>';
  return `<div class="sheet stack"><div class="row between"><h2>Legacy SQLite</h2>${chip(p.grant ? "Enabled" : "Closed", p.grant ? "ok" : "")}</div>
 <div>${tag("MCP · " + c.tool)}<p>Reader · ${esc(c.role)}</p></div>
 <small>One read-only process per selected record. The lab uses synthetic data and a separate local notebook.</small>
 ${p.grant ? b("Revoke access", "revoke") : b("Enable scoped reads", "grant", c.role, "primary")}</div>`;
}
function record() {
  if (!p.sample) return connector();
  const r = p.sample.row;
  let events =
    p.kind === "farm"
      ? ["Weigh", "SOP", "Move", "Trace lot", "Sale", "Invoice"]
      : ["Brief", "Sketch", "Paint", "Fire", "Exhibit", "Dispatch"];
  return `<div class="sheet stack"><div class="row between">${tag(p.subject)}${chip("Scope tested", "ok")}</div><h2>${esc(r.name || r.title || r.service)}</h2>
 <dl class="details">${Object.entries(r)
   .slice(1)
   .map(([k, v]) => `<dt>${esc(k.replaceAll("_", " "))}</dt><dd>${esc(v)}</dd>`)
   .join("")}</dl>
 ${
   p.kind === "engineering"
     ? ""
     : `<form class="stack line" data-op="record"><label>Local notebook<select name="event">${options(events, p.station === 5 ? "Trace lot" : "")}</select></label><input name="detail" required maxlength="220" placeholder="Add a reviewed observation" aria-label="Note"><button>Log note</button></form>
 ${p.ledger.map((e) => `<p class="line"><b>${esc(e.event)}</b> · ${esc(e.detail)}</p>`).join("")}`
 }${b("Revoke access", "revoke")}</div>`;
}
function access() {
  const c = p.connector;
  return (
    title(
      "Data access",
      "The operator enables a profile. Every lookup generates a separate, one-record MCP grant.",
    ) +
    `<div class="grid"><div class="stack">${connector()}
 ${
   c
     ? `<section class="sheet stack"><h2>Approved columns</h2><div class="row">${c.columns.map((x) => chip(x, "")).join("")}</div>
 ${p.grant ? `<div class="row">${records[p.kind].map((name, i) => b(name, "lookup", subject(i), p.subject === subject(i) ? "active" : "")).join("")}</div>` : ""}</section>`
     : ""
 }</div>
 <div class="stack">${p.sample ? record() + `<details class="sheet"><summary>MCP result</summary>${pre(p.sample)}</details>` : '<div class="sheet stack"><h2>Trust boundary</h2><p>Tool arguments contain one record ID. No free-form SQL or database path enters from this interface.</p><p>Additional roles begin with zero tools. Choosing another site clears the grant. Revoke clears the visible record and briefing history.</p></div>'}</div></div>`
  );
}
function scene() {
  let farm = p.kind === "farm",
    office = farm && p.station === 5,
    solo = p.mode === "solo";
  const sites = farm
    ? ["Santa Luz", "North Ridge", "Riverside"]
    : ["Atelier A", "Atelier B", "Gallery annex"];
  let pic = office ? "office" : farm ? "farm" : solo ? "solo" : "art";
  const pin = (name, xy, a, v, on, cl = "") =>
    `<button style="left:${xy[0]}%;top:${xy[1]}%" data-action="${a}" data-v="${esc(v)}" class="pin ${cl} ${on ? "active" : ""}">${esc(name)}</button>`;
  const coords = farm
    ? [
        [45, 34],
        [63, 32],
        [81, 29],
        [47, 79],
        [65, 84],
        [82, 81],
      ]
    : [
        [17, 22],
        [39, 22],
        [61, 22],
        [82, 22],
      ];
  const spots = office
    ? ["Accounting", "Livestock sales", "Meat CRM"]
    : farm
      ? ["Farmhouse", "Corrals & scale", "Office"]
      : ["Sketches", "Painting", "Gallery"];
  const positions =
    office || !farm
      ? [
          [18, 37],
          [50, 37],
          [82, 37],
        ]
      : [
          [15, 9],
          [16, 54],
          [13, 90],
        ];
  return `<div class="row between">${title(office ? "Commercial office" : farm ? "Herd operations" : solo ? "Solo atelier" : "Porcelain studios", farm ? "Synthetic herd · 4 cows and 2 bulls" : "Synthetic collection · 4 commissions")}
 <div class="row">${phase() < 2 ? b(solo ? "Team view" : "Solo view", "mode", solo ? "enterprise" : "solo") : ""}
 ${!solo && phase() === 0 ? `<select id="site" aria-label="Site">${options(sites, sites[p.site])}</select>` : ""}</div></div>
 <div class="map-grid"><div class="stack"><div class="scene"><img alt="${farm ? "Farmhouse, pens and pasture" : "Sketch wall and workstations"}" src="/${pic}.svg">
 ${spots.map((s, i) => pin(s, positions[i], office ? "office" : "station", office ? i : (farm ? [0, 4, 5] : [0, 1, 3])[i] % p.places.length, false)).join("")}
 ${office ? "" : records[p.kind].map((name, i) => pin(name, coords[i], "lookup", subject(i), subject(i) === p.subject, "animal")).join("")}</div>
 <div class="row">${view.stations.map((s, i) => b(s, "station", i, "station " + (i === p.station ? "active" : ""))).join("")}</div>
 ${office ? `<section class="sheet stack"><h2>Lot traceability</h2><div class="flow">${["Animal record", "Lot & inspection", "Sale agreement", "Invoice"].map((v, i) => `<div class="item">${tag("0" + (i + 1))}<b>${v}</b></div>`).join(" → ")}</div><div class="row">${records.farm.map((s, i) => b(s, "lookup", subject(i), "station")).join("")}</div></section>` : ""}
 ${hero()}<div class="row">${next()}${go("Manage crew", "staff")}</div></div>
 <aside class="stack">${record()}<section class="sheet stack">${tag(sites[p.site] + " · " + p.places[p.station])}
 <strong>${office ? "Accounts · Sales · CRM" : farm ? "Owner & farm manager" : solo ? "One artist" : p.roles.length + " active roles"}</strong>
 <small>Site previews share a synthetic dataset. A new workspace has its own notes and grants.</small></section></aside></div>`;
}
function gallery() {
  if (!catalog) return "Loading local inventory…";
  return (
    title(
      "Herdr gallery",
      "Discovery scores rank product fit. Only reviewed entries have implementation notes. No third-party mod runs from this gallery.",
    ) +
    `<section class="sheet"><div class="row query"><input aria-label="Search gallery" id="q" placeholder="Find a tool or project…" value="${esc(query)}">
 ${[
   ["role", ["all", ...Object.keys(catalog.meta.roles)], role],
   ["level", ["all", "source", "recipe", "index"], level],
   ["type", ["all", "mod", "layout"], type],
 ]
   .map(([id, a, v]) => `<label>${id}<select id="${id}">${options(a, v)}</select></label>`)
   .join("")}</div><div id="results"></div></section>`
  );
}
function results() {
  if (!catalog || !$("#results")) return;
  const filtered = catalog.items.filter(
    (x) =>
      (type === "all" || x.type === type) &&
      (level === "all" || x.review === level) &&
      (role === "all" || x.roles.includes(role)) &&
      [x.repo, x.title, x.description, x.note].join(" ").toLowerCase().includes(query.toLowerCase()),
  );
  $("#results").innerHTML =
    `<div class="stack"><div class="row between"><b>${filtered.length} of ${catalog.items.length} entries</b><div class="row">${page ? b("Previous", "page", -1) : ""}Page ${page + 1}${(page + 1) * 12 < filtered.length ? b("Next", "page", 1) : ""}</div></div><div class="grid">
 ${filtered
   .slice(page * 12, page * 12 + 12)
   .map(
     (x) => `<article class="item">
 <div class="row between">${chip(x.type + " · " + x.review, "")}${chip("Fit " + x.score, "ok")}</div>
 <h2>${esc(x.title)}</h2><small>${esc(x.repo)}</small><p>${esc(x.description.slice(0, 230))}</p>
 <div class="row">${x.roles.map((a) => chip(a, "")).join("")}</div>${x.note ? '<p class="line">' + esc(x.note) + "</p>" : ""}
 <small>Review flags · ${esc(x.flags.join(", ") || "None listed")}</small>
 ${x.url.startsWith("https://github.com/") ? `<a rel="noreferrer" target="_blank" href="${esc(x.url)}">Open recipe →</a>` : ""}</article>`,
   )
   .join("")}</div></div>`;
}
let coverageData = null;
async function coverageLoad(scope) {
  const r = await fetch("/coverage/" + scope);
  if (!r.ok) throw Error("Select Vote and reload to review these fixtures.");
  coverageData = await r.json();
}
function coverage() {
  const d = coverageData;
  if (!d || p.id !== "vote") return title("Choose the Vote workspace for this review.");
  const items = [...d.review].sort((x, y) => Number(x.state === "missing") - Number(y.state === "missing"));
  const open = (t) =>
    p.status === "discovery" &&
    d.crew === "vote" &&
    t.state !== "observed" &&
    !p.roles.some((r) => r.mission.startsWith(t.id + " ·"));
  const list = items.map(
    (
      t,
    ) => `<article class="item"><div class="row between">${tag(t.id + " / " + t.priority)}${chip(t.state, { observed: "pass", conflict: "blocked", gap: "missing", stale: "blocked" }[t.state] || "")}</div><h3>${esc(t.capability)}</h3><b>${esc(t.reviewer)}</b><p>${esc(t.request)}</p>
 <small>${esc(t.evidence.join(" · ") || "No source recorded")}</small>${open(t) ? b("Assign reviewer", "hire", t.id, "station") : ""}</article>`,
  );
  return (
    title(
      "Security coverage",
      "52 capabilities from Planeo’s security study. Counts show evidence availability. Compliance requires separate assessment.",
    ) +
    `<div class="row between"><div class="row">${["vote", "boutique"].map((s) => b(s === "vote" ? "Vote" : "Boutique", "scope", s, d.crew === s ? "active" : "")).join("")}</div><small>Recorded ${d.as_of} · ${d.max_age_days}-day window</small></div>
 <div class="row">${Object.entries(d.summary)
   .map(([key, n]) => chip(n + " " + key, ""))
   .join("")}</div>
 <div class="sheet stack">${d.crew === "boutique" ? "Boutique is a comparison fixture. Its findings cannot be delegated into Vote." : p.status === "discovery" ? "Assign an unresolved item to add a manual review before the Vote specialists. Hiring grants no tools." : "To assign a review, capture a Vote interview before drafting the architecture."}
 <div>${d.crew === "vote" ? next() : ""}</div></div><div class="grid">${list.slice(0, 4).join("")}</div>
 <details class="sheet"><summary>All remaining capabilities (${items.length - 4})</summary><div class="grid">${list.slice(4).join("")}</div></details>`
  );
}

async function navigate(v) {
  tab = v;
  historyReplace();
  window.scrollTo(0, 0);
  if (tab === "coverage" && p.id === "vote") await coverageLoad("vote");
  if (tab === "catalog" && !catalog) catalog = await (await fetch("/catalog")).json();
  shell();
}
function historyReplace() {
  window.history.replaceState(null, "", "#" + tab);
}
async function send(op, data = {}) {
  if (busy) return;
  busy = true;
  try {
    const body = {
      threadId: p.id,
      runId: crypto.randomUUID(),
      messages: op === "ask" ? [{ id: crypto.randomUUID(), role: "user", content: data.text }] : [],
      forwardedProps: { op, ...data, rev: p.rev },
    };
    const res = await fetch("/ag-ui", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Planeo": nonce },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw Error((await res.json()).error || "Unable to update. Reload the workspace.");
    const events = (await res.text())
      .split("\n")
      .filter((s) => s.startsWith("data: "))
      .map((s) => JSON.parse(s.slice(6)));
    if (events.at(-1).type !== "RUN_FINISHED") throw Error("Incomplete event sequence");
    p = events.find((e) => e.type === "STATE_SNAPSHOT").snapshot;
    view = events.find((e) => e.type === "ACTIVITY_SNAPSHOT").content;
    const dest = {
      hire: "staff",
      switch: "home",
      create: "home",
      design: "design",
      interview: "design",
      approve_design: "board",
      run: "home",
      remediate: "board",
      signoff: "evidence",
    }[op];
    if (dest) await navigate(dest);
    else shell();
  } catch (e) {
    toast(e.message);
  } finally {
    busy = false;
  }
}
document.addEventListener("submit", (e) => {
  e.preventDefault();
  send(e.target.dataset.op, Object.fromEntries(new FormData(e.target)));
});
document.addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-action]");
  if (!btn || busy) return;
  const { action: a, v } = btn.dataset;
  if (a === "go") return navigate(v);
  if (a === "scope") {
    coverageLoad(v)
      .then(shell)
      .catch((e) => toast(e.message));
    return;
  }
  if (a === "page") {
    page += +v;
    results();
    window.scrollTo(0, 0);
    return;
  }
  if (a === "office") {
    if (!p.sample) return toast("Select an animal record below the office first.");
    document.querySelector("select[name=event]").value = ["Invoice", "Sale", "Trace lot"][v];
    document.querySelector("input[name=detail]").focus();
    return;
  }
  if (a === "lookup" && !p.grant) return toast("Enable scoped reads before selecting a record.");
  send(
    a,
    {
      hire: { code: v },
      switch: { id: v },
      mode: { mode: v },
      station: { station: +v },
      advance: { task: v },
      grant: { role: v },
      lookup: { subject: v },
      ask: { text: v },
    }[a],
  );
});
document.addEventListener("input", (e) => {
  if (e.target.id === "q") {
    query = e.target.value;
    page = 0;
    results();
  }
});
document.addEventListener("change", (e) => {
  if (e.target.id === "site") return send("site", { site: e.target.selectedIndex });
  if (["role", "level", "type"].includes(e.target.id)) {
    role = $("#role").value;
    level = $("#level").value;
    type = $("#type").value;
    page = 0;
    results();
  }
});
p = await (await fetch("/state")).json();
nonce = p.nonce;
if (tab === "coverage" && p.id === "vote") await coverageLoad("vote");
if (tab === "catalog") catalog = await (await fetch("/catalog")).json();
await send("read");
