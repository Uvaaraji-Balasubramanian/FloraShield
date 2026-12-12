
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

/* =========================================
   FLORASHIELD - 3D FOREST AND DASHBOARD
========================================= */

const API = "/api";

let scene;
let camera;
let renderer;
let clock;
let controls;

let sensorObjects = [];
let fireEffects = [];
let animationFrame;

let latestReadings = [];
let dispatchedZones = [];
let activeFireZone = null;

let lastApiReadings = [];
let isFetching = false;


/* =========================================
   1. THREE.JS INITIALIZATION
========================================= */

function initializeForest() {
    const container = document.getElementById("forest-canvas");

    if (!container) return;

    scene = new THREE.Scene();
    scene.background = new THREE.Color("#10271a");
    scene.fog = new THREE.Fog("#10271a", 24, 55);

    camera = new THREE.PerspectiveCamera(
        43,
        container.clientWidth / container.clientHeight,
        0.1,
        100
    );

    camera.position.set(0, 15, 22);
    camera.lookAt(0, 0, 0);

    renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true
    });

    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;

    container.appendChild(renderer.domElement);

    // Interactive 3D camera controls
    controls = new OrbitControls(camera, renderer.domElement);

    controls.enableDamping = true;
    controls.dampingFactor = 0.05;

    controls.enableZoom = true;
    controls.enableRotate = true;
    controls.enablePan = true;

    controls.minDistance = 12;
    controls.maxDistance = 35;

    controls.maxPolarAngle = Math.PI / 2.05;

    // Left drag = rotate
    // Middle wheel/button = zoom
    // Right drag = pan
    controls.mouseButtons = {
        LEFT: THREE.MOUSE.ROTATE,
        MIDDLE: THREE.MOUSE.DOLLY,
        RIGHT: THREE.MOUSE.PAN
    };

    clock = new THREE.Clock();

    // Lighting
    const ambient = new THREE.AmbientLight("#b9e7c2", 1.6);
    scene.add(ambient);

    const sunlight = new THREE.DirectionalLight("#e4ffcf", 2.5);
    sunlight.position.set(-8, 18, 10);
    sunlight.castShadow = true;
    scene.add(sunlight);

    const fillLight = new THREE.DirectionalLight("#66aaff", 0.65);
    fillLight.position.set(10, 8, -10);
    scene.add(fillLight);

    createTerrain();
    createForestBoundary();
    createTrees();
    createSensorNetwork();
    createForestOffice();
    createFireStations();

    animate();

    document.getElementById("scene-loading")?.classList.add("hidden");

    window.addEventListener("resize", resizeForest);

    document.getElementById("reset-camera")?.addEventListener(
        "click",
        resetCamera
    );
}


/* =========================================
   2. TERRAIN
========================================= */

function createTerrain() {
    const groundGeometry = new THREE.PlaneGeometry(30, 22, 40, 40);

    const positions = groundGeometry.attributes.position;

    for (let i = 0; i < positions.count; i++) {
        const x = positions.getX(i);
        const y = positions.getY(i);

        const variation =
            Math.sin(x * 0.8) * 0.12 +
            Math.cos(y * 0.7) * 0.10;

        positions.setZ(i, variation);
    }

    groundGeometry.computeVertexNormals();

    const ground = new THREE.Mesh(
        groundGeometry,
        new THREE.MeshStandardMaterial({
            color: "#315d37",
            roughness: 1
        })
    );

    ground.rotation.x = -Math.PI / 2;
    ground.position.y = -0.15;
    ground.receiveShadow = true;
    scene.add(ground);

    // Forest interior
    const forestGround = new THREE.Mesh(
        new THREE.BoxGeometry(17, 0.12, 12),
        new THREE.MeshStandardMaterial({
            color: "#244b2c",
            roughness: 1
        })
    );

    forestGround.position.set(0, -0.06, 0);
    forestGround.receiveShadow = true;
    scene.add(forestGround);

    // Small decorative grass patches
    const grassMaterial = new THREE.MeshStandardMaterial({
        color: "#477d42",
        roughness: 1
    });

    for (let i = 0; i < 100; i++) {
        const x = THREE.MathUtils.randFloat(-8, 8);
        const z = THREE.MathUtils.randFloat(-5.5, 5.5);

        const grass = new THREE.Mesh(
            new THREE.ConeGeometry(0.07, 0.35, 4),
            grassMaterial
        );

        grass.position.set(x, 0.12, z);
        grass.rotation.z = THREE.MathUtils.randFloat(-0.2, 0.2);
        scene.add(grass);
    }
}


