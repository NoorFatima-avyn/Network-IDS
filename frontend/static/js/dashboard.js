
const API = "/api";
const REFRESH_TIME = 2000;

let alertOffset = 0;
let eventPage = 0;
let allEvents = [];
let trafficChart = null;
let refreshing = false;

function element(id) {
    return document.getElementById(id);
}

function setText(id, value) {
    const el = element(id);
    if (el) el.textContent = value ?? 0;
}

function showError(message) {
    setText("errorMessage", message || "Something went wrong.");
}

function clearError() {
    setText("errorMessage", "");
}

async function getData(url) {
    const response = await fetch(API + url, { cache: "no-store" });

    if (!response.ok) {
        throw new Error(`API ${url}: HTTP ${response.status}`);
    }

    return response.json();
}

async function postData(url) {
    const response = await fetch(API + url, { method: "POST" });
    const data = await response.json();

    if (!response.ok || data.success === false) {
        throw new Error(data.message || `Request failed: ${response.status}`);
    }

    return data;
}

function safe(value) {
    const span = document.createElement("span");
    span.textContent = value ?? "-";
    return span.innerHTML;
}

// STATUS
async function updateStatus() {
    const data = await getData("/status");
    const status = String(data.status || "unknown").toLowerCase();
    const running = status === "running";

    const statusEl = element("status");

    if (statusEl) {
        statusEl.textContent = status.toUpperCase();
        statusEl.className = "status-badge " + status;
    }

    const health = element("systemHealth");

    if (health) {
        health.textContent = "CONNECTED";
        health.className = "health-badge connected";
    }

    if (element("startBtn")) element("startBtn").disabled = running;
    if (element("stopBtn")) element("stopBtn").disabled = !running;
}

// STATISTICS
async function updateStats() {
    const data = await getData("/stats");
    const protocols = data.protocol_distribution || {};
    const direction = data.direction || {};

    setText("totalPackets", data.total_packets);
    setText("packetsPerSecond", Number(data.packets_per_second || 0).toFixed(1));
    setText("tcpPackets", protocols.TCP);
    setText("udpPackets", protocols.UDP);
    setText("icmpPackets", protocols.ICMP);
    setText("incomingPackets", direction.incoming);
    setText("outgoingPackets", direction.outgoing);
}

// MONITORING
async function startMonitoring() {
    try {
        await postData("/monitor/start");
        clearError();
        await updateStatus();
        await updateStats();
    } catch (error) {
        showError(error.message);
    }
}

async function stopMonitoring() {
    try {
        await postData("/monitor/stop");
        clearError();
        await updateStatus();
    } catch (error) {
        showError(error.message);
    }
}

// PACKETS
async function updatePackets() {
    const protocol = element("protocolFilter")?.value || "All";
    const direction = element("directionFilter")?.value || "All";

    let url = "/packets?limit=100";

    if (protocol !== "All") {
        url += "&protocol=" + encodeURIComponent(protocol);
    }

    if (direction !== "All") {
        url += "&direction=" + encodeURIComponent(direction.toLowerCase());
    }

    const data = await getData(url);
    const table = element("packetTable");

    if (!table) return;

    const packets = data.packets || [];

    table.innerHTML = packets.length
        ? packets.map(packet => `
            <tr>
                <td>${safe(packet.timestamp)}</td>
                <td>${safe(packet.src_ip)}</td>
                <td>${safe(packet.dst_ip)}</td>
                <td>${safe(packet.protocol)}</td>
                <td>${safe(packet.size)} B</td>
                <td>${safe(packet.direction)}</td>
            </tr>
        `).join("")
        : '<tr><td colspan="6">No packets found.</td></tr>';
}

// ALERTS
async function updateAlerts() {
    const severity = element("severityFilter")?.value || "All";

    let url = `/alerts?limit=50&offset=${alertOffset}`;

    if (severity !== "All") {
        url += "&severity=" + encodeURIComponent(severity);
    }

    const data = await getData(url);
    const table = element("alertTable");

    if (!table) return;

    const alerts = data.alerts || [];

    table.innerHTML = alerts.length
        ? alerts.map(alert => {
            const level = String(alert.severity || "Low").toLowerCase();

            return `
                <tr class="alert-row ${safe(level)}">
                    <td>${safe(alert.timestamp)}</td>
                    <td>
                        <span class="severity-badge ${safe(level)}">
                            ${safe(alert.severity)}
                        </span>
                    </td>
                    <td>${safe(alert.alert_type)}</td>
                    <td>${safe(alert.src_ip)}</td>
                    <td>${safe(alert.dst_ip)}</td>
                </tr>
            `;
        }).join("")
        : '<tr><td colspan="5">No intrusion alerts found.</td></tr>';

    const more = element("loadMoreAlerts");
    if (more) {
        more.disabled = alerts.length < 50;
        more.textContent = alerts.length < 50 ? "No More Alerts" : "Load More";
    }
}

