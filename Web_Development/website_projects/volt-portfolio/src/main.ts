import './style.css'

// --- State & Config ---
const skills = [
  { name: 'TypeScript', power: '95%' },
  { name: 'Moltbot Architecture', power: '88%' },
  { name: 'Anthropic SDK', power: '92%' },
  { name: 'Neural Trading', power: '85%' },
  { name: 'Security Protocols', power: '90%' }
];

const projects = [
  { title: 'Nexus Trade AI', status: 'ONLINE', nodes: 24, tech: 'RNN / LSTM' },
  { title: 'Moltworker System', status: 'STABLE', nodes: 12, tech: 'Node.js / Render' },
  { title: 'Cyber Sentinel', status: 'ACTIVE', nodes: 40, tech: 'Zero Trust' }
];

// --- Canvas Logic (Moving Wires) ---
const canvas = document.getElementById('canvas-overlay') as HTMLCanvasElement;
const ctx = canvas.getContext('2d')!;

let width = window.innerWidth;
let height = window.innerHeight;
canvas.width = width;
canvas.height = height;

interface Point { x: number; y: number; vy: number }
const wires: Point[] = Array.from({ length: 15 }, () => ({
  x: Math.random() * width,
  y: Math.random() * height,
  vy: 2 + Math.random() * 5
}));

function animate() {
  ctx.clearRect(0, 0, width, height);
  ctx.strokeStyle = '#00f2ff';
  ctx.lineWidth = 1;

  wires.forEach(wire => {
    ctx.beginPath();
    ctx.moveTo(wire.x, 0);
    ctx.lineTo(wire.x, wire.y);
    ctx.stroke();

    // Spark at bottom
    if (Math.random() > 0.95) {
      ctx.fillStyle = '#fff';
      ctx.beginPath();
      ctx.arc(wire.x, wire.y, 3, 0, Math.PI * 2);
      ctx.fill();
    }

    wire.y += wire.vy;
    if (wire.y > height) wire.y = 0;
  });

  requestAnimationFrame(animate);
}

// --- Scroll Effects ---
const progressBar = document.getElementById('progress-bar')!;
const shockLayer = document.getElementById('shock-layer')!;

window.addEventListener('scroll', () => {
  const winScroll = document.body.scrollTop || document.documentElement.scrollTop;
  const height = document.documentElement.scrollHeight - document.documentElement.clientHeight;
  const scrolled = (winScroll / height) * 100;
  progressBar.style.width = scrolled + "%";

  // Trigger occasional "Shock" effect on scroll speed
  if (Math.random() > 0.99) {
    triggerShock();
  }
});

function triggerShock(element?: HTMLElement) {
  shockLayer.style.opacity = '0.3';
  if (element) element.classList.add('shocked');

  setTimeout(() => {
    shockLayer.style.opacity = '0';
    if (element) element.classList.remove('shocked');
  }, 150);
}

// --- Dynamic Injection ---
const skillContainer = document.getElementById('skills-grid')!;
skills.forEach(skill => {
  const el = document.createElement('div');
  el.className = 'power-panel';
  el.innerHTML = `
    <div style="font-size: 0.7rem; opacity: 0.5;">SKILL_MODULE</div>
    <div style="font-size: 1.5rem; font-weight: bold; margin: 10px 0;">${skill.name}</div>
    <div style="height: 4px; background: #222; margin-top: 10px;">
      <div style="width: ${skill.power}; height: 100%; background: var(--neon-blue); box-shadow: 0 0 10px var(--neon-blue);"></div>
    </div>
  `;
  el.onclick = () => {
    triggerShock(el);
    updateTerminal(`Accessing ${skill.name} module... [SAFE]`);
  };
  skillContainer.appendChild(el);
});

const projectContainer = document.getElementById('projects-list')!;
projects.forEach(proj => {
  const el = document.createElement('div');
  el.className = 'power-panel';
  el.innerHTML = `
    <div style="display: flex; justify-content: space-between;">
      <h3>${proj.title}</h3>
      <span style="color: #0f0;">[ ${proj.status} ]</span>
    </div>
    <p style="margin: 10px 0; opacity: 0.7;">Tech: ${proj.tech}</p>
    <div style="font-size: 0.8rem; opacity: 0.5;">NODES_SYNCED: ${proj.nodes}</div>
  `;
  el.onclick = () => {
    triggerShock(el);
    updateTerminal(`Analyzing circuit: ${proj.title}... OK`);
  };
  projectContainer.appendChild(el);
});

function updateTerminal(msg: string) {
  const term = document.getElementById('terminal-output')!;
  term.innerHTML = `> ${msg}<br>` + term.innerHTML;
}

// Start
animate();
updateTerminal('Booting VoltOS High Precision Kernel...');
updateTerminal('Power Grid: STABLE');
