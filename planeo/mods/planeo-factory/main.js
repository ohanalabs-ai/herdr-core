import { View, div, image } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { agents, spaces, focused, run } from "herdr";

const origin = "http://127.0.0.1:43975";
const mint = "#acf1c6",
  dim = "#a0b9b6",
  ink = "#122528";
const text = (s, c = dim, size = 12) => div().text_color(c).text_size(size).child(s);
const row = () => h_flex().gap(8).items_center();
const action = (key, label, click, active = false) =>
  row()
    .id(key)
    .px(11)
    .h(30)
    .rounded(7)
    .bg(active ? "#285846" : "#233c40")
    .text_color(active ? mint : "#dfeceb")
    .cursor_pointer()
    .on_click(click)
    .child(label);
const link = (id, title) => action("url-" + id, title, (_, cx) => cx.open_url(origin + "/#" + id));
const states = { blocked: "#ffb27d", ready: mint, done: mint, working: "#82caea", review: "#ead1ff" };

export default class PlaneoFactory extends View {
  init(props, cx) {
    this.message = "";
    this.reload(cx);
    cx.timer.every(2400, (cx) => this.reload(cx));
  }
  reload(cx, op, fields) {
    if (this.busy) return;
    this.busy = true;
    cx.spawn(async (ctx) => {
      try {
        if (op) {
          const p = this.state;
          const r = await fetch(origin + "/ag-ui", {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-Planeo": p.nonce },
            body: JSON.stringify({
              threadId: p.id,
              runId: "herdr-" + Date.now(),
              messages: [],
              forwardedProps: { op, rev: p.rev, ...fields },
            }),
          });
          if (!r.ok) throw Error((await r.json()).error || "Reload and try again");
          await r.text();
        }
        const res = await fetch(origin + "/state");
        if (!res.ok) throw Error("State unavailable");
        const next = await res.json();
        if (this.state?.id !== next.id) {
          const dest = spaces().find((s) => s.name === "planeo-" + next.id);
          if (dest && !dest.active) run("space.select", { id: dest.id });
        }
        this.state = next;
        this.message = "";
      } catch (e) {
        this.message = String(e).slice(0, 60);
        this.state = null;
      } finally {
        this.busy = false;
        ctx.notify();
      }
    });
  }
  render() {
    const p = this.state;
    const box = v_flex().size_full().bg(ink).p(16).gap(11).text_color("#eff8f3").text_size(13);
    box.child(
      row()
        .child(text("planeo", mint, 22))
        .child(div().flex_1())
        .child(text("HERDR   /   LOCAL LAB")),
    );
    if (!p)
      return box
        .child(text(this.message || "Connecting…", "#ffbd87"))
        .child(text("Start the Planeo server on 127.0.0.1:43975"))
        .child(link("home", "Open desk"));
    const select = row();
    for (const [i, a] of [
      ...p.profiles.slice(0, 3),
      ...p.profiles.slice(3).filter((a) => a.id === p.id),
    ].entries()) {
      select.child(
        action(
          "profile-" + i,
          a.title.split(" · ")[0].slice(0, 10),
          (_, cx) => this.reload(cx, "switch", { id: a.id }),
          p.id === a.id,
        ),
      );
    }
    box.child(select).child(
      row()
        .child(text(p.title.slice(0, 33), "#ffffff", 18))
        .child(div().flex_1())
        .child(text(p.status.toUpperCase(), states[p.status] || mint)),
    );
    const brief = v_flex()
      .rounded(9)
      .gap(5)
      .p(12)
      .bg("#193e35")
      .child(text("DISTINGUISHED ENGINEER   /   BRIEF", mint, 11))
      .child(text(p.brief.slice(0, 180), "#f4fff5", 14));
    box.child(brief);
    if (p.kind === "farm" || p.kind === "art") {
      const pic =
        p.kind === "farm" ? (p.station === 5 ? "office" : "farm") : p.mode === "solo" ? "solo" : "art";
      box.child(
        image("mods/planeo-factory/" + pic + ".svg")
          .w(422)
          .h(236),
      );
      if (p.kind === "farm") {
        box.child(
          row()
            .child(
              action(
                "herd",
                "Pasture",
                (_, cx) => this.reload(cx, "station", { station: 0 }),
                pic === "farm",
              ),
            )
            .child(
              action(
                "office",
                "Office",
                (_, cx) => this.reload(cx, "station", { station: Math.min(5, p.places.length - 1) }),
                pic === "office",
              ),
            )
            .child(link("access", p.grant ? "Select record" : "Data access")),
        );
      } else box.child(row().child(link("home", "Studio & collection")).child(link("access", "Data access")));
      box.child(
        text(
          p.roles
            .map((r) => r.name)
            .join("  /  ")
            .slice(0, 110),
        ),
      );
    } else {
      if (p.kind === "custom") {
        const stations = row();
        for (const [i, name] of p.places.slice(0, 4).entries())
          stations.child(
            action(
              "station-" + i,
              name.slice(0, 10),
              (_, cx) => this.reload(cx, "station", { station: i }),
              i === p.station,
            ),
          );
        box.child(stations);
      }
      if (p.requirement)
        box.child(text(p.requirement.id + "    " + p.requirement.problem.slice(0, 95), "#d9ebe3", 13));
      box.child(
        row()
          .child(text("ASSIGNMENTS"))
          .child(div().flex_1())
          .child(text(p.tasks.length + " TASKS")),
      );
      for (const [i, r] of (p.tasks.length ? p.tasks : p.roles).slice(0, 5).entries()) {
        const st = r.state || "available";
        box.child(
          row()
            .h(39)
            .bg("#1c3537")
            .px(10)
            .rounded(7)
            .child(text(r.owner ? r.id : "0" + (i + 1), dim, 11))
            .child((r.owner || r.name).slice(0, 28))
            .child(div().flex_1())
            .child(text(st.toUpperCase(), states[st] || dim, 11)),
        );
      }
      if (p.report)
        box.child(
          row()
            .child(text(p.report.checks.filter((x) => x.status === "pass").length + " / 7 checks", mint, 14))
            .child(
              text(
                p.verified ? "7 signed handoffs verified" : "Invalid report",
                p.verified ? mint : "#ffbd87",
                14,
              ),
            ),
        );
      box.child(
        row()
          .child(link("interview", "Interview"))
          .child(link("design", "Architecture"))
          .child(link("evidence", "Evidence")),
      );
    }
    box.child(
      row()
        .child(link("board", "Board"))
        .child(link("staff", "Crew"))
        .child(link("desk", "Ask lead"))
        .child(link("new", "+ View")),
    );
    const here = spaces().find((s) => s.active);
    const right = spaces().find((s) => s.name === "planeo-" + p.id);
    if (!right?.active) {
      return box.child(
        right
          ? action("match", "Show matching terminals", () => run("space.select", { id: right.id }))
          : text("Provision this crew to attach terminals.", "#ffbd87"),
      );
    }
    const active = agents().filter((a) => a.space === here?.id);
    box.child(
      text("TERMINAL SIGNALS   /   " + (here?.name || "No space") + "   /   " + active.length + " reporting"),
    );
    const signals = row();
    for (const a of active.slice(0, 5))
      signals.child(
        action("focus-" + a.address, a.address + " " + a.status.slice(0, 4), () =>
          run("agent.focus", { terminal: a.address }),
        ),
      );
    const f = focused();
    if (f?.terminal)
      box.child(
        row()
          .child(
            action("shell", "Open shell below " + f.terminal, () =>
              run("pane.split", { direction: "down", pane: f.pane }),
            ),
          )
          .child(link("catalog", "Gallery")),
      );
    return box.child(signals);
  }
}
