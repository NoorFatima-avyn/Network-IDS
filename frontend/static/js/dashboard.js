
const API = "/api";
const REFRESH_TIME = 2000;

let alertOffset = 0;
let eventPage = 0;
let allEvents = [];
let trafficChart = null;

// Get data from backend
async function getData(url) {
    const response = await fetch(API + url);

    if (!response.ok) {
        throw new Error("Backend connection failed");
    }

    return response.json();
}

// Safe display of text
function safe(value) {
    const element = document.createElement("span");
    element.textContent = value ?? "-";
    return element.innerHTML;
}

// Update monitoring status
async function updateStatus() {
    const data = await getData("/status");

    document.getElementById("status").textContent =
        data.status.toUpperCase();
}

// Update statistics
async function updateStats() {
    const data = await getData("/stats");

    document.getElementById("totalPackets").textContent =
        data.total_packets;

    document.getElementById("packetsPerSecond").textContent =
        data.packets_per_second;

    document.getElementById("tcpPackets").textContent =
        data.protocol_distribution.TCP;

    document.getElementById("udpPackets").textContent =
        data.protocol_distribution.UDP;

    document.getElementById("icmpPackets").textContent =
        data.protocol_distribution.ICMP;
}

// Start monitoring
document.getElementById("startBtn").addEventListener("click", async () => {
    try {
        const response = await fetch(API + "/monitor/start", {
            method: "POST"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message);
        }

        document.getElementById("errorMessage").textContent = "";
        await updateStatus();

    } catch (error) {
        showError(error.message);
    }
});

// Stop monitoring
document.getElementById("stopBtn").addEventListener("click", async () => {
    try {
        const response = await fetch(API + "/monitor/stop", {
            method: "POST"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message);
        }

        await updateStatus();

    } catch (error) {
        showError(error.message);
    }
});

// Display packets
async function updatePackets() {
    const protocol = document.getElementById("protocolFilter").value;
    const direction = document.getElementById("directionFilter").value;

    let url = "/packets?limit=100";

    if (protocol !== "All") {
        url += "&protocol=" + protocol;
    }

    if (direction !== "All") {
        url += "&direction=" + direction.toLowerCase();
    }

    const data = await getData(url);
    const table = document.getElementById("packetTable");

    if (!data.packets.length) {
        table.innerHTML = '<tr><td colspan="6">No packets yet.</td></tr>';
        return;
    }

    table.innerHTML = data.packets.map(packet => `
        <tr>
            <td>${safe(packet.timestamp)}</td>
            <td>${safe(packet.src_ip)}</td>
            <td>${safe(packet.dst_ip)}</td>
            <td>${safe(packet.protocol)}</td>
            <td>${safe(packet.size)} B</td>
            <td>${safe(packet.direction)}</td>
        </tr>
    `).join("");
}

// Packet filters
document.getElementById("protocolFilter")
    .addEventListener("change", updatePackets);

document.getElementById("directionFilter")
    .addEventListener("change", updatePackets);

// Display alerts
async function updateAlerts() {
    const severity = document.getElementById("severityFilter").value;

    let url = `/alerts?limit=50&offset=${alertOffset}`;

    if (severity !== "All") {
        url += "&severity=" + severity;
    }

    const data = await getData(url);
    const table = document.getElementById("alertTable");

    if (!data.alerts.length) {
        table.innerHTML = '<tr><td colspan="5">No alerts yet.</td></tr>';
        return;
    }

    table.innerHTML = data.alerts.map(alert => `
        <tr>
            <td>${safe(alert.timestamp)}</td>
            <td>${safe(alert.severity)}</td>
            <td>${safe(alert.alert_type)}</td>
            <td>${safe(alert.src_ip)}</td>
            <td>${safe(alert.dst_ip)}</td>
        </tr>
    `).join("");
}

// Alert filter
document.getElementById("severityFilter")
    .addEventListener("change", () => {
        alertOffset = 0;
        updateAlerts();
    });

// Load more alerts
document.getElementById("loadMoreAlerts")
    .addEventListener("click", async () => {
        alertOffset += 50;
        try {
            await updateAlerts();
        } catch (error) {
            showError(error.message);
        }
    });

// Display combined event and alert logs
async function updateEvents() {
    const [eventData, alertData] = await Promise.all([
        getData("/events?limit=100"),
        getData("/alerts?limit=100")
    ]);

    allEvents = [
        ...eventData.events.map(event => ({
            timestamp: event.timestamp,
            kind: "System",
            type: event.event_type,
            severity: "-",
            src_ip: "-",
            message: event.message
        })),
        ...alertData.alerts.map(alert => ({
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
    const search = document.getElementById("eventSearch")
        .value.toLowerCase();

    const filtered = allEvents.filter(event =>
        Object.values(event).join(" ").toLowerCase().includes(search)
    );

    const table = document.getElementById("eventTable");
    const start = eventPage * 25;
    const page = filtered.slice(start, start + 25);

    table.innerHTML = page.length ? page.map(event => `
        <tr>
            <td>${safe(event.timestamp)}</td>
            <td>${safe(event.kind)}</td>
            <td>${safe(event.type)}</td>
            <td>${safe(event.severity)}</td>
            <td>${safe(event.src_ip)}</td>
            <td>${safe(event.message)}</td>
        </tr>
    `).join("") :
        '<tr><td colspan="6">No events available.</td></tr>';
}

document.getElementById("eventSearch")
    .addEventListener("input", () => {
        eventPage = 0;
        displayEvents();
    });

document.getElementById("previousPage")
    .addEventListener("click", () => {
        eventPage = Math.max(0, eventPage - 1);
        displayEvents();
    });

document.getElementById("nextPage")
    .addEventListener("click", () => {
        if ((eventPage + 1) * 25 < allEvents.length) {
            eventPage++;
            displayEvents();
        }
    });

// Traffic history chart
async function updateChart() {
    const data = await getData("/stats/history?minutes=60");
    const history = data.history;

    const labels = history.map(item => item.minute);

    const chartData = {
        labels: labels,
        datasets: [
            {
                label: "TCP",
                data: history.map(item => item.tcp_count),
                borderColor: "#38bdf8"
            },
            {
                label: "UDP",
                data: history.map(item => item.udp_count),
                borderColor: "#22c55e"
            },
            {
                label: "ICMP",
                data: history.map(item => item.icmp_count),
                borderColor: "#f59e0b"
            }
        ]
    };

    if (trafficChart) {
        trafficChart.data = chartData;
        trafficChart.update();
    } else {
        trafficChart = new Chart(
            document.getElementById("trafficChart"),
            {
                type: "line",
                data: chartData,
                options: {
                    responsive: true,
                    maintainAspectRatio: true
                }
            }
        );
    }
}

// Display errors
function showError(message) {
    document.getElementById("errorMessage").textContent =
        message || "Something went wrong.";
}

// Refresh dashboard
async function refreshDashboard() {
    try {
        await Promise.all([
            updateStatus(),
            updateStats(),
            updatePackets(),
            updateAlerts(),
            updateEvents(),
            updateChart()
        ]);

        document.getElementById("errorMessage").textContent = "";

    } catch (error) {
        showError(error.message);
    }
}

// Initial loading and automatic refresh
refreshDashboard();
setInterval(refreshDashboard, REFRESH_TIME);
