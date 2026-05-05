/**
 * app.js - Frontend Logic for Microscope Specimen Size Calculator
 * =================================================================
 * Handles form submission, image upload/preview, API calls,
 * result rendering, and history table management.
 */

(function () {
    "use strict";

    // ------------------------------------------------------------------
    // DOM References
    // ------------------------------------------------------------------
    const calcForm       = document.getElementById("calc-form");
    const calcBtn        = document.getElementById("calc-btn");
    const uploadArea     = document.getElementById("upload-area");
    const imageInput     = document.getElementById("image");
    const imagePreview   = document.getElementById("image-preview");
    const uploadPlaceholder = document.getElementById("upload-placeholder");
    const fileNameSpan   = document.getElementById("file-name");

    const resultPlaceholder = document.getElementById("result-placeholder");
    const resultContent  = document.getElementById("result-content");
    const resultHero     = document.getElementById("result-hero");
    const resultValue    = document.getElementById("result-value");
    const resultImageRow = document.getElementById("result-image-row");
    const resultImage    = document.getElementById("result-image");
    const step1          = document.getElementById("step1");
    const step2          = document.getElementById("step2");
    const step3          = document.getElementById("step3");
    const resultMeta     = document.getElementById("result-meta");

    const historyBody    = document.getElementById("history-body");
    const emptyState     = document.getElementById("empty-state");
    const filterInput    = document.getElementById("filter-input");
    const filterBtn      = document.getElementById("filter-btn");
    const showAllBtn     = document.getElementById("show-all-btn");
    const deleteSelBtn   = document.getElementById("delete-selected-btn");
    const deleteAllBtn   = document.getElementById("delete-all-btn");
    const selectAllCb    = document.getElementById("select-all");

    const errUsername = document.getElementById("err-username");
    const errMeasured = document.getElementById("err-measured");
    const errImage    = document.getElementById("err-image");

    // ------------------------------------------------------------------
    // Toast Notification
    // ------------------------------------------------------------------
    function showToast(message, type = "info", duration = 3000) {
        const toast = document.getElementById("toast");
        toast.textContent = message;
        toast.className = `toast toast-${type}`;
        toast.hidden = false;
        clearTimeout(toast._timer);
        toast._timer = setTimeout(() => { toast.hidden = true; }, duration);
    }

    // ------------------------------------------------------------------
    // Image Upload & Preview
    // ------------------------------------------------------------------
    uploadArea.addEventListener("click", () => imageInput.click());

    uploadArea.addEventListener("dragover", (e) => {
        e.preventDefault();
        uploadArea.classList.add("drag-over");
    });
    uploadArea.addEventListener("dragleave", () => {
        uploadArea.classList.remove("drag-over");
    });
    uploadArea.addEventListener("drop", (e) => {
        e.preventDefault();
        uploadArea.classList.remove("drag-over");
        if (e.dataTransfer.files.length) {
            imageInput.files = e.dataTransfer.files;
            handleImageSelect();
        }
    });

    imageInput.addEventListener("change", handleImageSelect);

    function handleImageSelect() {
        const file = imageInput.files[0];
        if (!file) return;

        // Validate type
        if (!file.type.startsWith("image/")) {
            errImage.textContent = "Please select a valid image file.";
            return;
        }
        errImage.textContent = "";

        // Show preview
        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            imagePreview.hidden = false;
            uploadPlaceholder.hidden = true;
        };
        reader.readAsDataURL(file);
        fileNameSpan.textContent = file.name;
    }

    // ------------------------------------------------------------------
    // Client-Side Validation
    // ------------------------------------------------------------------
    function validateForm() {
        let valid = true;

        // Username
        const username = document.getElementById("username").value.trim();
        if (!username) {
            errUsername.textContent = "Username is required.";
            valid = false;
        } else {
            errUsername.textContent = "";
        }

        // Measured size
        const measured = document.getElementById("measured_size").value.trim();
        if (!measured || parseFloat(measured) <= 0 || isNaN(parseFloat(measured))) {
            errMeasured.textContent = "Enter a valid positive number.";
            valid = false;
        } else {
            errMeasured.textContent = "";
        }

        // Image
        if (!imageInput.files.length) {
            errImage.textContent = "Specimen image is required.";
            valid = false;
        } else {
            errImage.textContent = "";
        }

        return valid;
    }

    // ------------------------------------------------------------------
    // Form Submission
    // ------------------------------------------------------------------
    calcForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        if (!validateForm()) return;

        // Build FormData
        const formData = new FormData(calcForm);

        // Loading state
        calcBtn.classList.add("loading");
        calcBtn.disabled = true;

        try {
            const resp = await fetch("/api/calculate", {
                method: "POST",
                body: formData,
            });
            const data = await resp.json();

            if (!data.success) {
                const msg = data.errors ? data.errors.join("\n") : "Calculation failed.";
                showToast(msg, "error", 5000);
                return;
            }

            displayResult(data);
            showToast(`Saved as record #${data.record_id}`, "success");
            loadHistory();

        } catch (err) {
            showToast("Network error. Please try again.", "error");
            console.error(err);
        } finally {
            calcBtn.classList.remove("loading");
            calcBtn.disabled = false;
        }
    });

    // ------------------------------------------------------------------
    // Display Result
    // ------------------------------------------------------------------
    function displayResult(resp) {
        const d = resp.data;
        resultPlaceholder.hidden = true;
        resultContent.hidden = false;

        // Hero value
        resultValue.textContent = `${formatNum(d.converted)} ${d.unit_key}`;

        // Uploaded image
        if (d.image_url) {
            resultImage.src = d.image_url;
            resultImageRow.hidden = false;
        }

        // Step 1
        step1.innerHTML = `
            <span class="step-label">Step 1 - Measured Size</span>
            <span class="step-formula">Measured size = ${d.measured_mm} mm</span>
        `;

        // Step 2
        const realMm = d.real_size_mm;
        step2.innerHTML = `
            <span class="step-label">Step 2 - Apply Formula</span>
            <span class="step-formula">Real Size = ${d.measured_mm} mm / ${d.magnification.toLocaleString()}</span><br>
            <span class="step-result">Real Size = ${formatNum(realMm)} mm</span>
        `;

        // Step 3
        step3.innerHTML = `
            <span class="step-label">Step 3 - Convert to ${d.unit_label}</span>
            <span class="step-formula">${formatNum(realMm)} mm x ${d.conversion_factor.toLocaleString()} = </span>
            <span class="step-result">${formatNum(d.converted)} ${d.unit_key}</span>
        `;

        // Meta
        resultMeta.textContent = `User: ${d.username}  |  Microscope: ${d.microscope}  |  Record #${resp.record_id}`;
    }

    function formatNum(n) {
        if (Math.abs(n) >= 0.01 && Math.abs(n) < 1e9) {
            return parseFloat(n.toPrecision(6)).toString();
        }
        return n.toExponential(4);
    }

    // ------------------------------------------------------------------
    // History Table
    // ------------------------------------------------------------------
    async function loadHistory(username = "") {
        try {
            const url = username
                ? `/api/records?username=${encodeURIComponent(username)}`
                : "/api/records";
            const resp = await fetch(url);
            const data = await resp.json();
            renderHistory(data.records || []);
        } catch (err) {
            console.error("Failed to load history:", err);
        }
    }

    function renderHistory(records) {
        historyBody.innerHTML = "";
        selectAllCb.checked = false;

        if (!records.length) {
            emptyState.hidden = false;
            return;
        }
        emptyState.hidden = true;

        records.forEach((r) => {
            const tr = document.createElement("tr");
            tr.dataset.id = r.id;
            const resultStr = `${formatNum(r.converted)} ${r.output_unit}`;
            tr.innerHTML = `
                <td class="col-check"><input type="checkbox" class="row-check" value="${r.id}"></td>
                <td class="col-id">${r.id}</td>
                <td>${escapeHtml(r.username)}</td>
                <td>${r.measured_mm.toFixed(4)}</td>
                <td>${escapeHtml(r.microscope)}</td>
                <td>${resultStr}</td>
                <td>${r.timestamp}</td>
            `;
            historyBody.appendChild(tr);
        });
    }

    function escapeHtml(str) {
        const div = document.createElement("div");
        div.textContent = str;
        return div.innerHTML;
    }

    // Select all checkbox
    selectAllCb.addEventListener("change", () => {
        const checked = selectAllCb.checked;
        document.querySelectorAll(".row-check").forEach((cb) => {
            cb.checked = checked;
            cb.closest("tr").classList.toggle("selected", checked);
        });
    });

    // Row checkbox styling
    historyBody.addEventListener("change", (e) => {
        if (e.target.classList.contains("row-check")) {
            e.target.closest("tr").classList.toggle("selected", e.target.checked);
        }
    });

    // Filter
    filterBtn.addEventListener("click", () => {
        loadHistory(filterInput.value.trim());
    });
    filterInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") loadHistory(filterInput.value.trim());
    });
    showAllBtn.addEventListener("click", () => {
        filterInput.value = "";
        loadHistory();
    });

    // Delete selected
    deleteSelBtn.addEventListener("click", async () => {
        const checked = document.querySelectorAll(".row-check:checked");
        if (!checked.length) {
            showToast("No records selected.", "info");
            return;
        }
        if (!confirm(`Delete ${checked.length} record(s)?`)) return;

        for (const cb of checked) {
            try {
                await fetch(`/api/records/${cb.value}`, { method: "DELETE" });
            } catch (err) {
                console.error(err);
            }
        }
        showToast(`${checked.length} record(s) deleted.`, "success");
        loadHistory(filterInput.value.trim());
    });

    // Delete all
    deleteAllBtn.addEventListener("click", async () => {
        if (!confirm("Delete ALL records? This cannot be undone.")) return;
        try {
            const resp = await fetch("/api/records", { method: "DELETE" });
            const data = await resp.json();
            showToast(data.message, "success");
            loadHistory();
        } catch (err) {
            showToast("Failed to delete records.", "error");
        }
    });

    // ------------------------------------------------------------------
    // Init
    // ------------------------------------------------------------------
    loadHistory();

})();
