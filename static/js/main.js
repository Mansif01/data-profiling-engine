// static/js/main.js

// --- 1. RUN THIS AUTOMATICALLY ON PAGE LOAD ---
document.addEventListener('DOMContentLoaded', () => {
    const savedData = localStorage.getItem('profileData');

    if (savedData) {
        try {
            const data = JSON.parse(savedData);
            console.log("Restoring previous session data...");
            renderDashboard(data);
            addClearButton();
        } catch (e) {
            console.error("Error restoring data:", e);
            localStorage.removeItem('profileData');
        }
    }
});

// --- 2. UPLOAD FUNCTION ---
async function uploadFile() {
    console.log("1. Upload started...");

    const fileInput = document.getElementById('fileInput');
    if (!fileInput) { alert("Error: HTML element with id='fileInput' not found."); return; }

    const file = fileInput.files[0];
    if (!file) { alert("Please select a file first!"); return; }

    const formData = new FormData();
    formData.append('file', file);

    const btn = document.querySelector('.card button');
    if(btn) btn.innerText = "Analyzing...";

    try {
        const response = await fetch('/upload', { method: 'POST', body: formData });
        const data = await response.json();

        if (data.error) {
            alert("Server Error: " + data.error);
        } else {
            renderDashboard(data);
            addClearButton();
        }
    } catch (error) {
        console.error("Error:", error);
        alert("Failed to connect to server. Check terminal for errors.");
    } finally {
        if(btn) btn.innerText = "Analyze Data";
    }
}

// --- 3. RENDER DASHBOARD (TABLE & BUTTONS) ---
function renderDashboard(data) {
    localStorage.setItem('profileData', JSON.stringify(data));

    const resultsArea = document.getElementById('results-area');
    if(resultsArea) resultsArea.style.display = 'block';

    const statsPanel = document.querySelector('.stats-panel');

    // Navigation Buttons
    if (!document.getElementById('rel-btn')) {
        const btnRel = document.createElement('button');
        btnRel.id = 'rel-btn';
        btnRel.innerText = "🔗 Discover Relationships";
        btnRel.style.cssText = "margin-left:20px; background:#17a2b8; color:white; border:none; padding:10px 15px; border-radius:5px; cursor:pointer; font-weight:bold;";
        btnRel.onclick = () => window.location.href = "/relationships";
        statsPanel.appendChild(btnRel);
    }

    if (!document.getElementById('qual-btn')) {
        const btnQual = document.createElement('button');
        btnQual.id = 'qual-btn';
        btnQual.innerText = "⚠️ Data Quality & Outliers";
        btnQual.style.cssText = "margin-left:10px; background:#dc3545; color:white; border:none; padding:10px 15px; border-radius:5px; cursor:pointer; font-weight:bold;";
        btnQual.onclick = () => window.location.href = "/quality";
        statsPanel.appendChild(btnQual);
    }

    // Update Text Stats
    if(document.getElementById('filename')) document.getElementById('filename').innerText = data.filename;
    if(document.getElementById('row-count')) document.getElementById('row-count').innerText = data.rows;
    if(document.getElementById('col-count')) document.getElementById('col-count').innerText = data.cols;

    // Build Table
    const tbody = document.getElementById('type-body');
    if(!tbody) return;
    tbody.innerHTML = '';

    if (data.profile) {
        for (const [col, stats] of Object.entries(data.profile)) {
            let details = (stats.dtype === 'Numeric')
                ? `Mean: ${stats.mean} | Min: ${stats.min}`
                : `Top: ${stats.top} (Freq: ${stats.freq})`;

            const missingStyle = stats.missing > 0 ? "color:red; font-weight:bold;" : "";

            // --- GENERATE CLEANING ACTIONS & PREVIEW UI ---
            let actionHtml = "<span style='color:green;'>No action needed</span>";

            if (stats.missing > 0 || stats.dtype !== 'Numeric') {
                const safeId = col.replace(/\W/g, '');
                let options = "";

                if (stats.dtype === 'Numeric') {
                    if (stats.missing > 0) {
                        options += `
                            <optgroup label="Fix Missing Values">
                                <option value="drop_na">Drop Missing Rows</option>
                                <option value="fill_mean">Fill with Mean</option>
                                <option value="fill_median">Fill with Median</option>
                                <option value="fill_zero">Fill with 0</option>
                            </optgroup>
                        `;
                    }
                    options += `
                        <optgroup label="Fix Outliers">
                            <option value="cap_outliers">Cap Outliers (Winsorize)</option>
                            <option value="drop_outliers">Drop Outlier Rows</option>
                        </optgroup>
                    `;
                } else {
                    if (stats.missing > 0) {
                        options += `
                            <optgroup label="Fix Missing Values">
                                <option value="fill_mode">Fill with Most Frequent</option>
                                <option value="fill_unknown">Fill with 'Unknown'</option>
                                <option value="drop_na">Drop Rows</option>
                            </optgroup>
                        `;
                    }
                    options += `
                        <optgroup label="Standardize Text">
                            <option value="to_title">To Title Case</option>
                            <option value="to_upper">To UPPERCASE</option>
                            <option value="strip_spaces">Remove Spaces</option>
                        </optgroup>
                    `;
                }

                if (options !== "") {
                    actionHtml = `
                        <select id="action-${safeId}" style="padding: 5px; border-radius: 3px; border: 1px solid #ccc; margin-right: 5px;">
                            ${options}
                        </select>
                        <button onclick="previewCleaning('${col}', document.getElementById('action-${safeId}').value, this)" style="background:#6c757d; color:white; border:none; padding:5px 10px; cursor:pointer; border-radius:3px; margin-right: 5px;">Preview</button>
                        <button onclick="applyCleaning('${col}', document.getElementById('action-${safeId}').value, this)" style="background:#007bff; color:white; border:none; padding:5px 10px; cursor:pointer; border-radius:3px; font-weight:bold;">Apply</button>
                    `;
                }
            }

            const row = `<tr>
                <td><b>${col}</b></td>
                <td><span class="badge ${stats.dtype}">${stats.dtype}</span></td>
                <td style="${missingStyle}">${stats.missing} (${stats.missing_pct}%)</td>
                <td>${details}</td>
                <td>${actionHtml}</td>
            </tr>`;
            tbody.innerHTML += row;
        }
    }
}