// EVENTS
async function updateEvents() {
    const [eventData, alertData] = await Promise.all([
        getData("/events?limit=100"),
        getData("/alerts?limit=100")
    ]);

    allEvents = [
        ...(eventData.events || []).map(event => ({
            timestamp: event.timestamp,
            kind: "System",
            type: event.event_type,
            severity: "-",
            src_ip: "-",
            message: event.message
        })),

        ...(alertData.alerts || []).map(alert => ({
            timestamp: alert.timestamp,
            kind: "Alert",
            type: alert.alert_type,
            severity: alert.severity,
            src_ip: alert.src_ip,
            message: alert.description
        }))
    ];

    allEvents.sort((a, b) =>
        String(b.timestamp).localeCompare(String(a.timestamp))
    );

    displayEvents();
}

function displayEvents() {
    const table = element("eventTable");
    if (!table) return;

    const search = (element("eventSearch")?.value || "").toLowerCase();

    const filtered = allEvents.filter(event =>
        Object.values(event).join(" ").toLowerCase().includes(search)
    );

    const start = eventPage * 25;
    const page = filtered.slice(start, start + 25);

    table.innerHTML = page.length
        ? page.map(event => `
            <tr>
                <td>${safe(event.timestamp)}</td>
                <td>${safe(event.kind)}</td>
                <td>${safe(event.type)}</td>
                <td>${safe(event.severity)}</td>
                <td>${safe(event.src_ip)}</td>
                <td>${safe(event.message)}</td>
            </tr>
        `).join("")
        : '<tr><td colspan="6">No events available.</td></tr>';

    if (element("previousPage")) {
        element("previousPage").disabled = eventPage === 0;
    }

    if (element("nextPage")) {
        element("nextPage").disabled = start + 25 >= filtered.length;
    }
}

// TRAFFIC HISTORY
async function updateChart() {
    const minutes = element("historyRange")?.value || "60";

    const data = await getData(
        `/stats/history?minutes=${encodeURIComponent(minutes)}`
    );

    const history = data.history || [];
    const canvas = element("trafficChart");

    if (!canvas) return;

    if (typeof Chart === "undefined") {
        throw new Error("Chart.js failed to load.");
    }

    const chartData = {
        labels: history.map(item => item.minute),
        datasets: [
            {
                label: "TCP",
                data: history.map(item => item.tcp_count),
                borderColor: "#10b981",
                tension: 0.3
            },
            {
                label: "UDP",
                data: history.map(item => item.udp_count),
                borderColor: "#34d399",
                tension: 0.3
            },
            {
                label: "ICMP",
                data: history.map(item => item.icmp_count),
                borderColor: "#f59e0b",
                tension: 0.3
            }
        ]
    };

    if (trafficChart) {
        trafficChart.data = chartData;
        trafficChart.update();
    } else {
        trafficChart = new Chart(canvas, {
            type: "line",
            data: chartData,
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: {
                        labels: { color: "#d1fae5" }
                    }
                },
                scales: {
                    x: {
                        ticks: { color: "#94a99c" },
                        grid: { color: "#1b3d2b" }
                    },
                    y: {
                        beginAtZero: true,
                        ticks: { color: "#94a99c" },
                        grid: { color: "#1b3d2b" }
                    }
                }
            }
        });
    }
}

// SAFE REFRESH
async function safeUpdate(name, callback) {
    try {
        await callback();
    } catch (error) {
        console.error(name + " error:", error);
        showError(name + ": " + error.message);
    }
}

async function refreshDashboard() {
    if (refreshing) return;

    refreshing = true;

    try {
        await Promise.all([
            safeUpdate("Status", updateStatus),
            safeUpdate("Statistics", updateStats),
            safeUpdate("Packets", updatePackets),
            safeUpdate("Alerts", updateAlerts),
            safeUpdate("Events", updateEvents),
            safeUpdate("Chart", updateChart)
        ]);
    } finally {
        refreshing = false;
    }
}

// EVENT LISTENERS
element("startBtn")?.addEventListener("click", startMonitoring);
element("stopBtn")?.addEventListener("click", stopMonitoring);

element("protocolFilter")?.addEventListener("change", updatePackets);
element("directionFilter")?.addEventListener("change", updatePackets);

element("severityFilter")?.addEventListener("change", () => {
    alertOffset = 0;
    updateAlerts().catch(error => showError(error.message));
});

element("loadMoreAlerts")?.addEventListener("click", () => {
    alertOffset += 50;
    updateAlerts().catch(error => showError(error.message));
});

element("eventSearch")?.addEventListener("input", () => {
    eventPage = 0;
    displayEvents();
});

element("previousPage")?.addEventListener("click", () => {
    eventPage = Math.max(0, eventPage - 1);
    displayEvents();
});

element("nextPage")?.addEventListener("click", () => {
    eventPage++;
    displayEvents();
});

element("historyRange")?.addEventListener("change", () => {
    updateChart().catch(error => showError(error.message));
});

// INITIAL LOAD
refreshDashboard();
setInterval(refreshDashboard, REFRESH_TIME);