/* =========================================
   3. FOREST BOUNDARY
========================================= */

function createForestBoundary() {
    const points = [
        [-8.8, 0.08, -6.3],
        [8.8, 0.08, -6.3],
        [8.8, 0.08, 6.3],
        [-8.8, 0.08, 6.3]
    ];

    const boundaryMaterial = new THREE.LineBasicMaterial({
        color: "#9adf83",
        transparent: true,
        opacity: 0.9
    });

    const vertices = [];

    for (let i = 0; i < points.length; i++) {
        const a = points[i];
        const b = points[(i + 1) % points.length];

        vertices.push(...a, ...b);
    }

    const geometry = new THREE.BufferGeometry();

    geometry.setAttribute(
        "position",
        new THREE.Float32BufferAttribute(vertices, 3)
    );

    const boundary = new THREE.LineSegments(
        geometry,
        boundaryMaterial
    );

    scene.add(boundary);
}


/* =========================================
   4. TREE GENERATION
========================================= */

function createTree(x, z, scale = 1, style = "round") {
    const tree = new THREE.Group();

    const trunkMaterial = new THREE.MeshStandardMaterial({
        color: "#765033",
        roughness: 1
    });

    const trunk = new THREE.Mesh(
        new THREE.CylinderGeometry(0.12, 0.18, 1.15, 8),
        trunkMaterial
    );

    trunk.position.y = 0.55;
    trunk.castShadow = true;
    tree.add(trunk);

    const leafColors = [
        "#26743d",
        "#32874a",
        "#3e9950",
        "#1f6336",
        "#4a9e50"
    ];

    const leafMaterial = new THREE.MeshStandardMaterial({
        color: leafColors[Math.floor(Math.random() * leafColors.length)],
        roughness: 0.95
    });

    if (style === "round") {
        const crown = new THREE.Mesh(
            new THREE.SphereGeometry(0.78, 14, 12),
            leafMaterial
        );

        crown.position.y = 1.45;
        crown.scale.set(1, 0.85, 1);
        crown.castShadow = true;

        tree.add(crown);

        const crown2 = new THREE.Mesh(
            new THREE.SphereGeometry(0.53, 12, 10),
            leafMaterial
        );

        crown2.position.set(0.35, 1.72, 0.1);
        crown2.castShadow = true;
        tree.add(crown2);

    } else {
        const crown = new THREE.Mesh(
            new THREE.ConeGeometry(0.95, 1.9, 9),
            leafMaterial
        );

        crown.position.y = 1.85;
        crown.castShadow = true;
        tree.add(crown);

        const crown2 = new THREE.Mesh(
            new THREE.ConeGeometry(0.72, 1.35, 9),
            leafMaterial
        );

        crown2.position.y = 2.25;
        crown2.castShadow = true;
        tree.add(crown2);
    }

    tree.scale.setScalar(scale);
    tree.position.set(x, 0, z);

    scene.add(tree);

    return tree;
}


