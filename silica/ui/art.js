// Original line drawing. Local screen and keyboard coordinates are projected
// independently so key spacing and the screen grid stay sharp at every scale.
function laptop() {
  let keys = "",
    mesh = "",
    ticks = "";
  for (let row = 0; row < 6; row++) {
    let widths =
      row == 5
        ? [16, 16, 16, 87, 16, 16, 16, 16, 16]
        : [14 + row * 2, ...Array(12).fill(15), 24 - row * 2];
    let x = 20;
    widths.forEach((w, col) => {
      keys += `<rect x="${x}" y="${17 + row * 12}" width="${w - 2}" height="10" rx="2" fill="#333831" stroke-width="0.6"/>
      <path d="M${x + 2} ${25 + row * 12} h${w - 6}" stroke="#969b8f" stroke-width=".7"/>
      <path d="M${x + 4} ${20 + row * 12} h${col === 3 && row === 5 ? 74 : 2.4}" stroke="#efefe6" stroke-width="1.1"/>`;
      x += w;
    });
  }
  for (let i = 0; i < 20; i++) {
    const pts = [];
    for (let j = 0; j <= 64; j++) {
      const x = j * 4;
      const peak = (center, width) => Math.exp(-(((x - center) / width) ** 2));
      const y =
        77 +
        i * 3.9 -
        peak(84 + i * 4, 37) * (40 + 12 * Math.sin(i * 0.23)) -
        peak(168 - i * 2, 30) * 23 -
        peak(195 + i, 26) * 26 +
        6 * Math.sin(x * 0.061 + i * 0.23);
      pts.push(x + "," + y.toFixed(1));
    }
    mesh += `<polyline points="${pts.join(" ")}" stroke="#64764c" stroke-width="1.12" fill="none"/>`;
  }
  for (let i = 0; i < 24; i++)
    ticks += `<path d="M${15 + i * 9.7} 0v4 M${15 + i * 9.7} 158v-4"/>`;
  return `<svg viewBox="0 0 420 322" class="laptop" aria-hidden="true" fill="none" stroke-linejoin="round" stroke="#383d34" stroke-width="1.45">
    <defs>
      <pattern id="hatch" patternUnits="userSpaceOnUse" width="4" height="4"><path d="M0 4L4 0" stroke="#919580" stroke-width=".8"/></pattern>
      <pattern id="holes" patternUnits="userSpaceOnUse" width="3" height="3"><circle cx="1" cy="1" r=".6" fill="#595c50" stroke="none"/></pattern>
      <clipPath id="screen"><rect x="10" y="10" width="240" height="135" /></clipPath>
    </defs>
    <g stroke="#919682" stroke-width=".85">
      <path d="M7 227L407 311M20 147L412 280M29 299L409 114M42 190L392 21M376 62V292M38 165V271" stroke-dasharray="4 5"/>
      <path d="M9 52h12m-6 -6v12M395 174h12m-6 -6v12M68 282h12m-6 -6v12M40 106h12m-6 -6v12" stroke="#626854" stroke-width="1.4"/>
    </g>
    <path d="M22 229L148 153L392 229L252 314Z" fill="url(#hatch)" stroke="none"/>
    <path d="M25 215V222Q25 227 33 229L244 302Q253 305 260 301L371 230V215" fill="#babcb0"/>
    <path d="M253 294V303L371 230V218Z" fill="#55594f"/>
    <path d="M269 290l10 -6m4 -3 12 -8m35 -21 12 -8m4 -3 9 -6" stroke="#f3f1e7" stroke-width="2.6"/>
    <g transform="matrix(.88 .304 -.8 .5 141 142)">
      <rect x="0" y="0" height="146" width="260" rx="7" fill="#e8e8dd"/>
      <rect x="16" y="14" height="77" width="228" rx="4" fill="#b0b2a5"/>
      <path d="M4 16h9v74H4z M247 16h9v74h-9z" fill="url(#holes)" stroke="none"/>
      ${keys}
      <rect x="87" y="97" height="43" width="86" rx="3" fill="#d9dbcf"/>
      <path d="M94 143h72" stroke-width="3" />
    </g>
    <g transform="matrix(.88 .304 -.18 .793 169 17)">
      <rect x="4" y="-3" width="260" height="158" rx="7" fill="#b2b5a9"/>
      <rect x="0" y="0" width="260" height="158" rx="7" fill="#363b32"/>
      <rect x="10" y="10" width="240" height="135" rx="1" fill="#e4e8d8"/>
      <circle cx="130" cy="5" r="1.5" stroke="none" fill="#f3f1e7"/>
      <path d="M20 20h22m-22 4h12m192 -4h15" stroke="#889477" stroke-width="1.5"/>
      <g clip-path="url(#screen)">${mesh}</g>
      <path d="M7 157h246" stroke="#919485" stroke-width="2"/>
    </g>
    <path d="M145 145l33 11m147 50 36 12" stroke-width="5"/>
  </svg>`;
}

