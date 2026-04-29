function getApiUrlFromStatusPage() {
  const el = document.querySelector(".progressBox[data-project-id]");
  if (!el) return null;
  const projectId = el.getAttribute("data-project-id");
  // Status URL pattern: /projects/<id>/status/
  return `/projects/${projectId}/api/status/`;
}

async function pollGenerationStatus() {
  const apiUrl = getApiUrlFromStatusPage();
  if (!apiUrl) return;

  const box = document.querySelector(".progressBox[data-project-id]");
  const statusText = document.querySelector("[data-status-text]");
  if (!box || !statusText) return;

  let lastStatus = null;
  while (true) {
    try {
      const res = await fetch(apiUrl, { credentials: "same-origin" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (data.status && data.status !== lastStatus) {
        statusText.textContent = (data.status || "").replace("_", " ").replace(/^\w/, (c) => c.toUpperCase());
        lastStatus = data.status;
      }

      if (data.status === "completed" && data.result_version_id) {
        const projectId = box.getAttribute("data-project-id");
        window.location.href = `/projects/${projectId}/versions/${data.result_version_id}/`;
        return;
      }

      if (data.status === "failed") {
        // Stop polling on error; UI already shows the error message on server render.
        return;
      }
    } catch (e) {
      // Keep polling; network glitches shouldn't block generation UX.
      console.warn("Status polling error:", e);
    }

    await new Promise((resolve) => setTimeout(resolve, 3000));
  }
}

function initVersionSelector() {
  const select = document.getElementById("versionSelector");
  if (!select) return;
  select.addEventListener("change", () => {
    const next = select.value;
    if (next) window.location.href = next;
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initVersionSelector();
  pollGenerationStatus();
});