function createTrees() {
    const trees = [];

    const sensorPositions = [
        [-5.5, 2.0], [0, 2.0], [5.5, 2.0],
        [-5.5, -2.0], [0, -2.0], [5.5, -2.0]
    ];

    // Dense tree placement
    for (let x = -8.2; x <= 8.2; x += 1.15) {
        for (let z = -5.7; z <= 5.7; z += 1.05) {

            const treeX = x + (Math.random() - 0.5) * 0.45;
            const treeZ = z + (Math.random() - 0.5) * 0.4;

            // Keep clear space around sensor towers
            const nearSensor = sensorPositions.some(([sx, sz]) => {
                const dx = treeX - sx;
                const dz = treeZ - sz;

                return Math.sqrt(dx * dx + dz * dz) < 1.05;
            });

            if (nearSensor) continue;

            const scale = 0.8 + Math.random() * 0.65;
            const style = Math.random() > 0.42 ? "round" : "cone";

            trees.push([treeX, treeZ, scale, style]);
        }
    }

    // Additional trees around forest edges
    for (let i = 0; i < 28; i++) {
        const side = Math.floor(Math.random() * 4);
        let x, z;

        if (side === 0) {
            x = THREE.MathUtils.randFloat(-8.5, 8.5);
            z = THREE.MathUtils.randFloat(-6.1, -5.5);
        } else if (side === 1) {
            x = THREE.MathUtils.randFloat(-8.5, 8.5);
            z = THREE.MathUtils.randFloat(5.5, 6.1);
        } else if (side === 2) {
            x = THREE.MathUtils.randFloat(-8.7, -8.1);
            z = THREE.MathUtils.randFloat(-5.8, 5.8);
        } else {
            x = THREE.MathUtils.randFloat(8.1, 8.7);
            z = THREE.MathUtils.randFloat(-5.8, 5.8);
        }

        trees.push([
            x,
            z,
            THREE.MathUtils.randFloat(0.85, 1.4),
            Math.random() > 0.5 ? "round" : "cone"
        ]);
    }

    trees.forEach(([x, z, scale, style]) => {
        createTree(x, z, scale, style);
    });

    console.log(`FloraShield forest generated: ${trees.length} trees`);
}


/* =========================================
   5. SENSOR NETWORK - 3 X 2
========================================= */

const sensorPositions = [
    [-5.5, 2.0],
    [0, 2.0],
    [5.5, 2.0],
    [-5.5, -2.0],
    [0, -2.0],
    [5.5, -2.0]
];


function createSensorNetwork() {
    sensorPositions.forEach(([x, z], index) => {
        const group = new THREE.Group();

        // Sensor tower height: 3.5 units
        const poleHeight = 3.5;

        const pole = new THREE.Mesh(
            new THREE.CylinderGeometry(0.075, 0.11, poleHeight, 10),
            new THREE.MeshStandardMaterial({
                color: "#a9c5d8",
                metalness: 0.7,
                roughness: 0.3
            })
        );

        pole.position.y = poleHeight / 2;
        group.add(pole);

        // Sensor head
        const head = new THREE.Mesh(
            new THREE.BoxGeometry(0.65, 0.4, 0.5),
            new THREE.MeshStandardMaterial({
                color: "#243e55",
                metalness: 0.6,
                roughness: 0.3
            })
        );

        head.position.y = poleHeight + 0.2;
        group.add(head);

        // Cyan signal light
        const light = new THREE.Mesh(
            new THREE.SphereGeometry(0.18, 16, 16),
            new THREE.MeshStandardMaterial({
                color: "#35dfff",
                emissive: "#00bfff",
                emissiveIntensity: 2.5
            })
        );

        light.position.y = poleHeight + 0.55;
        group.add(light);

        // Tower base
        const base = new THREE.Mesh(
            new THREE.CylinderGeometry(0.35, 0.42, 0.18, 16),
            new THREE.MeshStandardMaterial({
                color: "#526779",
                metalness: 0.6
            })
        );

        base.position.y = 0.09;
        group.add(base);

        group.position.set(x, 0, z);
        scene.add(group);

        sensorObjects.push({
            zone: `Zone ${index + 1}`,
            group,
            light,
            x,
            z
        });
    });
}


