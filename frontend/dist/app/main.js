import { PythonApiAdapter } from "../adapters/PythonApiAdapter.js";
import { renderShell } from "../components/layout.js";
import { renderOverview } from "../pages/Overview.js";
import { renderWorkloadMapping } from "../pages/WorkloadMapping.js";
import { renderCalibration } from "../pages/Calibration.js";
import { renderRiskIntelligence } from "../pages/RiskIntelligence.js";
import { renderDiagnostics } from "../pages/Diagnostics.js";
import { renderEvidenceReport } from "../pages/EvidenceReport.js";
const dataAdapter = new PythonApiAdapter();
const evidenceAdapter = dataAdapter;
const root = document.querySelector("#app");
if (!root)
    throw new Error("Application root #app was not found.");
let activePage = "overview";
let evidenceDocument;
let evidenceError;
let evidenceLoading = false;
let renderSequence = 0;
function currentRoute() {
    const route = window.location.hash.replace(/^#\/?/, "").split("?")[0];
    const known = ["overview", "workloads", "calibration", "risk", "diagnostics", "evidence"];
    return known.includes(route) ? route : "overview";
}
async function render() {
    const sequence = ++renderSequence;
    activePage = currentRoute();
    let content = "";
    try {
        switch (activePage) {
            case "overview": {
                const snapshot = await dataAdapter.getOverview();
                content = renderOverview(snapshot);
                break;
            }
            case "workloads":
                content = renderWorkloadMapping(await dataAdapter.getWorkloads());
                break;
            case "calibration":
                content = renderCalibration(await dataAdapter.getCalibration());
                break;
            case "risk":
                content = renderRiskIntelligence(await dataAdapter.getRiskAssessments());
                break;
            case "diagnostics":
                content = renderDiagnostics(await dataAdapter.getDiagnostics());
                break;
            case "evidence":
                content = renderEvidenceReport(evidenceDocument, evidenceError, evidenceLoading);
                break;
        }
    }
    catch (error) {
        const message = error instanceof Error ? error.message : "An unexpected frontend error occurred.";
        content = `<section class="fatal-state"><h1>Something went wrong</h1><p>${message.replaceAll("<", "&lt;").replaceAll(">", "&gt;")}</p><button class="button button--secondary" data-action="retry">Try again</button></section>`;
    }
    if (sequence !== renderSequence)
        return;
    root.innerHTML = renderShell(activePage, content);
    document.title = `${activePage === "overview" ? "Overview" : activePage[0].toUpperCase() + activePage.slice(1)} · Q-SHIELD 2.1`;
}
function goTo(page) {
    if (window.location.hash === `#/${page}`) {
        void render();
    }
    else {
        window.location.hash = `/${page}`;
    }
}
async function handleFile(file) {
    evidenceError = undefined;
    evidenceLoading = true;
    goTo("evidence");
    try {
        evidenceDocument = await evidenceAdapter.uploadEvidence(file);
        evidenceError = undefined;
    }
    catch (error) {
        evidenceError = error instanceof Error ? error.message : "The file could not be inspected.";
    }
    finally {
        evidenceLoading = false;
    }
    goTo("evidence");
}
root.addEventListener("click", (event) => {
    const target = event.target;
    if (!(target instanceof Element))
        return;
    const routeLink = target.closest("[data-route]");
    if (routeLink) {
        event.preventDefault();
        const route = routeLink.dataset.route;
        if (route)
            goTo(route);
        root.querySelector(".sidebar")?.classList.remove("sidebar--open");
        root.querySelector(".mobile-scrim")?.classList.remove("is-visible");
        return;
    }
    const actionButton = target.closest("[data-action]");
    if (actionButton) {
        const action = actionButton.dataset.action;
        if (action === "load-sample") {
            evidenceError = undefined;
            evidenceLoading = true;
            goTo("evidence");
            void evidenceAdapter.loadBundledSample().then((doc) => {
                evidenceDocument = doc;
            }).catch((error) => {
                evidenceError = error instanceof Error ? error.message : "The fixture could not be loaded.";
            }).finally(() => {
                evidenceLoading = false;
                goTo("evidence");
            });
        }
        else if (action === "export-json" && evidenceDocument) {
            void evidenceAdapter.exportCurrent("json").catch((error) => { evidenceError = error instanceof Error ? error.message : "JSON export failed."; goTo("evidence"); });
        }
        else if (action === "export-csv" && evidenceDocument) {
            void evidenceAdapter.exportCurrent("csv").catch((error) => { evidenceError = error instanceof Error ? error.message : "CSV export failed."; goTo("evidence"); });
        }
        else if (action === "retry") {
            evidenceError = undefined;
            void evidenceAdapter.getCurrentEvidence().then((doc) => { evidenceDocument = doc; }).catch((error) => { evidenceError = error instanceof Error ? error.message : "The local Python API could not be reached."; }).finally(() => { void render(); });
        }
        return;
    }
    if (target.closest("#choose-file")) {
        root.querySelector("#evidence-file")?.click();
        return;
    }
    if (target.closest("#mobile-menu")) {
        root.querySelector(".sidebar")?.classList.toggle("sidebar--open");
        root.querySelector(".mobile-scrim")?.classList.toggle("is-visible");
        return;
    }
    if (target.closest("#mobile-scrim")) {
        root.querySelector(".sidebar")?.classList.remove("sidebar--open");
        root.querySelector(".mobile-scrim")?.classList.remove("is-visible");
        return;
    }
    if (target.closest("#dropzone") && !(target instanceof HTMLButtonElement) && !(target instanceof HTMLInputElement)) {
        root.querySelector("#evidence-file")?.click();
    }
});
root.addEventListener("change", (event) => {
    const target = event.target;
    if (target instanceof HTMLInputElement && target.id === "evidence-file") {
        const file = target.files?.[0];
        if (file)
            void handleFile(file);
    }
});
root.addEventListener("keydown", (event) => {
    const target = event.target;
    if (target instanceof HTMLElement && target.id === "dropzone" && (event.key === "Enter" || event.key === " ")) {
        event.preventDefault();
        root.querySelector("#evidence-file")?.click();
    }
});
root.addEventListener("dragover", (event) => {
    if (activePage !== "evidence")
        return;
    const target = event.target;
    if (target instanceof Element && target.closest("#dropzone")) {
        event.preventDefault();
        root.querySelector("#dropzone")?.classList.add("is-dragging");
    }
});
root.addEventListener("dragleave", (event) => {
    const target = event.target;
    if (target instanceof Element && target.closest("#dropzone"))
        root.querySelector("#dropzone")?.classList.remove("is-dragging");
});
root.addEventListener("drop", (event) => {
    const target = event.target;
    if (activePage !== "evidence" || !(target instanceof Element) || !target.closest("#dropzone"))
        return;
    event.preventDefault();
    root.querySelector("#dropzone")?.classList.remove("is-dragging");
    const file = event.dataTransfer?.files[0];
    if (file)
        void handleFile(file);
});
window.addEventListener("hashchange", () => { void render(); });
async function bootstrap() {
    try {
        evidenceDocument = await evidenceAdapter.getCurrentEvidence();
    }
    catch (error) {
        evidenceError = error instanceof Error ? error.message : "The local Python API could not be reached.";
    }
    await render();
}
void bootstrap();
