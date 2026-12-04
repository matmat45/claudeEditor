// "Plates": finished footage plates (graded and given the film finish in code by editor/finish.py and editor/parallax.py)
// cut on the voice, with type layers and counters on top. Picture r4 (Ma-Indar, 2026-12-01): real footage carries the
// frame, one point of focus, phone-size type (docs/picture-craft.md).
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, OffthreadVideo, Sequence, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig, Easing, interpolate} from 'remotion';

export type Plate = {src: string; start: number; end: number; from?: number};
export type TextLayer = {text: string; at: number; out?: number; font?: string; weight?: number; size: number; color?: string;
  x?: number; y?: number; right?: number; bottom?: number; left?: number; top?: number; align?: 'left' | 'right' | 'center';
  mono?: boolean; tracking?: number; shadow?: boolean | 'strong'; rise?: number; dir?: 'rtl' | 'ltr'; scrim?: boolean};
// 'strong': for type over bright footage (sand, concrete): a tight dark halo plus a wide soft one, readable on a phone
const STRONG = '0 0 3px rgba(0,0,0,0.55), 0 2px 10px rgba(0,0,0,0.7), 0 0 42px rgba(0,0,0,0.6)';
export type CounterLayer = {value: number; from: number; to: number; out?: number; font?: string; weight?: number; size: number;
  label?: {text: string; at: number; size: number}; right?: number; left?: number; top: number; color?: string; decimals?: number};
export type AlertLayer = {at: number; out: number; x?: number; y?: number; width?: number; title: string; kind: string; date: string;
  time: string; body: string[]; source: string; font?: string; bodyFont?: string};
export type PlatesProps = {fps: number; width: number; height: number; duration: number; plates: Plate[]; texts?: TextLayer[];
  counters?: CounterLayer[]; alerts?: AlertLayer[]; fonts?: [string, string, string][];
  overlay?: boolean;   // overlay: type only on a transparent frame (the plates are composited on the GPU, colab/render_job.py)
  // editor/typelayer.py draws only what moves (docs/speed.md): `sprite`: frame i is text i alone at rest (opacity 1, no
  // rise), drawn once and faded in code; `frames`: the composition's frame i is the overlay's frame frames[i]
  sprite?: boolean; frames?: number[]};

const ease = Easing.bezier(0.22, 1, 0.36, 1);
const ramp = (t: number, a: number, b: number) => interpolate(t, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});

const Fonts: React.FC<{list: [string, string, string][]}> = ({list}) => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all(list.map(([n, p, w]) => new FontFace(n, `url(${staticFile(p)})`, {weight: w}).load().then((f) => (document as any).fonts.add(f))))
      .then(() => continueRender(h)).catch((e) => {console.error(e); continueRender(h);});
  }, [h, list]);
  return null;
};

const Text: React.FC<{l: TextLayer; t: number; rest?: boolean}> = ({l, t, rest}) => {
  if (!rest && t < l.at - 0.01) return null;
  const a = rest ? 1 : ramp(t, l.at, l.at + 0.45) * (l.out ? 1 - ramp(t, l.out, l.out + 0.4) : 1);
  const rise = rest ? 0 : (l.rise ?? 14) * (1 - ramp(t, l.at, l.at + 0.6));
  const pos: React.CSSProperties = {position: 'absolute'};
  for (const k of ['left', 'right', 'top', 'bottom'] as const) if (l[k] !== undefined) (pos as any)[k] = l[k];
  return (
    <div style={{...pos, direction: l.dir ?? (l.mono ? 'ltr' : 'rtl'), textAlign: l.align ?? 'right', opacity: a, transform: `translateY(${rise}px)`,
      fontFamily: l.mono ? '"DejaVu Sans Mono", monospace' : l.font ?? 'Alexandria', fontWeight: l.weight ?? 700, fontSize: l.size, lineHeight: 1.1,
      color: l.color ?? '#f1ede6', letterSpacing: l.tracking ? `${l.tracking}em` : undefined, whiteSpace: 'pre',
      textShadow: l.shadow === false ? undefined : l.shadow === 'strong' ? STRONG : '0 6px 36px rgba(0,0,0,0.55), 0 1px 2px rgba(0,0,0,0.4)',
      // scrim: a soft dark pool of light behind a label over bright footage (no box edge)
      ...(l.scrim ? {padding: '0.5em 0.9em', margin: '-0.5em -0.9em', background: 'radial-gradient(ellipse at center, rgba(0,0,0,0.62) 0%, rgba(0,0,0,0.36) 45%, rgba(0,0,0,0) 74%)'} : {})}}>
      {l.text}
    </div>
  );
};