/* =========================================
   6. BUILDINGS
========================================= */

function createBuilding(x, z, title, color, isOffice = false) {
    const group = new THREE.Group();

    const body = new THREE.Mesh(
        new THREE.BoxGeometry(2.1, 1.5, 1.7),
        new THREE.MeshStandardMaterial({
            color,
            roughness: 0.8
        })
    );

    body.position.y = 0.75;
    body.castShadow = true;
    group.add(body);

    const roof = new THREE.Mesh(
        new THREE.ConeGeometry(1.55, 0.9, 4),
        new THREE.MeshStandardMaterial({
            color: isOffice ? "#765b38" : "#b94e3c"
        })
    );

    roof.position.y = 1.95;
    roof.rotation.y = Math.PI / 4;
    roof.castShadow = true;
    group.add(roof);

    const door = new THREE.Mesh(
        new THREE.BoxGeometry(0.38, 0.78, 0.08),
        new THREE.MeshStandardMaterial({
            color: "#493423"
        })
    );

    door.position.set(0, 0.39, 0.88);
    group.add(door);

    const windowMaterial = new THREE.MeshStandardMaterial({
        color: "#b9eaff",
        emissive: "#548ba2",
        emissiveIntensity: 0.4
    });

    [-0.65, 0.65].forEach(windowX => {
        const window = new THREE.Mesh(
            new THREE.BoxGeometry(0.35, 0.34, 0.08),
            windowMaterial
        );

        window.position.set(windowX, 0.95, 0.88);
        group.add(window);
    });

    group.position.set(x, 0, z);
    scene.add(group);

    return group;
}


function createForestOffice() {
    createBuilding(
        -5.4,
        9.0,
        "Forest Office",
        "#d5c29a",
        true
    );
}


function createFireStations() {
    createBuilding(
        3.0,
        9.0,
        "Fire Station A",
        "#b7c4c1"
    );

    createBuilding(
        8.0,
        9.0,
        "Fire Station B",
        "#c3c9c1"
    );
}


/* =========================================
   7. FIRE EFFECTS
========================================= */

function createFireEffect(x, z) {
    const group = new THREE.Group();

    const flames = [];

    for (let i = 0; i < 9; i++) {
        const material = new THREE.MeshBasicMaterial({
            color: i % 2 === 0 ? "#ff6b20" : "#ffc04a",
            transparent: true,
            opacity: 0.92
        });

        const flame = new THREE.Mesh(
            new THREE.ConeGeometry(
                THREE.MathUtils.randFloat(0.15, 0.28),
                THREE.MathUtils.randFloat(0.65, 1.15),
                7
            ),
            material
        );

        flame.position.set(
            THREE.MathUtils.randFloat(-0.7, 0.7),
            THREE.MathUtils.randFloat(0.3, 0.9),
            THREE.MathUtils.randFloat(-0.7, 0.7)
        );

        flame.userData.phase = Math.random() * Math.PI * 2;

        flames.push(flame);
        group.add(flame);
    }

    // Smoke puffs
    const smokePuffs = [];

    for (let i = 0; i < 5; i++) {
        const smoke = new THREE.Mesh(
            new THREE.SphereGeometry(
                THREE.MathUtils.randFloat(0.25, 0.48),
                10,
                10
            ),
            new THREE.MeshStandardMaterial({
                color: "#464b46",
                transparent: true,
                opacity: 0.45,
                roughness: 1
            })
        );

        smoke.position.set(
            THREE.MathUtils.randFloat(-0.35, 0.35),
            1.3 + i * 0.55,
            THREE.MathUtils.randFloat(-0.35, 0.35)
        );

        smoke.userData.phase = Math.random() * 3;

        smokePuffs.push(smoke);
        group.add(smoke);
    }

    const fireLight = new THREE.PointLight("#ff6728", 3, 6);
    fireLight.position.y = 1;
    group.add(fireLight);

    group.position.set(x, 0, z);

    scene.add(group);

    return {
        group,
        flames,
        smokePuffs,
        fireLight
    };
}