// --- 4. HELPER: RESET BUTTON ---
function addClearButton() {
    const uploadCard = document.querySelector('.card');
    if (document.getElementById('clear-btn')) return;

    const clearBtn = document.createElement('button');
    clearBtn.id = 'clear-btn';
    clearBtn.innerText = "❌ Reset";
    clearBtn.style.cssText = "margin-left:10px; background:#dc3545; color:white; border:none; padding:10px 15px; border-radius:5px; cursor:pointer; font-weight:bold;";

    clearBtn.onclick = () => {
        localStorage.removeItem('profileData');
        window.location.reload();
    };

    uploadCard.appendChild(clearBtn);
}

// --- 5. DATA CLEANING API CALLER ---
async function applyCleaning(columnName, actionType, btnElement) {
    const filename = document.getElementById('filename').innerText;

    const originalText = btnElement.innerText;
    btnElement.innerText = "Cleaning...";
    btnElement.disabled = true;
    btnElement.style.opacity = "0.6";

    try {
        const response = await fetch('/clean', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filename: filename, column: columnName, action: actionType })
        });

        const data = await response.json();

        if (data.error) {
            alert("Error: " + data.error);
        } else {
            renderDashboard(data);
        }
    } catch (error) {
        console.error("Error:", error);
        alert("Failed to communicate with server.");
    } finally {
        btnElement.innerText = originalText;
        btnElement.disabled = false;
        btnElement.style.opacity = "1";
    }
}

// --- 6. VISUAL PREVIEW CLEANING (MODAL) ---
async function previewCleaning(columnName, actionType, btnElement) {
    const filename = document.getElementById('filename').innerText;
    const originalText = btnElement.innerText;
    btnElement.innerText = "Wait...";
    btnElement.disabled = true;

    try {
        const response = await fetch('/preview', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filename: filename, column: columnName, action: actionType })
        });

        const data = await response.json();
        if (data.error) throw new Error(data.error);

        // 1. Update Text Stats in Modal
        let textHtml = `<strong>Action:</strong> <span style="color:#007bff;">${actionType}</span> on <code>${columnName}</code><br>`;
        textHtml += `<strong>Missing Values:</strong> <span style="color:#dc3545">${data.before.missing}</span> ➔ <span style="color:#28a745; font-weight:bold;">${data.after.missing}</span><br>`;

        if (data.before.dtype === 'Numeric') {
            textHtml += `<strong>Mean:</strong> ${data.before.mean} ➔ <strong>${data.after.mean}</strong><br>`;
            if (data.before.mean !== 0 && Math.abs(data.before.mean - data.after.mean) > Math.abs(data.before.mean * 0.1)) {
                textHtml += `<span style="color:darkorange; font-weight:bold;">⚠️ WARNING: This shifts your average by more than 10%!</span>`;
            }
        }
        document.getElementById('preview-text-stats').innerHTML = textHtml;

        // 2. Draw Before & After Graphs
        document.getElementById('chart-before').innerHTML = "";
        document.getElementById('chart-after').innerHTML = "";

        if (data.before.distribution && data.before.distribution.counts) {
            drawMiniHistogram('chart-before', data.before.distribution, "#dc3545");
            drawMiniHistogram('chart-after', data.after.distribution, "#28a745");
        } else {
            document.getElementById('chart-before').innerText = "No graph available for this data type.";
            document.getElementById('chart-after').innerText = "No graph available for this data type.";
        }

        // 3. Show Modal
        document.getElementById('preview-modal').style.display = 'flex';

    } catch (error) {
        alert("Preview failed: " + error.message);
    } finally {
        btnElement.innerText = originalText;
        btnElement.disabled = false;
    }
}

// --- 7. HELPER: Draw Mini Bar/Histogram for the Modal ---
function drawMiniHistogram(containerId, distribution, color) {
    const width = 350, height = 200, margin = {top: 10, right: 10, bottom: 40, left: 40};

    const svg = d3.select("#" + containerId).append("svg")
        .attr("width", width).attr("height", height)
        .append("g").attr("transform", `translate(${margin.left},${margin.top})`);

    const chartWidth = width - margin.left - margin.right;
    const chartHeight = height - margin.top - margin.bottom;

    const x = d3.scaleBand().range([0, chartWidth]).domain(distribution.labels).padding(0.1);
    const y = d3.scaleLinear().range([chartHeight, 0]).domain([0, d3.max(distribution.counts)]);

    svg.append("g").attr("transform", `translate(0,${chartHeight})`)
       .call(d3.axisBottom(x)).selectAll("text")
       .attr("transform", "rotate(-25)")
       .style("text-anchor", "end")
       .style("font-size", "10px");

    svg.append("g").call(d3.axisLeft(y).ticks(4));

    const plotData = distribution.labels.map((label, i) => ({ label: label, count: distribution.counts[i] }));

    svg.selectAll("rect")
        .data(plotData)
        .enter().append("rect")
        .attr("x", d => x(d.label))
        .attr("y", d => y(d.count))
        .attr("width", x.bandwidth())
        .attr("height", d => chartHeight - y(d.count))
        .attr("fill", color);
}