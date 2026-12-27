// Ambiente "diga" e tormenta di sabbia. Tutto dipende solo dal tempo: anteprima e file esportato coincidono.
import * as T from 'three';
import { sPos } from './logica.js';
const casi = s => () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
const RUM = `float h(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
float bil(vec3 p){float s=0.,a=.55;for(int i=0;i<4;i++){s+=a*(1.-abs(2.*n(p)-1.));p=p*2.07+3.1;a*=.5;}return s;}`;

// Istante in cui il protagonista passa per la quota z: il crollo lo insegue.
export function passaggio(S) {
  const s = S.sogg.find(x => !x.comp && x.azione !== 'fermo'); if (!s) return z => 1.5 + (z + 90) * .11;
  const P = []; for (let i = 0; i <= 400; i++) P.push([i / 400 * S.dur, sPos(S, s, i / 400 * S.dur)[2]]);
  return z => { if (z <= P[0][1]) return -1.2 + (z + 90) * .03; for (const [t, q] of P) if (q >= z) return t; return S.dur + 5; };
}

export function faiDiga({ M, mesh, box, molti, terreno, G, g, r }) {
  const gr = new T.Group(), cor = new T.Color();
  const suolo = terreno((x, z) => g(x, z, true), u => u * (.25 + .75 * Math.abs(u)) * 280, 250, 150, 340, (x, z, k) => { const y = g(x, z, true), n = r(); if (y < -1.5) k.set(['#a8693c', '#8f5631', '#b97b48'][Math.abs(Math.floor(y / 3.2 + Math.sin(x * .05))) % 3]).multiplyScalar(.8 + n * .3); else k.set('#c99559').multiplyScalar(.86 + n * .18); return y < -1.5 ? (n - .5) * 1.2 : 0; });
  gr.add(suolo);
  const ro = []; for (let i = 0; i < 260; i++) { const x = (r() < .5 ? -1 : 1) * (5 + Math.pow(r(), 1.6) * 110), z = 2 + r() * 130, q = .12 + r() * r() * 1.5; ro.push({ p: [x, g(x, z, true), z], s: [q, q * .65, q * .9], r: [r(), r() * 6, r()] }); }
  for (let i = 0; i < 26; i++) { const x = (r() - .5) * 420, z = r() < .5 ? -120 - r() * 90 : 110 + r() * 120, q = 12 + r() * 20; if (Math.abs(x) < 34) continue; ro.push({ p: [x, 2, z], s: [q * 1.3, q * (.5 + r() * .8), q], r: [0, r() * 6, 0] }); }
  gr.add(molti(G.ico, M('#9a5f38'), ro));
  // blocchi della diga: p centro, s misure, f segmento, l livello
  const B = [], add = (p, s, f, l, c) => B.push({ p, s, f, l, c, a: r(), b: r(), d: r() - .5 });
  for (let i = 0; i < 15; i++) {
    const z = -3 - i * 6; for (const x of [-1, 1]) { for (const q of [-1.5, 1.5]) add([x * 1.9, -.6, z + q], [3.78, 1.2, 2.96], i, 0, .86); add([x * 3.62, .5, z], [.34, 1, 5.92], i, 0, 1.12); add([x * 3.62, 1.06, z], [.5, .14, 5.94], i, 0, 1.2); }
    for (let l = 0; l < 6; l++) { const a = -1.2 - l * 7.5, sp = 7.6 + Math.max(0, l * 7.5 - 3) * .62; for (const m of [0, 1]) add([-3.8 + sp * (m ? .75 : .25), a - 3.75, z], [sp / 2 - .03, 7.44, 5.93], i, l + 1, .94 + .1 * ((i + l) % 2)); }
    if (i % 2 === 0) { add([3.62, 3.4, z + 2], [.13, 4.8, .13], i, 0, .4); add([2.9, 5.75, z + 2], [1.5, .1, .16], i, 0, .4); }
  }
  const mt = M('#b8aa97'), im = new T.InstancedMesh(G.box, mt.luce, B.length); im.userData.m = mt; im.castShadow = im.receiveShadow = true; im.frustumCulled = false; B.forEach((b, i) => im.setColorAt(i, cor.setScalar(b.c * (.93 + b.a * .12)))); gr.add(im);
  // crepe sul piano stradale e sul paramento
  const C = []; for (let i = 0; i < 15; i++) for (let j = 0; j < 9; j++) { const z = -i * 6 - r() * 6; let x = (r() - .5) * 5, q = z, an = r() * 6.28; for (let k = 0; k < 4; k++) { const l = .5 + r() * .9; an += (r() - .5) * 1.3; const nx = x + Math.cos(an) * l, nz = q + Math.sin(an) * l; if (Math.abs(nx) < 3.3) C.push({ p: [(x + nx) / 2, .012, (q + nz) / 2], s: [l, .015, .025 + r() * .045], an: -an, f: Math.min(14, Math.max(0, Math.floor(-((q + nz) / 2) / 6))), r: r() }); x = nx; q = nz; } }
  const cm = M('#2b211a'), ci = new T.InstancedMesh(G.box, cm.luce, C.length); ci.userData.m = cm; ci.frustumCulled = false; gr.add(ci);
  // torre di presa: cade di traverso dietro di lui
  const to = new T.Group(), tc = M('#a99b88'); to.add(box(tc, [0, 6.5, 0], [4.6, 13, 4.6]), box(M('#8d7f6d'), [0, 13.3, 0], [5.6, .8, 5.6]), box(tc, [0, 14.7, 0], [3.4, 2.2, 3.4]), box(M('#5e5346'), [2.33, 1.2, 0], [.08, 2.3, 1.2])); for (let y = 3; y < 12; y += 3) for (const z of [-1.2, 1.2]) to.add(box(M('#2f2b27'), [2.33, y + 1.2, z], [.08, 1.4, .7])); to.position.set(-6.3, 0, -33); gr.add(to, box(tc, [-6.3, -9.5, -33], [5, 19, 5]));
  // polvere
  const N = 15 * 26 + 130, pg = new T.InstancedBufferGeometry(); pg.index = new T.PlaneGeometry(2, 2).index; pg.setAttribute('position', new T.PlaneGeometry(2, 2).attributes.position); const o = new Float32Array(N * 4), e = new Float32Array(N * 4); pg.setAttribute('o', new T.InstancedBufferAttribute(o, 4)); pg.setAttribute('e', new T.InstancedBufferAttribute(e, 4)); pg.instanceCount = N;
  const pm = new T.ShaderMaterial({ transparent: true, depthWrite: false, glslVersion: T.GLSL3, uniforms: { t: { value: 0 }, c: { value: new T.Color('#c79a66') } }, vertexShader: `in vec4 o,e;uniform float t;out vec2 v;out float a,s;void main(){float k=t-o.w;v=position.xy;s=e.w;a=k<0.?0.:smoothstep(0.,.25,k)*exp(-k*mix(.62,2.2,step(e.z,1.5)))*mix(.42,.28,step(e.z,1.5));float q=1.-exp(-k*1.3);vec3 p=o.xyz+vec3(e.x*q,e.z*q*1.1-.1*k,e.y*q+k*.8);vec4 m=viewMatrix*vec4(p,1.);float z=k<0.?0.:e.z*(.35+.95*q+.12*k);float r=s*6.28+k*.25;m.xy+=mat2(cos(r),sin(r),-sin(r),cos(r))*position.xy*z;gl_Position=projectionMatrix*m;a*=smoothstep(.4,2.5,-m.z);}`, fragmentShader: `in vec2 v;in float a,s;uniform vec3 c;uniform float t;out vec4 O;${RUM}void main(){float d=length(v);if(d>1.||a<.01)discard;float q=bil(vec3(v*1.6+s*40.,s*9.+t*.15));float k=smoothstep(1.,.15,d+(.55-q)*.75);O=vec4(c*(.62+.55*q),a*k);}` });
  const pu = new T.Mesh(pg, pm); pu.frustumCulled = false; pu.renderOrder = 5; gr.add(pu);
  let id = '', TC = [], tT = 0; const D = new T.Object3D(), Z = new T.Matrix4().makeScale(0, 0, 0);
  gr.userData.anima = (t, S) => {
    const k = JSON.stringify([S.sogg.map(s => [s.keys, s.azione]), S.dur]);
    if (k !== id) {
      id = k; const pa = passaggio(S), q = casi(91); TC = Array.from({ length: 15 }, (_, i) => pa(-i * 6 - 1) + 1.1 + q() * .45); tT = pa(-33) + .75; let j = 0; const put = (p, t0, dx, dz, z) => { o.set([...p, t0], j * 4); e.set([dx, dz, z, q()], j * 4); j++; };
      for (let i = 0; i < 15; i++) for (let m = 0; m < 26; m++) { const giu = m > 11; put([(q() - .5) * 8 + (giu ? 6 : 0), giu ? -8 - q() * 34 : -1 + q(), -3 - i * 6 + (q() - .5) * 6], TC[i] + (giu ? .5 + q() * 2.2 : .5 + q() * 1.1), (q() - .5) * 9, (q() - .5) * 7, giu ? 5 + q() * 8 : 2 + q() * 3.4); }
      const s = S.sogg.find(x => !x.comp && x.azione !== 'fermo'); for (let m = 0; m < 130; m++) { const u = m / 130 * S.dur, p = s ? sPos(S, s, u) : [0, -99, 0]; put([p[0] + (q() - .5) * .4, p[1] + .08, p[2] - .2], u, (q() - .5) * .9, -.5 - q() * .6, p[2] > 0 ? .4 + q() * .35 : .16 + q() * .15); } pg.attributes.o.needsUpdate = pg.attributes.e.needsUpdate = true;
    }
    B.forEach((b, i) => {
      const a = t - TC[b.f] - b.l * .3 - b.a * .55, [x, y, z] = b.p; D.scale.set(...b.s); D.rotation.set(0, 0, 0);
      if (a <= 0) { const v = a > -1.3 ? .035 * (1 + a / 1.3) : 0; D.position.set(x + Math.sin(t * 47 + i) * v, y + Math.sin(t * 53 + i * 2) * v - v * 1.5, z); }
      else { const f = (x > -1 ? -45 : -17) + b.s[1] * .3, te = Math.sqrt(Math.max(0, y - f) / 4.9), u = Math.min(a, te); D.position.set(x + (b.l ? 1.5 + b.b * 4 : b.d * 3) * u, y - 4.9 * u * u, z + b.d * 2 * u); D.rotation.set((b.a - .5) * 1.5 * u, b.d * 1.2 * u, (b.b - .6) * 1.6 * u); }
      D.updateMatrix(); im.setMatrixAt(i, D.matrix);
    }); im.instanceMatrix.needsUpdate = true;
    C.forEach((c, i) => { const a = t - TC[c.f]; if (a > .35 * c.r || a < -2.6 + c.r * 1.6) ci.setMatrixAt(i, Z); else { const u = Math.min(1, (a + 2.6 - c.r * 1.6) * 2.5); D.position.set(...c.p); D.rotation.set(0, c.an, 0); D.scale.set(c.s[0] * u, c.s[1], c.s[2] * (.5 + u)); D.updateMatrix(); ci.setMatrixAt(i, D.matrix); } }); ci.instanceMatrix.needsUpdate = true;
    const a = t - tT; to.rotation.z = a > 0 ? -Math.min(1.62, .32 * a * a + .02 * a) : Math.sin(t * 40) * .0015; const u = Math.max(0, a - 2.3); to.position.y = -4.9 * u * u; to.visible = to.position.y > -46; pm.uniforms.t.value = t;
  };
  gr.userData.polvere = pm; return gr;
}