const paths = {
  assistant:
    "M20 15a3 3 0 0 1-3 3H9l-5 3V6a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3z M8 9h8M8 13h5",
  overview: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  ram: "M2 6h20v11H2z M4 17v2m4-2v2m4-2v2m4-2v2m4-2v2M6 10v3m4-3v3m4-3v3m4-3v3",
  disk: "M2 13l3-9h14l3 9v6H2z M2 13h20M6 16h.5M10 16h.5",
  shield: "M12 2l8 3v6q0 7-8 11-8-4-8-11V5z M8.5 11l2.5 2.5 5-5",
  settings:
    "M10 3v4M10 11v10M3 9h5m4 0h9 M14 3v10m0 4v4M3 15h9m4 0h5 M8 7h4v4H8z M12 13h4v4h-4z",
  sliders:
    "M3 7h4m4 0h10M3 17h10m4 0h4 M11 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0M17 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  cpu: "M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3M19 9h3m-3 6h3",
  battery: "M2 7h17v10H2z M22 11v2 M6 10v4m4-4v4",
  laptop: "M4 5h16v12H4z M2 19h20",
  plus: "M12 5v14M5 12h14",
  chevron: "M6 9l6 6 6-6",
  arrow: "M6 18 18 6M6 6h12v12",
  up: "M12 20V4m-7 7 7-7 7 7",
  check: "m5 12 5 5 9-10",
  activity: "M2 12h5l3-9 4 18 3-9h5",
  download: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  clock: "M3 12a9 9 0 1 0 3-6L3 9m0-6v6h6m3-2v6l3 2",
  refresh:
    "M20 10a8 8 0 0 0-14-4L3 9m0-6v6h6M4 14a8 8 0 0 0 14 4l3-3m0 6v-6h-6",
  trace: "M3 6h3v3H3zM10 7h11M3 15h3v3H3zM10 16h11",
  flask: "M9 3h6M10 3v6L4 19q-1 2 1 2h14q2 0 1-2L14 9V3 M8 14h8",
  terminal: "M3 4h18v16H3zM7 9l3 3-3 3m6 0h4",
  close: "M5 5l14 14M5 19 19 5",
  menu: "M3 5h18M3 12h18M3 19h18",
  info: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v5M12 8v.2",
  file: "M5 3h10l4 4v14H5z M14 3v5h5 M9 12h6m-6 4h6",
  chip: "M4 4h16v16H4z M8 8h8v8H8z",
  lock: "M5 10h14v10H5z M8 10V7a4 4 0 0 1 8 0v3M12 14v2",
};
const icon = (name, size = 18) =>
  `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`;
const mark = `<svg aria-hidden="true" viewBox="0 0 36 36" width="36" height="36" fill="currentColor"><path d="M1 11 18 2l17 9-17 9zM1 18l4-2.2L18 23l13-7.2 4 2.2-17 9zM1 25l4-2.2L18 30l13-7.2 4 2.2-17 9z"/></svg>`;
