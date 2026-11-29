/* SciCalc Learn tab: step-by-step explanations and practice problems.
   All the maths happens in the Python engine (learn_* methods); this file only builds the screen and keeps the score. */
(function () {
  "use strict";

  const KEY = "scicalc.learn";
  const LEVELS = [["1", "Easy"], ["2", "Medium"], ["3", "Hard"]];
  let api = null, root = null, built = false, topics = null;
  let ui = {};
  let st = { mode: "explain", eTopic: "derivative", pTopic: "linear", level: 1, solved: 0, tried: 0, streak: 0, best: 0 };
  let cur = null;                       // the problem on the screen: { topic, level, seed, checked, done }

  function load() {
    try {
      const o = JSON.parse(api.store.get(KEY) || "null");
      if (o && typeof o === "object") Object.keys(st).forEach(function (k) { if (typeof o[k] === typeof st[k]) st[k] = o[k]; });
    } catch (e) { /* first visit */ }
  }
  function save() { api.store.set(KEY, JSON.stringify(st)); }

  function pressed(group, value) {
    group.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.v === String(value))); });
  }
  function segment(options, current, onPick) {
    const s = api.el("div", { class: "seg" });
    options.forEach(function (o) {
      s.appendChild(api.el("button", { type: "button", text: o[1], "data-v": String(o[0]), "aria-pressed": String(String(o[0]) === String(current)), onclick: function () { onPick(o[0]); } }));
    });
    return s;
  }
  function fill(select, rows, current) {
    select.textContent = "";
    rows.forEach(function (r) {
      const o = document.createElement("option");
      o.value = r.key; o.textContent = r.label;
      select.appendChild(o);
    });
    select.value = current;
    if (select.value !== current && rows.length) select.value = rows[0].key;
  }

  /* ------------------------------------------------------------------ explain */
  function explain() {
    const topic = ui.eTopic.value, text = ui.eInput.value.trim();
    if (!text) { ui.eOut.textContent = ""; ui.eOut.hidden = true; ui.eErr.textContent = "Type something to explain."; return; }
    ui.eErr.textContent = "";
    api.engine.call("learn_explain", topic, text).then(function (r) {
      if (r && r.ok) { ui.eOut.textContent = r.text; ui.eOut.hidden = false; ui.eErr.textContent = ""; }
      else { ui.eOut.hidden = true; ui.eErr.textContent = (r && r.error ? r.error + ": " : "") + (r && r.detail || "something went wrong"); }
    });
  }
  function explainTopicChanged() {
    const t = topics.explain.filter(function (x) { return x.key === ui.eTopic.value; })[0];
    if (!t) return;
    st.eTopic = t.key; save();
    ui.eInput.placeholder = "Type " + t.hint;
    ui.eTry.textContent = "Try: " + t.example;
    ui.eTry.dataset.example = t.example;
    ui.eOut.hidden = true; ui.eErr.textContent = "";
  }

  /* ------------------------------------------------------------------ practice */
  function score() {
    ui.score.textContent = st.tried ? "Solved " + st.solved + " of " + st.tried + " · streak " + st.streak + " · best streak " + st.best : "Your score appears here.";
  }
  function feedback(text, kind) {
    ui.fb.textContent = text; ui.fb.className = "feedback" + (kind ? " " + kind : "");
  }
  function newProblem() {
    const seed = 1 + Math.floor(Math.random() * 999999);
    const topic = ui.pTopic.value, level = st.level;
    api.engine.call("learn_problem", topic, level, seed).then(function (r) {
      if (!r || !r.ok) { feedback((r && r.detail) || "Could not make a problem.", "bad"); return; }
      cur = { topic: topic, level: level, seed: seed, checked: false, done: false };
      ui.problem.textContent = r.problem; ui.hintText = r.hint;
      ui.answer.value = ""; ui.answer.disabled = false; ui.check.disabled = false;
      ui.hint.disabled = false; ui.hint.textContent = "Hint"; ui.sol.disabled = false;
      ui.next.hidden = true; ui.solOut.hidden = true; ui.hintOut.hidden = true;
      feedback("", "");
      ui.card.hidden = false;
      ui.answer.focus({ preventScroll: true });
    });
  }
  function check() {
    if (!cur) return;
    const answer = ui.answer.value;
    api.engine.call("learn_check", cur.topic, cur.level, cur.seed, answer).then(function (r) {
      if (!r || !r.ok) { feedback((r && r.detail) || "Could not check that.", "bad"); return; }
      if (!answer.trim()) { feedback(r.message, "bad"); return; }
      if (!cur.checked) { cur.checked = true; st.tried += 1; if (!r.correct) st.streak = 0; }
      if (r.correct && !cur.done) {
        cur.done = true; st.solved += 1; st.streak += 1; st.best = Math.max(st.best, st.streak);
      }
      feedback((r.correct ? "✓ " : "✗ ") + r.message, r.correct ? "ok" : "bad");
      if (r.correct) { ui.next.hidden = false; ui.answer.disabled = true; ui.check.disabled = true; ui.next.focus({ preventScroll: true }); }
      save(); score();
    });
  }
  function showHint() {
    ui.hintOut.textContent = ui.hintText || "Think about which rule or method applies."; ui.hintOut.hidden = false;
  }
  function showSolution() {
    if (!cur) return;
    api.engine.call("learn_solution", cur.topic, cur.level, cur.seed).then(function (r) {
      if (!r || !r.ok) { feedback((r && r.detail) || "Could not show the solution.", "bad"); return; }
      if (!cur.checked) { cur.checked = true; st.tried += 1; st.streak = 0; save(); score(); }
      ui.solOut.textContent = "Answer: " + r.answer + "\n\n" + r.steps; ui.solOut.hidden = false;
      ui.next.hidden = false;
    });
  }

  /* ------------------------------------------------------------------ build */
  function build() {
    const el = api.el;
    root.textContent = "";
    ui.modeSeg = segment([["explain", "Explain"], ["practice", "Practice"]], st.mode, function (v) { st.mode = v; save(); pressed(ui.modeSeg, v); showMode(); });

    ui.eTopic = el("select", { "aria-label": "What to explain" });
    ui.eInput = el("input", { type: "text", autocomplete: "off", autocapitalize: "off", spellcheck: "false", "aria-label": "Expression to explain", class: "learn-input" });
    ui.eTry = el("button", { type: "button", class: "btn learn-try", onclick: function () { ui.eInput.value = ui.eTry.dataset.example || ""; explain(); } });
    ui.eErr = el("p", { class: "feedback bad", role: "alert" });
    ui.eOut = el("pre", { class: "steps", hidden: "" });
    ui.eInput.addEventListener("keydown", function (e) { if (e.key === "Enter") explain(); });
    ui.eTopic.addEventListener("change", explainTopicChanged);
    ui.explain = el("div", {}, [
      el("p", { class: "hint", text: "Pick a topic and type your own example. SciCalc shows the rules it uses, step by step. Angles are in radians." }),
      el("div", { class: "row" }, [ui.eTopic]),
      el("div", { class: "row" }, [ui.eInput, el("button", { type: "button", class: "btn primary", text: "Show steps", onclick: explain })]),
      el("div", { class: "row" }, [ui.eTry]), ui.eErr, ui.eOut
    ]);

    ui.pTopic = el("select", { "aria-label": "Practice topic" });
    ui.levelSeg = segment(LEVELS, st.level, function (v) { st.level = parseInt(v, 10); save(); pressed(ui.levelSeg, v); });
    ui.problem = el("p", { class: "problem" });
    ui.answer = el("input", { type: "text", autocomplete: "off", autocapitalize: "off", spellcheck: "false", "aria-label": "Your answer", placeholder: "Your answer", class: "learn-input" });
    ui.answer.addEventListener("keydown", function (e) { if (e.key === "Enter") check(); });
    ui.check = el("button", { type: "button", class: "btn primary", text: "Check", onclick: check });
    ui.hint = el("button", { type: "button", class: "btn", text: "Hint", onclick: showHint });
    ui.sol = el("button", { type: "button", class: "btn", text: "Show solution", onclick: showSolution });
    ui.next = el("button", { type: "button", class: "btn primary", text: "Next problem", onclick: newProblem, hidden: "" });
    ui.fb = el("p", { class: "feedback", role: "status" });
    ui.hintOut = el("p", { class: "hintbox", hidden: "" });
    ui.solOut = el("pre", { class: "steps", hidden: "" });
    ui.card = el("div", { class: "problemcard", hidden: "" }, [
      ui.problem,
      el("div", { class: "row" }, [ui.answer, ui.check]),
      ui.fb,
      el("div", { class: "row" }, [ui.hint, ui.sol, ui.next]),
      ui.hintOut, ui.solOut
    ]);
    ui.score = el("p", { class: "hint score" });
    ui.practice = el("div", {}, [
      el("p", { class: "hint", text: "Answers are marked by their value, so 2x+2 and 2(x+1) are both right. Write powers as x^2 and products as 2*x (or 2x)." }),
      el("div", { class: "row" }, [ui.pTopic]),
      el("div", { class: "row" }, [ui.levelSeg, el("button", { type: "button", class: "btn primary", text: "New problem", onclick: newProblem })]),
      ui.card, ui.score
    ]);
    ui.pTopic.addEventListener("change", function () { st.pTopic = ui.pTopic.value; save(); newProblem(); });

    root.appendChild(el("div", { class: "learn" }, [ui.modeSeg, ui.explain, ui.practice]));
    fill(ui.eTopic, topics.explain, st.eTopic);
    fill(ui.pTopic, topics.practice, st.pTopic);
    explainTopicChanged(); score(); showMode();
  }
  function showMode() {
    ui.explain.hidden = st.mode !== "explain";
    ui.practice.hidden = st.mode !== "practice";
  }

  window.SciLearn = {
    init: function (opts) { api = opts; root = document.getElementById("tab-learn"); load(); },
    show: function () {
      if (built || !api) return;
      api.engine.call("learn_topics").then(function (r) {
        if (!r || !r.ok) { root.textContent = "The Learn tab could not start."; return; }
        topics = r; built = true; build();
      });
    }
  };
}());