// ---------- tormenta: un muro alto 110 m che avanza verso +z
export function faiTormenta() {
  const g = new T.PlaneGeometry(2, 1, 220, 64); g.translate(0, .5, 0);
  const m = new T.ShaderMaterial({ side: T.DoubleSide, transparent: true, glslVersion: T.GLSL3, uniforms: { t: { value: 0 }, zf: { value: -200 }, xc: { value: 0 }, sole: { value: new T.Vector3(0, 1, 0) }, chi: { value: new T.Color }, scu: { value: new T.Color }, hor: { value: new T.Color }, foschia: { value: 0 } },
    vertexShader: `uniform float t,zf,xc;out vec3 w,nn;out float k;${RUM}vec3 P(float u,float q){float x=u*330.;float al=62.*(.72+.45*n(vec3(x*.011+3.,t*.05,2.)));float pr=sin(pow(q,.6)*3.1416);vec3 p=vec3(x+xc,q*al-3.,zf-abs(u)*abs(u)*70.-q*q*38.+pr*9.);vec3 s=vec3(x*.021,q*2.3-t*.13,t*.08);float b=.62-bil(s);float b2=.62-bil(s*2.3+vec3(0.,-t*.22,0.));p.z+=(b*40.+b2*7.)*(.35+.65*smoothstep(0.,.18,q));p.y+=b*13.*smoothstep(.1,.5,q);p.x+=b2*7.;return p;}void main(){float u=position.x,q=position.y;vec3 p=P(u,q);nn=cross(P(u+.012,q)-p,P(u,q+.02)-p);w=p;k=q;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
    fragmentShader: `in vec3 w,nn;in float k;uniform float t,foschia;uniform vec3 sole,chi,scu,hor;out vec4 O;${RUM}void main(){vec3 N=normalize(nn);if(dot(N,cameraPosition-w)<0.)N=-N;float D=length(w-cameraPosition),vic=smoothstep(260.,40.,D);float d=1.-bil(w*vec3(.06,.07,.04)+vec3(0.,-t*.3,t*.2)),e=1.-bil(w*.24+vec3(t*.3,-t*.5,0.));N=normalize(N+vec3(d-.5,e-.5,d-.5)*(.25+.45*vic));float l=clamp(dot(N,normalize(sole+vec3(0.,.25,.55)))*.5+.5,0.,1.);float o=mix(.5,smoothstep(.15,.8,d*.7+e*.35),.45+.55*vic);vec3 c=mix(scu,chi,l*l*(.45+.75*o));c=mix(c*.72,c,smoothstep(0.,.35,k));c=mix(c,hor,clamp(1.-exp(-D*foschia),0.,.6));O=vec4(c,smoothstep(1.,.72,k+(.6-d)*.25));}` });
  const x = new T.Mesh(g, m); x.frustumCulled = false; x.renderOrder = 2; return x;
}
export function fronte(S, t) { // quota z del fronte: parte lontano e arriva alle spalle del protagonista
  const s = S.sogg.find(x => !x.comp), u = t / S.dur, q = sPos(S, s || { keys: [{ x: 0, z: 0 }], azione: 'fermo' }, t)[2]; return q - 24 - 276 * (1 - Math.pow(u, 2.2));
}
