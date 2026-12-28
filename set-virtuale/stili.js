// Otto modi di disegnare lo stesso playblast: quanto corpo dare da copiare al modello video.
import * as T from 'three';
import { cam, sPos } from './logica.js'; import { ASPETTI, CORPI, PARTI, parti } from './aspetti.js';
export const STILI = {
  pillole: ['Pillole', 'Una capsula a righe per persona, con un punto bianco davanti. Seedance riceve posizione, direzione e tempi, non il corpo; le braccia compaiono solo se stringe un cavo o una ringhiera.'],
  pillolecol: ['Pillole, set a colori', 'Le stesse capsule dentro il luogo a colori, con luce, meteo e filtri della scena. Più bello da guardare; col set grigio Seedance copia meno i colori del modello 3D.'],
  scheletro: ['Scheletro', 'Ossa e giunti al posto dei corpi, nel colore di ogni persona; il lato sinistro è più chiaro. Seedance riceve pose e gesti precisi, mani comprese, senza un manichino da copiare.'],
  matita: ['Matita sulle figure', 'Persone bianche col contorno nero, set grigio. Le pose si leggono bene.'],
  inchiostro: ['Disegno a inchiostro', 'Tutto a linee su bianco, come uno storyboard.'],
  fantasmi: ['Fantasmi morbidi', 'Solo un’ombra chiara e sfumata al posto delle persone.'],
  vuoto: ['Set vuoto', 'Nessuna persona: soltanto il movimento di camera nel luogo.'],
  profondita: ['Depth map', 'Vicino chiaro, lontano scuro. Seedance riceve forme, distanze e movimento, senza colori né materiali.']
};
export const nomeStile = st => STILI[st]?.[0] || (PARTI[st] ? `${ASPETTI[PARTI[st][0]]}, ${CORPI[PARTI[st][1]]}` : st), esiste = st => !!(PARTI[st] || STILI[st]);
const righe = new Map();
function trama(c) {
  if (righe.has(c)) return righe.get(c); const k = document.createElement('canvas'); k.width = 256; k.height = 512; const x = k.getContext('2d'); x.fillStyle = c; x.fillRect(0, 0, 256, 512); x.fillStyle = '#10141f';
  for (let y = 0; y < 170; y += 34) x.fillRect(0, y, 256, 17); for (let i = 0; i < 6; i++) x.fillRect(i * 256 / 6, 176, 256 / 12, 336); const t = new T.CanvasTexture(k); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; t.wrapS = T.RepeatWrapping; righe.set(c, t); return t;
}
const geo = {}; let mc;
/** Capsula alta come una persona di 1,75 m, da mettere accanto al manichino. */
export function pillola(colore, matcap) {
  const g = new T.Group(), C = geo.c ||= new T.CapsuleGeometry(.27, 1.18, 14, 36), map = trama(colore), m = { neutro: new T.MeshMatcapMaterial({ matcap, map }), luce: new T.MeshStandardMaterial({ map, roughness: .55, shadowSide: T.DoubleSide, emissive: '#ffffff', emissiveMap: map, emissiveIntensity: .1 }) }, a = new T.Mesh(C, m.neutro), P = mc ||= { neutro: new T.MeshBasicMaterial({ color: '#f6f6f2' }), luce: new T.MeshStandardMaterial({ color: '#f6f6f2', roughness: .6, emissive: '#f6f6f2', emissiveIntensity: .25 }) }, o = new T.Mesh(geo.o ||= new T.SphereGeometry(.075, 20, 14), P.neutro); a.userData.m = m; o.userData.m = P; a.castShadow = a.receiveShadow = true; a.position.y = .865; o.position.set(0, 1.58, .225); o.scale.z = .45; g.add(a, o); g.visible = false; return g;
}
export function posaPillola(g, f, v, dist, tilt = 0) {
  const q = { seduto: .74, guida: .74, ginocchio: .74, accovacciato: .56 }[f] || 1, a = Math.abs(tilt); g.scale.set(1, q, 1); g.position.set(0, .28 * a, .85 * tilt); g.rotation.set(a > .02 ? -Math.PI / 2 * tilt : { pugno: .22, calcio: -.2, colpito: -.38, cavo: -.12, aggrappa: .16 }[f] || (v > 2 ? .16 : v > .1 ? .05 : 0), 0, v > .1 ? Math.sin(dist * 4.2) * .035 : 0);
}
const VS = 'out vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
const FS = `precision highp float;in vec2 v;out vec4 o;uniform sampler2D tA,tB,tD;uniform vec2 px;uniform float st,nr,fr,asp;uniform mat4 ip;uniform mat3 vm;uniform vec3 cam;uniform vec2 dn;
float iz(vec2 u){float z=texture(tD,u).r*2.-1.;return (fr+nr-z*(fr-nr))/(2.*nr*fr);}
float gente(float a){return step(.05,a)*step(a,.95);}
vec3 lin(vec2 u,float r){vec2 X=vec2(px.x*r,0.),Y=vec2(0.,px.y*r);float c=iz(u);vec4 b=texture(tB,u),l=texture(tB,u-X),q=texture(tB,u+X),t=texture(tB,u+Y),g=texture(tB,u-Y);
float e=max(abs(iz(u-X)+iz(u+X)-2.*c),abs(iz(u+Y)+iz(u-Y)-2.*c))/c;vec3 n=b.rgb*2.-1.;float d=0.;if(b.a>.95)d=max(max(1.-dot(n,l.rgb*2.-1.),1.-dot(n,q.rgb*2.-1.)),max(1.-dot(n,t.rgb*2.-1.),1.-dot(n,g.rgb*2.-1.)));
float P=max(gente(b.a),max(max(gente(l.a),gente(q.a)),max(gente(t.a),gente(g.a))));float w=step(.02,max(max(abs(b.a-l.a),abs(b.a-q.a)),max(abs(b.a-t.a),abs(b.a-g.a))))*P;return vec3(smoothstep(.03,.08,e),smoothstep(.12,.35,d),w);}
void main(){vec3 a=texture(tA,v).rgb;float y=dot(a,vec3(.2126,.7152,.0722)),s=max(a.r,max(a.g,a.b))-min(a.r,min(a.g,a.b));vec3 g=y*vec3(1.03,1.,.94)*1.12;if(st<.5)g=mix(g,a,smoothstep(.06,.16,s));if(st>5.5&&st<6.5)g=mix(g*g*.16,a,smoothstep(.06,.16,s));if(st>6.5)g=mix(clamp(y*1.05+.03,0.,1.)*vec3(1.,.985,.955),a,smoothstep(.1,.2,s));
vec3 c=g;if(st>4.5&&st<5.5){float q=0.;for(int i=0;i<4;i++){vec2 u=v+px*vec2(float(i&1)-.5,float(i>>1)-.5);q+=pow(clamp(1.-log(max(1./iz(u),dn.x)/dn.x)/log(dn.y/dn.x),0.,1.),1.25);}c=vec3(pow(q*.25,2.2));}else if(st>.5&&st<2.5){vec3 S=vec3(0.);for(int i=0;i<4;i++){vec2 u=v+px*vec2(float(i&1)-.5,float(i>>1)-.5);vec4 b=texture(tB,u);float d=1./iz(u),p=gente(b.a);vec3 k;
if(st<1.5){vec3 e=lin(u,1.6);k=p>.5?vec3(.93,.92,.9):g;k=mix(k,vec3(.03),p*max(e.x,e.y*.8)*.5);k=mix(k,vec3(.02),e.z*.95);}
else{vec3 e=lin(u,1.),f=lin(u,1.8);float w=(1.-p)*max(e.x,e.y*.75)*mix(.72,.16,smoothstep(6.,90.,d));
if(p<.5&&b.a>.95){vec3 n=normalize(vm*(b.rgb*2.-1.));if(n.y>.96){vec4 q=ip*vec4(u*2.-1.,texture(tD,u).r*2.-1.,1.);vec2 z=q.xz/q.w,m=abs(fract(z/2.)-.5)*2.,h=max(fwidth(z),1e-4);vec2 L=1.-smoothstep(vec2(0.),h*1.3,m);float t=step(.35,fract((L.x>L.y?z.y:z.x)*2.));w=max(w,max(L.x,L.y)*t*.34*(1.-smoothstep(10.,45.,d)));}}
k=vec3(1.)*mix(1.,.015,w);k=mix(k,vec3(.02),p*max(f.x,f.y*.8)*.5);k=mix(k,vec3(.004),f.z);}S+=k;}c=S*.25;}
else if(st>2.5&&st<3.5){float m=0.;for(int i=0;i<40;i++){float r=sqrt((float(i)+.5)/40.)*.016,t=float(i)*2.39996;m+=gente(texture(tB,v+vec2(cos(t)/asp,sin(t))*r).a);}c=mix(g,vec3(.4,.39,.44),smoothstep(0.,1.,m/40.)*.88);}
c=clamp(c,0.,1.);o=vec4(mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)),1.);}`;
const N = ['pillole', 'matita', 'inchiostro', 'fantasmi', 'vuoto', 'profondita', 'scheletro', 'clay'], INDICE = { neutro: 0, clay: 7, sketch: 2, depth: 5 };
// Distanze del bianco e del nero, uguali per tutta la scena: se cambiassero a ogni fotogramma la mappa sfarfallerebbe.
let chiave = '', campo = [1, 60];
function distanze(S) { const k = JSON.stringify([S.dur, S.cam, S.sogg, S.amb]); if (k === chiave) return campo; chiave = k; let m = 1e9; for (let i = 0; i <= 24; i++) { const t = S.dur * i / 24, c = cam(S, t).p; for (const s of S.sogg) { const p = sPos(S, s, t); m = Math.min(m, Math.hypot(p[0] - c[0], p[1] + s.h * .6 - c[1], p[2] - c[2])); } } const n = Math.max(.35, Math.min(m, 12) * .6); return campo = [n, Math.max(40, n * 22)]; }
/** Disegna lo stile `st` nel rettangolo dato. sc: la Scena di scena.js. */
export function disegna(sc, x, y, w, h, st) {
  const r = sc.r, k = sc.stili ||= { A: null, B: null, mat: new Map(), via: [], col: new T.Color() }; w = Math.max(2, Math.round(w)); h = Math.max(2, Math.round(h)); const q = Math.min(2, 3840 / w), W = Math.round(w * q), H = Math.round(h * q);
  if (!k.m) { k.m = new T.ShaderMaterial({ glslVersion: T.GLSL3, vertexShader: VS, fragmentShader: FS, depthTest: false, depthWrite: false, uniforms: Object.fromEntries(['tA', 'tB', 'tD', 'st', 'nr', 'fr', 'asp'].map(n => [n, { value: 0 }]).concat([['px', { value: new T.Vector2 }], ['ip', { value: new T.Matrix4 }], ['vm', { value: new T.Matrix3 }], ['cam', { value: new T.Vector3 }], ['dn', { value: new T.Vector2 }]])) }); k.s = new T.Scene(); k.s.add(new T.Mesh(new T.PlaneGeometry(2, 2), k.m)); k.c = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1); }
  if (!k.A || k.A.width !== w || k.A.height !== h) { k.A?.dispose(); k.A = new T.WebGLRenderTarget(w, h, { type: T.HalfFloatType, samples: 4 }); }
  const [look, corpo] = parti(st), creta = look === 'clay', num = N.includes(st) ? N.indexOf(st) : INDICE[look], soli = creta || st === 'scheletro' || (look === 'neutro' && corpo !== 'figura'); sc.modo('neutro', soli ? st : 'vuoto'); if (creta) { const veste = g => g.traverse(o => { if (o.isMesh && o.userData.m && !o.material.transparent) o.material = (k.creta ||= [T.FrontSide, T.BackSide, T.DoubleSide].map(side => new T.MeshStandardMaterial({ color: '#c9c6c0', roughness: 1, side })))[o.material.side]; }); veste(sc.mondo); veste(sc.cose); if (corpo === 'figura') veste(sc.gente); } sc.sc.background = k.bg ||= new T.Color('#d3d0c8'); r.setRenderTarget(k.A); r.clear(); r.render(sc.sc, sc.c);
  const corpi = !soli && st !== 'vuoto';
  if (corpi) {
    if (!k.B || k.B.width !== W || k.B.height !== H) { k.B?.depthTexture.dispose(); k.B?.dispose(); k.B = new T.WebGLRenderTarget(W, H, { minFilter: T.NearestFilter, magFilter: T.NearestFilter, depthTexture: new T.DepthTexture(W, H, T.UnsignedIntType) }); }
    sc.modo('neutro', st); const mat = (a, l) => { const n = a + '_' + l; if (!k.mat.has(n)) k.mat.set(n, new T.MeshNormalMaterial({ side: l, opacity: a, transparent: a < 1, blending: T.NoBlending })); return k.mat.get(n); }, via = []; let i = 0;
    const veste = (g, a) => g.traverse(o => { if (!o.isMesh && !o.isLine && !o.isPoints) return; if (o.isMesh && o.userData.m && !(o.material.transparent && o.material.opacity < .9)) o.material = mat(a, o.material.side); else if (o.visible) { o.visible = false; via.push(o); } });
    for (const g of [sc.mondo, sc.cose]) veste(g, 1); for (const F of sc.F.values()) veste(F.g, .15 + .06 * (i++ % 12)); if (sc.muro.visible) { sc.muro.visible = false; via.push(sc.muro); }
    const al = r.getClearAlpha(); r.getClearColor(k.col); sc.sc.background = null; r.setClearColor(0, 0); r.setRenderTarget(k.B); r.clear(); r.render(sc.sc, sc.c); r.setClearColor(k.col, al); for (const o of via) o.visible = true;
  }
  r.setRenderTarget(null); const u = k.m.uniforms, c = sc.c; u.tA.value = k.A.texture; u.tB.value = corpi ? k.B.texture : null; u.tD.value = corpi ? k.B.depthTexture : null; u.st.value = num; if (num === 5) u.dn.value.set(...distanze(sc.S)); u.nr.value = c.near; u.fr.value = c.far; u.asp.value = w / h; u.px.value.set(1 / W, 1 / H); u.ip.value.copy(c.matrixWorld).multiply(c.projectionMatrixInverse); u.vm.value.setFromMatrix4(c.matrixWorld);
  sc.area(x, y, w, h); r.render(k.s, k.c);
}