function removeAllFires() {
    fireEffects.forEach(effect => {
        scene.remove(effect.group);

        effect.group.traverse(object => {
            if (object.geometry) object.geometry.dispose();

            if (object.material) {
                if (Array.isArray(object.material)) {
                    object.material.forEach(m => m.dispose());
                } else {
                    object.material.dispose();
                }
            }
        });
    });

    fireEffects = [];
}


function updateFireEffects(readings) {
    if (!scene) return;

    removeAllFires();

    readings.forEach(reading => {
        if (reading.status === "HIGH RISK") {
            const index = Number(reading.zone.replace("Zone ", "")) - 1;
            const position = sensorPositions[index];

            if (!position) return;

            const [x, z] = position;

            const effect = createFireEffect(x, z);
            fireEffects.push(effect);
        }
    });
}


/* =========================================
   8. ANIMATION
========================================= */

function animate() {
    animationFrame = requestAnimationFrame(animate);

    const time = clock.getElapsedTime();

    sensorObjects.forEach(sensor => {
        const isDanger = latestReadings.some(
            reading =>
                reading.zone === sensor.zone &&
                reading.status === "HIGH RISK"
        );

        const isWarning = latestReadings.some(
            reading =>
                reading.zone === sensor.zone &&
                reading.status === "WARNING"
        );

        const color = isDanger
            ? "#ff625e"
            : isWarning
                ? "#ffad62"
                : "#65f59a";

        sensor.light.material.color.set(color);
        sensor.light.material.emissive.set(color);

        sensor.light.material.emissiveIntensity =
            isDanger
                ? 2 + Math.sin(time * 6) * 1.2
                : 1.3 + Math.sin(time * 2) * 0.3;

        sensor.group.position.y = Math.sin(time * 1.4) * 0.025;
    });

    fireEffects.forEach(effect => {
        effect.flames.forEach(flame => {
            const phase = flame.userData.phase;

            flame.scale.y = 0.8 + Math.sin(time * 7 + phase) * 0.28;
            flame.rotation.y += 0.018;
        });

        effect.smokePuffs.forEach(smoke => {
            const phase = smoke.userData.phase;

            smoke.position.y =
                1.3 + ((time * 0.45 + phase) % 2.8);

            smoke.position.x =
                Math.sin(time + phase) * 0.25;

            smoke.material.opacity =
                0.35 - ((smoke.position.y - 1.3) / 2.8) * 0.25;
        });

        effect.fireLight.intensity =
            2.5 + Math.sin(time * 9) * 1.2;
    });

    // Required for smooth OrbitControls interaction
    controls?.update();

    renderer.render(scene, camera);
}


/* =========================================
   9. CAMERA CONTROLS
========================================= */

function resetCamera() {
    if (!camera || !controls) return;

    camera.position.set(0, 15, 22);
    controls.target.set(0, 0, 0);
    controls.update();
}


function resizeForest() {
    const container = document.getElementById("forest-canvas");

    if (!container || !camera || !renderer) return;

    camera.aspect =
        container.clientWidth / container.clientHeight;

    camera.updateProjectionMatrix();

    renderer.setSize(
        container.clientWidth,
        container.clientHeight
    );
}


/* =========================================
   10. DASHBOARD HELPERS
========================================= */

function average(readings, key) {
    if (!readings.length) return 0;

    return readings.reduce(
        (total, item) => total + Number(item[key] || 0),
        0
    ) / readings.length;
}


