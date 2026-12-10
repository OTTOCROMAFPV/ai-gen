import type { LampState } from './lights';
import type { CameraMode } from './post';

const TYPE_LABEL: Record<string, string> = {
  incandescent: 'incandescenza',
  sodium: 'sodio',
  fluorescent: 'fluorescente',
  sign: 'insegna',
  led: 'LED',
};

export interface SphereUI {
  kelvin: number;
  intensity: number;
}

export interface UIHandlers {
  onMode(mode: CameraMode): void;
  onEnv(key: 'rain' | 'fog' | 'halo', value: number): void;
  onArmSphere(): void;
  onSelectSphere(i: number): void;
  onSphere(i: number, s: Partial<SphereUI>): void;
  onRemoveSphere(i: number): void;
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, text?: string) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}

function slider(label: string, id: string, min: number, max: number, step: number, value: number, fmt: (v: number) => string, onInput: (v: number) => void) {
  const row = el('div', { class: 'row' });
  const out = el('output', {}, fmt(value));
  const input = el('input', { type: 'range', id, min: `${min}`, max: `${max}`, step: `${step}`, value: `${value}` }) as HTMLInputElement;
  input.addEventListener('input', () => {
    out.textContent = fmt(+input.value);
    onInput(+input.value);
  });
  row.append(el('label', { for: id }, label), input, out);
  return { row, input, out };
}

export class Panel {
  private sphereBox = el('div');
  private addBtn!: HTMLButtonElement;

  constructor(readonly root: HTMLElement, readonly lamps: LampState[], readonly h: UIHandlers) {
    root.hidden = false;
    root.append(el('h2', {}, 'Luci della foto'));
    for (const lamp of lamps) root.append(this.lampRow(lamp));

    root.append(el('h2', {}, 'Sfere di luce'));
    const bar = el('div', { class: 'spheres' });
    this.addBtn = el('button', { class: 'btn', id: 'add-sphere' }, '+ Aggiungi sfera') as HTMLButtonElement;
    this.addBtn.addEventListener('click', () => h.onArmSphere());
    bar.append(this.addBtn);
    root.append(bar, this.sphereBox, el('div', { class: 'hint' }, 'Clic sulla foto per posarla, trascina per spostarla.'));

    root.append(el('h2', {}, 'Atmosfera'));
    root.append(slider('Pioggia', 'rain', 0, 1, 0.01, 0, (v) => `${Math.round(v * 100)}%`, (v) => h.onEnv('rain', v)).row);
    root.append(slider('Nebbia', 'fog', 0, 0.12, 0.001, 0, (v) => v.toFixed(3), (v) => h.onEnv('fog', v)).row);
    root.append(slider('Aloni', 'halo', 0, 4, 0.01, 1, (v) => `${v.toFixed(1)}×`, (v) => h.onEnv('halo', v)).row);

    root.append(el('h2', {}, 'Fotocamera'));
    const seg = el('div', { class: 'seg' });
    const modes: [CameraMode, string][] = [['clean', 'Originale'], ['photo', 'Foto'], ['cctv', 'Sorveglianza']];
    for (const [mode, label] of modes) {
      const b = el('button', { 'data-mode': mode, 'aria-pressed': `${mode === 'clean'}` }, label);
      b.addEventListener('click', () => {
        seg.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', `${x === b}`));
        h.onMode(mode);
      });
      seg.append(b);
    }
    root.append(seg);
  }

  private lampRow(lamp: LampState) {
    const row = el('div', { class: 'lamp', 'data-light': lamp.info.id });
    const dot = el('span', { class: 'dot' });
    const c = lamp.info.color.map((x) => Math.round(Math.pow(Math.min(1, x), 1 / 2.2) * 255));
    dot.style.color = dot.style.background = `rgb(${c.join(',')})`;
    const name = el('div');
    name.append(el('div', { class: 'name' }, lamp.info.name), el('div', { class: 'kind' }, TYPE_LABEL[lamp.type] ?? lamp.type));
    const toggle = el('button', { class: 'toggle', 'aria-pressed': 'true', 'aria-label': `Accendi/spegni ${lamp.info.name}` });
    toggle.addEventListener('click', () => {
      const on = toggle.getAttribute('aria-pressed') !== 'true';
      toggle.setAttribute('aria-pressed', `${on}`);
      row.classList.toggle('off', !on);
      lamp.setOn(on);
    });
    const range = el('input', { type: 'range', min: '0', max: '2', step: '0.01', value: '1', 'aria-label': `Intensità ${lamp.info.name}` }) as HTMLInputElement;
    range.addEventListener('input', () => {
      lamp.target = +range.value;
    });
    row.append(dot, name, toggle, range);
    return row;
  }

  setArmed(armed: boolean): void {
    this.addBtn.classList.toggle('armed', armed);
    this.addBtn.textContent = armed ? 'Clic sulla foto…' : '+ Aggiungi sfera';
  }

  renderSpheres(spheres: SphereUI[], selected: number): void {
    this.sphereBox.replaceChildren();
    if (!spheres.length) return;
    const chips = el('div', { class: 'spheres' });
    spheres.forEach((_, i) => {
      const c = el('button', { class: 'chip', 'aria-pressed': `${i === selected}`, 'data-sphere': `${i}` }, `Sfera ${i + 1}`);
      c.addEventListener('click', () => this.h.onSelectSphere(i));
      chips.append(c);
    });
    this.sphereBox.append(chips);
    const s = spheres[selected];
    if (!s) return;
    this.sphereBox.append(
      slider('Intensità', 'sphere-int', 0, 6, 0.01, s.intensity, (v) => v.toFixed(2), (v) => this.h.onSphere(selected, { intensity: v })).row,
      slider('Colore', 'sphere-k', 1800, 7500, 50, s.kelvin, (v) => `${Math.round(v)}K`, (v) => this.h.onSphere(selected, { kelvin: v })).row,
    );
    const rm = el('button', { class: 'btn' }, 'Rimuovi');
    rm.addEventListener('click', () => this.h.onRemoveSphere(selected));
    this.sphereBox.append(rm);
  }
}
