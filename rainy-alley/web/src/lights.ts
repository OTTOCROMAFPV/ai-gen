import type { LightInfo, LightType } from './assets';

/** Small deterministic PRNG: the recorded video must come out identical every run. */
export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

type RGB = [number, number, number];
const WHITE: RGB = [1, 1, 1];

/** Planck's law at three representative wavelengths (nm). */
function planck(lambdaNm: number, T: number): number {
  const l = lambdaNm * 1e-9;
  return 1 / (l ** 5 * (Math.exp(0.014388 / (l * T)) - 1));
}

/**
 * Colour change of a filament relative to its rated 2700 K, luminance-normalised.
 * Exactly (1, 1, 1) at 2700 K, so an undimmed lamp leaves the photo untouched.
 */
export function filamentTint(T: number, ref = 2700): RGB {
  if (T === ref) return [1, 1, 1];
  const r = planck(610, T) / planck(610, ref);
  const g = planck(550, T) / planck(550, ref);
  const b = planck(465, T) / planck(465, ref);
  const y = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return [r / y, g / y, b / y];
}

/** Filament temperature for a brightness factor k (k = 1: rated 2700 K). */
export function filamentTemperature(k: number): number {
  if (k === 1) return 2700;
  if (k > 1) return 2700 * k ** 0.12;
  return 1000 + 1700 * Math.max(k, 0) ** 0.35;
}

/** A flicker pattern: alternating [on, off] durations in seconds, then steady. */
function strikePattern(rng: () => number, blinks: [number, number], window: number): number[] {
  const n = blinks[0] + Math.floor(rng() * (blinks[1] - blinks[0] + 1));
  const seg: number[] = [];
  let total = 0;
  for (let i = 0; i < n; i++) {
    const on = 0.03 + rng() * 0.09;
    const off = 0.05 + rng() * 0.16;
    seg.push(on, off);
    total += on + off;
  }
  const s = window / Math.max(total, window);
  return seg.map((x) => x * s);
}

/**
 * Behaviour of one physical lamp. The UI sets `on` and `target` (brightness, 0..2);
 * `update(dt)` advances with a fixed time step and yields the brightness factor `k`
 * and colour multiplier `tint` the shader uses.
 */
export class LampState {
  on = true;
  target = 1;
  k = 1;
  tint: RGB = [1, 1, 1];
  /** seconds since the lamp was last switched on */
  private sinceOn = 1e9;
  private pattern: number[] = [];
  private flickerLevel: number[] = [];
  private rng: () => number;

  constructor(readonly info: LightInfo, seed: number) {
    this.rng = mulberry32(seed);
  }

  get type(): LightType {
    return this.info.type;
  }

  setOn(on: boolean): void {
    if (on === this.on) return;
    this.on = on;
    if (on) {
      this.sinceOn = 0;
      if (this.type === 'fluorescent') this.pattern = strikePattern(this.rng, [2, 4], 0.9);
      else if (this.type === 'sign') this.pattern = strikePattern(this.rng, [1, 3], 0.6);
      else this.pattern = [];
      this.flickerLevel = this.pattern.map(() => 0.55 + this.rng() * 0.45);
    }
  }

  /** The level the lamp is heading to right now. */
  private goal(): number {
    return this.on ? this.target : 0;
  }

  private approach(goal: number, tau: number, dt: number): void {
    this.k += (goal - this.k) * (1 - Math.exp(-dt / tau));
    if (Math.abs(this.k - goal) < 1e-4) this.k = goal; // snap: k = 1 must be exactly 1
  }

  update(dt: number): void {
    this.sinceOn += dt;
    const goal = this.goal();
    const t = this.sinceOn;
    switch (this.type) {
      case 'incandescent': {
        // thermal inertia of the filament; dimmer filament = lower colour temperature
        this.approach(goal, goal > this.k ? 0.07 : 0.12, dt);
        this.tint = filamentTint(filamentTemperature(this.k));
        break;
      }
      case 'sodium': {
        // high-pressure sodium: strikes dim and red, reaches orange after ~3 s
        if (!this.on) {
          this.approach(0, 0.25, dt);
          break;
        }
        const warm = smoothstep(0.0, 3.0, t);
        const level = t >= 3.2 ? 1 : 0.12 + 0.88 * smoothstep(0.2, 3.2, t);
        this.k = level === 1 ? this.target : this.target * level;
        this.tint = warm >= 1 ? WHITE : mix3([1.5, 0.42, 0.28], WHITE, warm);
        break;
      }
      case 'fluorescent':
      case 'sign': {
        if (!this.on) {
          this.approach(0, 0.02, dt);
          break;
        }
        let acc = 0;
        let level = 1;
        for (let i = 0; i < this.pattern.length; i++) {
          const start = acc;
          acc += this.pattern[i];
          if (t < acc) {
            level = i % 2 === 0 ? this.flickerLevel[i] * smoothstep(start, start + 0.012, t) : 0.0;
            break;
          }
        }
        if (t >= acc) this.approach(this.target, 0.015, dt);
        else this.k = this.target * level;
        // a tube that is still striking is a little cooler and greener
        this.tint = this.type === 'fluorescent' && t < acc ? [0.9, 1.05, 1.1] : WHITE;
        break;
      }
      case 'led':
      default:
        this.approach(goal, 0.015, dt);
        this.tint = WHITE;
    }
  }
}

function smoothstep(a: number, b: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
}

function mix3(a: RGB, b: RGB, t: number): RGB {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}
