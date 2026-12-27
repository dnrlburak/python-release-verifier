const form = document.querySelector("#claim");
const result = document.querySelector("#result");
const decision = document.querySelector("#decision");
const explanation = document.querySelector("#explanation");
const links = document.querySelector("#links");
const details = document.querySelector("#details");
const trace = document.querySelector("#trace");
const submit = form.querySelector("button[type=submit]");

document.querySelectorAll("button[data-feature]").forEach(button => {
  button.addEventListener("click", () => {
    form.elements.feature.value = button.dataset.feature;
    form.elements.version.value = button.dataset.version;
    form.requestSubmit();
  });
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  if (submit.disabled) return;
  submit.disabled = true;
  result.hidden = false;
  result.dataset.decision = "";
  decision.textContent = "Checking evidence…";
  explanation.textContent = "";
  links.hidden = true;
  details.hidden = true;
  trace.replaceChildren();
  try {
    const response = await fetch("/api/verify", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify(Object.fromEntries(new FormData(form)))
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Request failed.");
    decision.textContent = {supported:"Supported", refuted:"Refuted",
      insufficient_evidence:"Insufficient evidence"}[data.decision];
    result.dataset.decision = data.decision;
    explanation.textContent = data.explanation;
    if (data.source_url) {
      document.querySelector("#source").href = data.source_url;
      document.querySelector("#pep").href = data.detail_url;
      links.hidden = false;
    }
    for (const step of data.trace) {
      const item = document.createElement("li");
      const best = step.best ? ` · best ${step.best} (score ${step.relevance})` : "";
      item.textContent = `${step.stage} · ${step.retrieved.join(", ") || "no candidates"}${best}`;
      trace.append(item);
    }
    details.hidden = false;
  } catch (error) {
    decision.textContent = "Could not verify claim";
    explanation.textContent = error.message;
  } finally {
    submit.disabled = false;
  }
});