function calculateDangerIndex(readings) {
    if (!readings.length) return 0;

    const scores = readings.map(reading => {
        const temp = Number(reading.temperature || 0);
        const humidity = Number(reading.humidity || 0);
        const smoke = Number(reading.smoke || 0);

        const tempScore = Math.min(
            Math.max((temp - 25) / 65, 0),
            1
        );

        const humidityScore = Math.min(
            Math.max((80 - humidity) / 70, 0),
            1
        );

        const smokeScore = Math.min(smoke / 100, 1);

        return (
            tempScore * 0.35 +
            humidityScore * 0.25 +
            smokeScore * 0.40
        ) * 100;
    });

    return Math.round(Math.max(...scores));
}


function formatTime() {
    return new Date().toLocaleTimeString();
}


/* =========================================
   11. SENSOR CARDS
========================================= */

function renderSensors(readings) {
    const grid = document.getElementById("sensor-grid");

    if (!grid) return;

    grid.innerHTML = readings.map(reading => {
        const status = reading.status || "SAFE";

        const riskClass =
            status === "HIGH RISK"
                ? "danger"
                : status === "WARNING"
                    ? "warning"
                    : "";

        return `
            <article class="sensor-card ${riskClass}">
                <div class="sensor-header">
                    <div>
                        <div class="sensor-zone">${reading.zone}</div>
                        <div class="sensor-id">${reading.sensor_id}</div>
                    </div>

                    <span class="risk-pill ${riskClass}">
                        ${status}
                    </span>
                </div>

                <div class="sensor-values">
                    <div class="sensor-value">
                        <span>TEMPERATURE</span>
                        <strong>${Number(reading.temperature).toFixed(1)}°</strong>
                    </div>

                    <div class="sensor-value">
                        <span>HUMIDITY</span>
                        <strong>${Number(reading.humidity).toFixed(1)}%</strong>
                    </div>

                    <div class="sensor-value">
                        <span>SMOKE</span>
                        <strong>${Number(reading.smoke).toFixed(1)}</strong>
                    </div>
                </div>
            </article>
        `;
    }).join("");
}


/* =========================================
   12. INCIDENT LIST
========================================= */

function renderIncidents(readings) {
    const container = document.getElementById("incident-list");

    if (!container) return;

    const incidents = readings.filter(
        reading => reading.status === "HIGH RISK"
    );

    if (!incidents.length) {
        container.innerHTML = `
            <div class="empty-state">
                No high-risk incidents in the latest readings.
            </div>
        `;
        return;
    }

    container.innerHTML = incidents.map(reading => {
        const dispatched = dispatchedZones.includes(reading.zone);

        return `
            <div class="incident-row">
                <strong>${reading.zone}</strong>
                <span>${Number(reading.temperature).toFixed(1)} °C</span>
                <span>${Number(reading.smoke).toFixed(1)}</span>
                <span class="risk-pill danger">HIGH RISK</span>
                <span class="dispatch-status">
                    ${dispatched ? "SIMULATED DISPATCH" : "VERIFYING"}
                </span>
            </div>
        `;
    }).join("");
}


/* =========================================
   13. DASHBOARD METRICS
========================================= */