const Counter: React.FC<{c: CounterLayer; t: number}> = ({c, t}) => {
  if (t < c.from - 0.01) return null;
  const raw = c.value * interpolate(t, [c.from, c.to], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const v = (c.decimals ?? 0) > 0 ? raw.toFixed(c.decimals) : String(Math.round(raw));
  const a = ramp(t, c.from, c.from + 0.25) * (c.out ? 1 - ramp(t, c.out, c.out + 0.4) : 1);
  const pos: React.CSSProperties = {position: 'absolute', top: c.top};
  if (c.right !== undefined) pos.right = c.right; if (c.left !== undefined) pos.left = c.left;
  return (
    <div style={{...pos, opacity: a, textAlign: 'center', color: c.color ?? '#f1ede6', textShadow: STRONG}}>
      <div style={{fontFamily: c.font ?? 'Alexandria', fontWeight: c.weight ?? 800, fontSize: c.size, lineHeight: 1, fontVariantNumeric: 'tabular-nums'}}>{v}</div>
      {c.label && t >= c.label.at ? (
        <div style={{fontFamily: c.font ?? 'Alexandria', fontWeight: 600, fontSize: c.label.size, direction: 'rtl', marginTop: 8, opacity: ramp(t, c.label.at, c.label.at + 0.35)}}>{c.label.text}</div>
      ) : null}
    </div>
  );
};

// A public-warning message remastered (Ma-Indar r6, the user: "remastering that ma-indar message, will still look like
// original but just better with no clutter"): the official card's structure and words, set cleanly, floating with
// the screen's own light on the night map. No phone home screen, no badges.
const Warn: React.FC<{size: number}> = ({size}) => (
  <svg width={size} height={size} viewBox="0 0 100 100" style={{flex: 'none'}}>
    <path d="M50 7 L95 88 Q97 93 91 93 L9 93 Q3 93 5 88 Z" fill="#f5b301" stroke="#e0a200" strokeWidth="2" strokeLinejoin="round" />
    <rect x="45.5" y="33" width="9" height="34" rx="4.5" fill="#1d1a14" /><circle cx="50" cy="79" r="5.5" fill="#1d1a14" />
  </svg>
);

const Alert: React.FC<{a: AlertLayer; t: number}> = ({a, t}) => {
  if (t < a.at - 0.01 || t > a.out + 0.6) return null;
  const inn = ramp(t, a.at, a.at + 0.7), out = ramp(t, a.out, a.out + 0.5);
  const W = a.width ?? 760, x = a.x ?? 960, y = a.y ?? 540;
  const lift = (1 - inn) * 70 - out * 20, sc = 0.94 + 0.06 * inn + 0.03 * out;
  const drift = Math.sin((t - a.at) * 0.9) * 3;                     // a breath of movement while it holds
  const pulse = 0.5 + 0.5 * Math.sin((t - a.at) * Math.PI * 2 * 1.0); // the warning sign glows on the tone's rhythm
  return (
    <div style={{position: 'absolute', left: x - W / 2, top: y, width: W, transform: `translateY(calc(-50% + ${lift + drift}px)) scale(${sc})`,
      opacity: inn * (1 - out), filter: `drop-shadow(0 50px 90px rgba(0,0,0,0.65))`}}>
      <div style={{position: 'absolute', inset: -120, borderRadius: 200, background: 'radial-gradient(ellipse at center, rgba(255,236,200,0.16), rgba(255,236,200,0) 65%)'}} />
      <div style={{position: 'relative', background: 'linear-gradient(180deg, #fbfaf7 0%, #f1efe9 100%)', borderRadius: 52, padding: '52px 64px 46px',
        boxShadow: 'inset 0 1px 0 rgba(255,255,255,0.9), 0 0 0 1px rgba(0,0,0,0.06)', color: '#17150f'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 30}}>
          <div style={{filter: `drop-shadow(0 0 ${6 + 14 * pulse}px rgba(245,179,1,${0.35 + 0.35 * pulse}))`}}><Warn size={120} /></div>
          <div style={{flex: 1, textAlign: 'center'}}>
            <div style={{fontFamily: a.font ?? 'Alexandria', fontWeight: 800, fontSize: 68, letterSpacing: '0.04em', lineHeight: 1.05}}>{a.title}</div>
            <div style={{fontFamily: a.bodyFont ?? 'Noto Kufi Arabic', fontWeight: 600, fontSize: 42, direction: 'rtl', marginTop: 10, color: '#b23a12'}}>{a.kind}</div>
            <div style={{fontFamily: a.font ?? 'Alexandria', fontWeight: 500, fontSize: 34, marginTop: 8, color: '#55504a', letterSpacing: '0.06em'}}>{a.date}  ·  {a.time}</div>
          </div>
          <div style={{width: 120}} />
        </div>
        <div style={{height: 1, background: 'rgba(0,0,0,0.09)', margin: '30px 0 24px'}} />
        <div style={{fontFamily: a.bodyFont ?? 'Noto Kufi Arabic', fontWeight: 400, fontSize: 40, lineHeight: 1.6, direction: 'rtl', textAlign: 'right'}}>
          {a.body.map((l, i) => <div key={i} style={{marginBottom: l === '' ? 14 : 0}}>{l || '\u00a0'}</div>)}
        </div>
        <div style={{fontFamily: a.bodyFont ?? 'Noto Kufi Arabic', fontWeight: 600, fontSize: 33, direction: 'rtl', textAlign: 'right', marginTop: 20, color: '#55504a'}}>{a.source}</div>
      </div>
    </div>
  );
};

export const Plates: React.FC<PlatesProps> = (p) => {
  const f0 = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (p.sprite) {
    const l = (p.texts ?? [])[f0];
    return (
      <AbsoluteFill style={{background: 'transparent'}}>
        <Fonts list={p.fonts ?? [['Alexandria', 'fonts/Alexandria[wght].ttf', '100 900']]} />
        {l ? <Text l={l} t={0} rest /> : null}
      </AbsoluteFill>
    );
  }
  const f = p.frames ? p.frames[f0] : f0;
  const t = f / fps;
  return (
    <AbsoluteFill style={{background: p.overlay ? 'transparent' : '#000'}}>
      <Fonts list={p.fonts ?? [['Alexandria', 'fonts/Alexandria[wght].ttf', '100 900']]} />
      {(p.overlay ? [] : p.plates).map((pl, i) => (
        <Sequence key={i} from={Math.round(pl.start * fps)} durationInFrames={Math.max(1, Math.round((pl.end - pl.start) * fps))}>
          <OffthreadVideo src={staticFile(pl.src)} startFrom={Math.round((pl.from ?? 0) * fps)} muted style={{width: p.width, height: p.height, objectFit: 'cover'}} />
        </Sequence>
      ))}
      {(p.texts ?? []).map((l, i) => <Text key={i} l={l} t={t} />)}
      {(p.counters ?? []).map((c, i) => <Counter key={i} c={c} t={t} />)}
      {(p.alerts ?? []).map((a, i) => <Alert key={i} a={a} t={t} />)}
    </AbsoluteFill>
  );
};
