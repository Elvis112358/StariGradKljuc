/**
 * Ulazi u oživljena mjesta. Kad se posjetilac približi, iznad mjesta se pojavi svijetla vrata; mjesto se već tada učitava, a klik ga otvara.
 * Izgledom se namjerno razlikuju od tačaka i dugmadi: to je jedini znak u samom prizoru.
 */
const DOOR = '<svg viewBox="0 0 48 48" aria-hidden="true"><circle class="krug" cx="24" cy="24" r="22"/><circle class="tok" cx="24" cy="24" r="22" pathLength="100"/><path class="svjetlo" d="M16.5 36V21.5a7.5 7.5 0 0 1 15 0V36z"/><path class="luk" d="M13 36V21.5a11 11 0 0 1 22 0V36M10.5 36h27"/></svg>';

/** Mjesto na ekranu, uvijek unutar slobodnog dijela: vrata koja su blizu a van kadra stoje na rubu. */
export function onScreen([x, y, w], { width, height, top = 120, bottom = 170, side = 90 }, close) {
  const behind = w <= 0; let px = (x * 0.5 + 0.5) * width, py = (0.5 - y * 0.5) * height;
  if (behind) { px = x > 0 ? 0 : width; py = height * 0.55; }
  const out = behind || px < 0 || px > width || py < 0 || py > height;
  if (out && !close) return null;
  return [Math.min(width - side, Math.max(side, px)), Math.min(height - bottom, Math.max(top, py))];
}

/** Vrata koja bi se preklopila razmaknu se vodoravno, svaka na svoju stranu. Red im se ne mijenja, da ne skaču dok kamera kruži. `low` i `top` su ivice ekrana: par koji bi izašao pomjeri se zajedno. */
export function apart(list, wide = 158, high = 112, low = -Infinity, top = Infinity) {
  for (let i = 0; i < list.length; i++) for (let k = i + 1; k < list.length; k++) {
    const a = list[i], b = list[k], dx = b[1] - a[1], dy = Math.abs(b[2] - a[2]); if (dy >= high) continue;
    const need = wide * Math.min(1, (high - dy) / 40), lack = need - Math.abs(dx); if (lack <= 0) continue;
    const s = dx < -need * 0.5 ? -1 : 1, move = s > 0 ? need - dx : -need - dx; a[1] -= move / 2; b[1] += move / 2;
    const over = Math.max(0, low - Math.min(a[1], b[1])) - Math.max(0, Math.max(a[1], b[1]) - top); a[1] += over; b[1] += over;
  }
  return list;
}

export function ulazi({ host, camera, places, open }) {
  const box = document.createElement('div'); box.className = 'ulazi'; host.append(box);
  const all = places.map((p) => {
    const b = document.createElement('button'); b.className = 'ulaz'; b.type = 'button'; b.dataset.mjesto = p.name; b.hidden = true;
    b.innerHTML = `${DOOR}<span></span>`; b.lastChild.textContent = p.label;
    b.onclick = () => open(p.name); box.append(b);
    return { ...p, b, asked: false, on: false, v: camera.position.clone() };
  });
  return {
    all,
    /** `allowed(name)` kaže smije li se mjesto sada ponuditi, i koliko puta dalje nego inače. `room` je slobodan dio ekrana. Zove se za svaku nacrtanu sliku. */
    update(allowed, room) {
      const width = host.clientWidth, height = host.clientHeight, shown = [];
      for (const p of all) {
        const more = allowed(p.name), near = p.near * more, at = more ? p.at() : null, far = at ? Math.hypot(at[0] - camera.position.x, at[1] - camera.position.y, at[2] - camera.position.z) : Infinity;
        if (far < near * 1.35 && !p.asked) { p.asked = true; Promise.resolve(p.load()).catch(() => { p.fails = (p.fails ?? 0) + 1; setTimeout(() => { p.asked = false; }, 15000 * 2 ** Math.min(p.fails, 5)); }); } // bez mreže se ne pokušava stalno; klik na vrata pokuša odmah
        let spot = null;
        if (far < near) { p.v.set(...at).applyMatrix4(camera.matrixWorldInverse); const front = -p.v.z; p.v.applyMatrix4(camera.projectionMatrix); spot = onScreen([p.v.x, p.v.y, front], { width, height, ...room }, far < 14 || room?.edge); }
        if (!!spot !== p.on) { p.on = !!spot; p.b.hidden = !p.on; }
        if (spot) shown.push([p, ...spot]);
      }
      apart(shown, 158, 112, room?.side, room ? width - room.side : undefined);
      for (const [p, x, y] of shown) p.b.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-32px)`;
    },
    busy(name, on) { for (const p of all) if (p.name === name) p.b.classList.toggle('ceka', on); },
    /** Poslije oslobađanja memorije snimak treba ponovo tražiti. */
    forget(name) { for (const p of all) if (p.name === name) p.asked = false; },
  };
}