function renderDashboard(readings) {
    const dangerCount = readings.filter(
        reading => reading.status === "HIGH RISK"
    ).length;

    const warningCount = readings.filter(
        reading => reading.status === "WARNING"
    ).length;

    const temp = average(readings, "temperature");
    const humidity = average(readings, "humidity");
    const smoke = average(readings, "smoke");

    const dangerIndex = calculateDangerIndex(readings);

    document.getElementById("zone-count").textContent =
        String(readings.length).padStart(2, "0");

    document.getElementById("sensor-count").textContent =
        String(readings.length).padStart(2, "0");

    document.getElementById("alert-count").textContent =
        String(dangerCount).padStart(2, "0");

    const statusElement = document.getElementById("system-status");
    const descriptionElement = document.getElementById("system-description");

    if (dangerCount > 0) {
        statusElement.textContent = "ALERT";
        statusElement.style.color = "#ff625e";
        descriptionElement.textContent =
            `${dangerCount} high-risk zone(s) detected`;
    } else if (warningCount > 0) {
        statusElement.textContent = "WARNING";
        statusElement.style.color = "#ffad62";
        descriptionElement.textContent =
            `${warningCount} zone(s) require attention`;
    } else {
        statusElement.textContent = "SAFE";
        statusElement.style.color = "#75e69b";
        descriptionElement.textContent =
            "No active high-risk zones";
    }

    document.getElementById("avg-temperature").textContent =
        `${temp.toFixed(1)} °C`;

    document.getElementById("avg-humidity").textContent =
        `${humidity.toFixed(1)} %`;

    document.getElementById("avg-smoke").textContent =
        smoke.toFixed(1);

    document.getElementById("danger-value").textContent =
        dangerIndex;

    const dangerRing = document.getElementById("danger-ring");

    const dangerColor =
        dangerIndex >= 65
            ? "#ff625e"
            : dangerIndex >= 35
                ? "#ffad62"
                : "#75e69b";

    dangerRing.style.background = `
        radial-gradient(circle, #11251a 57%, transparent 59%),
        conic-gradient(${dangerColor} ${dangerIndex * 3.6}deg, rgba(117,230,155,0.1) 0deg)
    `;

    document.getElementById("danger-level").textContent =
        dangerIndex >= 65
            ? "HIGH RISK"
            : dangerIndex >= 35
                ? "MODERATE"
                : "SAFE";

    document.getElementById("danger-level").style.color =
        dangerColor;

    document.getElementById("danger-description").textContent =
        dangerIndex >= 65
            ? "Environmental readings indicate elevated fire danger."
            : dangerIndex >= 35
                ? "Environmental conditions need closer monitoring."
                : "Environmental conditions are currently within safe levels.";

    document.getElementById("last-updated").textContent =
        `Updated ${formatTime()}`;

    document.getElementById("current-date").textContent =
        new Date().toLocaleDateString(undefined, {
            day: "2-digit",
            month: "short",
            year: "numeric"
        });

    document.getElementById("sidebar-clock").textContent =
        formatTime();
}


/* =========================================
   14. API CONNECTION
========================================= */

async function fetchReadings() {
    if (isFetching) return;

    isFetching = true;

    try {
        const response = await fetch(`${API}/readings`);

        if (!response.ok) {
            throw new Error("Unable to retrieve sensor readings");
        }

        const data = await response.json();

        latestReadings = data.readings || [];
        checkEmergencyAlerts(latestReadings);
        dispatchedZones = data.dispatched_zones || [];

        renderSensors(latestReadings);
        renderDashboard(latestReadings);
        renderIncidents(latestReadings);

        updateFireEffects(latestReadings);

        document.getElementById("connection-status").textContent =
            "LIVE CONNECTED";

        lastApiReadings = latestReadings;

    } catch (error) {
        console.error("FloraShield API error:", error);

        document.getElementById("connection-status").textContent =
            "API OFFLINE";

    } finally {
        isFetching = false;
    }
}


/* =========================================
   15. FIRE SIMULATION
========================================= */

async function simulateFire() {
    const zone = document.getElementById("fire-zone").value;

    if (!zone) {
        alert("Please select a forest zone first.");
        return;
    }

    try {
        const response = await fetch(
            `${API}/simulate-fire/${encodeURIComponent(zone)}`,
            { method: "POST" }
        );

        const data = await response.json();

        if (!response.ok || data.error) {
            throw new Error(data.error || "Fire simulation failed");
        }

        activeFireZone = zone;

        await fetchReadings();

        

    } catch (error) {
        alert("Unable to activate simulation. Check the backend server.");
        console.error(error);
    }
}


