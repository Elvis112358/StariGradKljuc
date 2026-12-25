/** Snimljena mjesta: gdje kamera stoji, kuda gleda početni kadar i šta se u snimku kreće. Oko i smjer dolaze iz tools/film. */
const unit = (deg) => [Math.cos(deg * Math.PI / 180), Math.sin(deg * Math.PI / 180), 0];
const AP = 3.2, side = (deg, d, z) => { const n = unit(deg); return [n[0] * d, n[1] * d, z]; }, right = (deg) => { const n = unit(deg); return [n[1], -n[0], 0]; };
const SUN = [212, 46].map((v) => v * Math.PI / 180), tilt = -3 * Math.PI / 180, wall = unit(117.5);

export const FILMS = {
  logor: {
    folder: 'logor', eye: [475.2, 303.6, 2.9], az: 223.32, reach: 1.6, start: { yaw: 0.02, pitch: 0.0, fov: 58 },
    label: 'Snimak iz logora: šatori i ljudi na livadi, iza njih Sana i tvrđava na stijeni. Povucite da se osvrnete.',
    fire: [4.50, -3.40, -13.59], level: -5.94, flags: [[-0.729, 0.240, 0.095, 0.027], [2.600, 0.195, -0.150, 0.022], [-1.363, 0.141, 0.032, 0.013], [-1.955, 0.287, -0.016, 0.020]], loop: 'grije', sound: { river: 0.95, fire: 0.32 },
  },
  sokak: {
    folder: 'selo', eye: [154, 141.5, 1.66], az: 192.6, reach: 1.6, start: { yaw: 0, pitch: 0.06, fov: 60 },
    label: 'Snimak iz podgrađa: kuće od brvana pokrivene šimlom, kmetovi, vlastela i stoka, a gore tvrđava. Povucite da se osvrnete.',
    fire: [0, -1000, -1], level: -120, floor: [-1.66, 0], sound: { river: 2.6, mix: [0.16, 0, 1.5] },
  },
  crkva: {
    folder: 'crkva', eye: [81.5, 177, 1.66], az: 33.69, reach: 1.6, start: { yaw: 0.1, pitch: -0.01, fov: 78 },
    label: 'Snimak s platoa kod crkve: ljudi pred vratima, klesar kod stećaka i dolina Sane ispod njih. Povucite da se osvrnete.',
    fire: [0, -1000, -1], level: -120, floor: [-1.66, 0], sound: { river: 2.2, mix: [0.12, 0, 1.4], birds: 0.9, work: 0.5 },
  },
  tabor: {
    folder: 'tabor', eye: [1.6, 8.6, 1.65], az: 232.74, reach: 1.4, start: { yaw: 0.02, pitch: 0.05, fov: 62 },
    label: 'Snimak iz dvorišta Tabora: osmanska posada oko vatre, zapovjednik, konj i oružje između bedema i kula. Povucite da se osvrnete.',
    fire: [-1.2, -1.66, -5.4], level: -120, floor: [-1.65, 0], sound: { fire: -0.22, mix: [0.05, 0.9, 1.1] },
  },
  dvor: {
    folder: 'dvor', eye: [145.4, -63.3, 1.66], az: 280.4, reach: 1.4, start: { yaw: 0.02, pitch: 0.09, fov: 62 },
    label: 'Snimak iz dvorišta tvrđave: gospodar sa sokolom, gospođa, osedlan konj i straža ispod četvrtaste kule, iza vas kuće i bunar. Povucite da se osvrnete.',
    fire: [0, -1000, -1], level: -120, floor: [-1.66, 0], sound: { mix: [0.08, 0, 1], birds: 1.2, work: 0.9 },
  },
  soba: {
    folder: 'kula', inside: true, abs: true, eye: [71, -48, 12], az: -39.54, reach: 0.7, start: { yaw: -0.10, pitch: -0.04, fov: 62 },
    label: 'Soba u glavnoj kuli: ognjište, svijeće, prozor prema dolini i portret kralja na zidu.',
    at: [1.564, -0.860, 1.62], sound: { fire: -0.51, mix: [0, 1.5, 0.35] },
    flames: [[-1.684, 2.325, 0.736], [-0.930, 2.718, 0.701], [-1.782, -0.535, 0.824]], hearth: [-3.243, 1.022, 0.10],
    sun: [Math.sin(SUN[0]) * Math.cos(SUN[1]), Math.cos(SUN[0]) * Math.cos(SUN[1]), Math.sin(SUN[1])],
    win: { at: side(252.5, AP + 1.5, 2.0), out: unit(252.5), right: right(252.5), w: 0.80 },
    portrait: { at: [-1.457 - wall[0] * 0.012, 2.799 - wall[1] * 0.012, 1.52], right: right(117.5), up: [wall[0] * Math.sin(tilt), wall[1] * Math.sin(tilt), Math.cos(tilt)], out: [-wall[0], -wall[1], 0], w: 0.35, h: 0.52 },
    king: [{ az: -54.818, el: -9.093, half: 0.32661, ratio: 2 / 3, far: 3.797 }, { az: -118.585, el: -13.563, half: 0.48466, ratio: 2 / 3, far: 2.559 }],
    click(api, yaw, pitch) { const p = api.portraitAt; if (Math.hypot(yaw - p[0], pitch - p[1]) < 0.25) api.call(); return true; },
  },
};
