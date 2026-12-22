/**
 * Kamera prati ruku i ostaje tačno gdje je puštena. OrbitControls inače klizi dalje, i to po sličici:
 * što je računar sporiji, to se kadar duže pomjera sam. Ovdje se zaostatak mjeri vremenom, a na kraju poteza briše.
 */
export function steady(control) {
  control.enableDamping = true;
  control.addEventListener('end', () => { control._sphericalDelta.set(0, 0, 0); control._panOffset.set(0, 0, 0); });
  return (dt) => { control.dampingFactor = 1 - Math.exp(-dt * 24); control.update(); };
}