async function resetSimulation() {
    try {
        const response = await fetch(`${API}/reset`, {
            method: "POST"
        });

        if (!response.ok) {
            throw new Error("Reset request failed");
        }

        activeFireZone = null;
        notifiedFireZones.clear();

document.getElementById("emergency-popup")
    ?.classList.remove("show");

if ("vibrate" in navigator) {
    navigator.vibrate(0);
}
        latestReadings = [];
        dispatchedZones = [];

        removeAllFires();

        await fetchReadings();

    } catch (error) {
        alert("Unable to reset simulation. Check the backend server.");
        console.error(error);
    }
}


/* =========================================
   16. START APPLICATION
========================================= */

function startApplication() {
    initializeForest();

    document.getElementById("simulate-fire")
        ?.addEventListener("click", simulateFire);

    document.getElementById("reset-simulation")
        ?.addEventListener("click", resetSimulation);

    fetchReadings();

    // Poll the backend every 3 seconds
    setInterval(fetchReadings, 3000);
}

startApplication();
let notifiedFireZones = new Set();

function showEmergencyPopup(reading) {
    let popup = document.getElementById("emergency-popup");

    if (!popup) {
        popup = document.createElement("div");
        popup.id = "emergency-popup";
        popup.className = "emergency-overlay";

        popup.innerHTML = `
            <div class="emergency-box">
                <div class="emergency-icon">🚨</div>
                <h1>EMERGENCY ALERT</h1>
                <h2>FIRE DETECTED!</h2>
                <span class="emergency-badge">HIGH RISK</span>

                <div class="emergency-details">
                    <p id="emergency-zone"></p>
                    <p id="emergency-temp"></p>
                    <p id="emergency-smoke"></p>
                </div>

                <button id="acknowledge-emergency">
                    ACKNOWLEDGE
                </button>
                <small>FLORASHIELD EMERGENCY SYSTEM</small>
            </div>
        `;

        document.body.appendChild(popup);

        popup.querySelector("#acknowledge-emergency")
            .addEventListener("click", () => {
                popup.classList.remove("show");
                popup.querySelector("#acknowledge-emergency")
    .addEventListener("click", () => {
        popup.classList.remove("show");
        stopEmergencyAlarm();
    });
            });
    }

    document.getElementById("emergency-zone").textContent =
        reading.zone;

    document.getElementById("emergency-temp").textContent =
        `Temperature: ${reading.temperature}°C`;

    document.getElementById("emergency-smoke").textContent =
        `Smoke Level: ${reading.smoke}%`;

    popup.classList.add("show");

    // Vibrate supported mobile devices
    if ("vibrate" in navigator) {
        navigator.vibrate([250, 100, 250, 100, 500]);
    }
}

function checkEmergencyAlerts(readings) {
    readings.forEach(reading => {
        if (
            reading.status === "HIGH RISK" &&
            !notifiedFireZones.has(reading.zone)
        ) {
            notifiedFireZones.add(reading.zone);
            showEmergencyPopup(reading);
        }
    });
}
let alarmInterval = null;
let alarmAudioContext = null;

function startEmergencyAlarm() {
    stopEmergencyAlarm();

    try {
        alarmAudioContext = new (
            window.AudioContext || window.webkitAudioContext
        )();

        const playBeep = () => {
            if (!alarmAudioContext) return;

            const oscillator = alarmAudioContext.createOscillator();
            const gain = alarmAudioContext.createGain();

            oscillator.type = "sawtooth";
            oscillator.frequency.value = 880;

            gain.gain.value = 0.12;

            oscillator.connect(gain);
            gain.connect(alarmAudioContext.destination);

            oscillator.start();
            oscillator.stop(alarmAudioContext.currentTime + 0.25);
        };

        playBeep();
        alarmInterval = setInterval(playBeep, 600);

    } catch (error) {
        console.error("Alarm sound error:", error);
    }
}

function stopEmergencyAlarm() {
    if (alarmInterval) {
        clearInterval(alarmInterval);
        alarmInterval = null;
    }

    if (alarmAudioContext) {
        alarmAudioContext.close();
        alarmAudioContext = null;
    }
}