"use strict";

const { role, requirements, samples } = ROLE_MATCH;
const skills = Object.keys(requirements);
const byId = id => document.getElementById(id);
const percent = score => (score * 100).toFixed(1) + "%";
const labels = { strong: "Strong", partial: "Partial", weak: "Weak", missing: "Gap" };
let sample = samples[0];
let selected = skills[0];
let filter = "all";
let visible = skills;
let identity = 0;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function statusTag(item) {
  return element("span", labels[item.status], "status " + item.status);
}

function highlighted(line, term) {
  const fragment = document.createDocumentFragment();
  const offset = term ? line.toLowerCase().indexOf(term) : -1;
  if (offset < 0) {
    fragment.append(line);
  } else {
    const end = offset + term.length;
    fragment.append(line.slice(0, offset), element("mark", line.slice(offset, end)), line.slice(end));
  }
  return fragment;
}

function note(label, text, extra = "") {
  const node = element("p", undefined, "note " + extra);
  node.append(element("strong", label + " "), text);
  return node;
}

// Render a single requirement with its job wording and exact, one-based citation.
function showEvidence() {
  const req = requirements[selected];
  const item = sample.evidence[selected];
  const index = visible.indexOf(selected);
  byId("position").textContent = "Skill " + (index + 1) + " of " + visible.length;
  byId("prev").disabled = byId("next").disabled = visible.length === 1;
  const head = element("div", undefined, "skill-head");
  const heading = element("h2", req.name);
  heading.id = "skill";
  head.append(heading, statusTag(item));

  const job = element("p", undefined, "job");
  job.append(element("b", "Job description  "), "“" + req.quote + "”");
  const passage = element("div", undefined, "passage");
  if (item.line) {
    const quote = element("blockquote");
    quote.append(highlighted(sample.lines[item.line - 1], item.term));
    passage.append(element("p", "Work sample  /  Line " + item.line, "label"), quote);
  } else {
    passage.append(element("p", "No source line", "label"),
      element("blockquote", "This sample does not mention " + req.name + " or a recognized alias."));
  }

  const scoring = element("div", undefined, "calculation");
  const strength = element("div", undefined, "line-head");
  strength.append(element("h3", "Evidence strength"), element("strong", item.strength.toFixed(2) + " / 1"));
  scoring.append(strength);
  if (item.line) {
    const signals = element("ul", undefined, "signals");
    for (const reason of item.signals) {
      signals.append(element("li", reason[0].toUpperCase() + reason.slice(1)));
    }
    scoring.append(signals);
  }
  const credit = (item.strength * req.weight).toFixed(2);
  scoring.append(element("p", req.weight.toFixed(2) + " weight × " + item.strength.toFixed(2) +
    " strength = " + credit + " points", "math"));
  const why = req.why[0].toUpperCase() + req.why.slice(1) + ".";
  scoring.append(note("Weight rationale", why + (req.years ? " The score cannot verify years of experience." : "")));

  for (const flag of sample.flags.filter(f => f.skill === selected)) {
    const reason = flag.reason.startsWith("expertise claim")
      ? "No other line describes work that supports this claim of expertise."
      : flag.reason + ".";
    scoring.append(note("Flag on line " + flag.line, reason, "flag"));
  }
  for (const suggestion of sample.suggestions.filter(s => s.skill === selected)) {
    const title = suggestion.kind === "adjacent" ? "Related line " + suggestion.line : "Review note";
    scoring.append(note(title, suggestion.text));
    if (suggestion.kind === "adjacent") {
      scoring.append(element("p", "“" + sample.lines[suggestion.line - 1] + "”", "note"));
    }
  }
  byId("content").replaceChildren(head, job, passage, scoring);
  byId("updates").textContent = [sample.title, percent(sample.coverage), req.name,
    labels[item.status], item.line ? "Line " + item.line : "No evidence"].join(". ");
}

function selectSkill(skill) {
  selected = skill;
  for (const button of byId("list").children) {
    button.setAttribute("aria-pressed", String(button.value === selected));
  }
  byId("picker").value = selected;
  showEvidence();
}

function filterSkills(group) {
  const groups = {
    all: skills,
    gaps: sample.gaps,
    flags: skills.filter(skill => sample.flags.some(flag => flag.skill === skill)),
  };
  filter = groups[group].length ? group : "all";
  visible = groups[filter];
  for (const button of byId("filters").children) {
    const key = button.dataset.filter;
    button.firstElementChild.textContent = groups[key].length;
    button.disabled = !groups[key].length;
    button.setAttribute("aria-pressed", String(filter === key));
  }
  byId("list").replaceChildren();
  byId("picker").replaceChildren();
  for (const skill of visible) {
    const req = requirements[skill];
    const item = sample.evidence[skill];
    const button = element("button", req.name);
    button.value = skill;
    button.append(statusTag(item));
    button.addEventListener("click", () => selectSkill(skill));
    byId("list").append(button);
    byId("picker").append(new Option(req.name + " · " + labels[item.status], skill));
  }
  selectSkill(visible.includes(selected) ? selected : visible[0]);
}

function compareIdentity() {
  const scores = sample.identityScores;
  const variant = identity ? "Header " + String.fromCharCode(64 + identity) : "Original";
  const result = scores[identity] === scores[0] ? "unchanged" : "changed";
  byId("comparison").textContent = variant + " · " + percent(scores[identity]) + (identity ? " · " + result : "");
}

function changeSample(next) {
  sample = next;
  for (const button of byId("samples").children) {
    button.setAttribute("aria-pressed", String(button.value === sample.title));
  }
  byId("coverage").textContent = percent(sample.coverage);
  byId("bar").replaceChildren();
  for (const skill of skills) {
    const item = sample.evidence[skill];
    const segment = element("span", undefined, item.status);
    segment.style.flex = String(requirements[skill].weight);
    const fill = element("i", undefined, "filled");
    fill.style.width = percent(item.strength);
    segment.append(fill);
    byId("bar").append(segment);
  }
  const matches = skills.length - sample.gaps.length;
  byId("summary").textContent = matches + " of " + skills.length + " matched  ·  " +
    sample.gaps.length + " gaps  ·  " + sample.flags.length + (sample.flags.length === 1 ? " flag" : " flags");
  filterSkills(filter);
  compareIdentity();
}

function showSource() {
  byId("source-title").textContent = sample.title;
  const item = sample.evidence[selected];
  byId("lines").replaceChildren();
  sample.lines.forEach((line, index) => {
    const li = element("li");
    li.append(highlighted(line, index + 1 === item.line ? item.term : null));
    byId("lines").append(li);
  });
  byId("source").showModal();
}

byId("role").textContent = role;
for (const example of samples) {
  const button = element("button", example.title);
  button.value = example.title;
  button.addEventListener("click", () => changeSample(example));
  byId("samples").append(button);
}
for (const button of byId("filters").children) {
  button.addEventListener("click", () => filterSkills(button.dataset.filter));
}
byId("picker").addEventListener("change", event => selectSkill(event.target.value));
for (const [id, delta] of [["prev", -1], ["next", 1]]) {
  byId(id).addEventListener("click", () => {
    const index = (visible.indexOf(selected) + delta + visible.length) % visible.length;
    selectSkill(visible[index]);
  });
}
byId("view").addEventListener("click", showSource);
byId("how").addEventListener("click", () => byId("method").showModal());
byId("swap").addEventListener("click", () => {
  identity = (identity + 1) % sample.identityScores.length;
  compareIdentity();
});
changeSample(sample);
