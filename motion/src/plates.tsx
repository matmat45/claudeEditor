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
export type PlatesProps = {fps: number; width: number; height: number; duration: number; plates: Plate[]; texts?: TextLayer[];
  counters?: CounterLayer[]; fonts?: [string, string, string][];
  overlay?: boolean};  // overlay: type only on a transparent frame (the plates are composited on the GPU, colab/render_job.py)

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

const Text: React.FC<{l: TextLayer; t: number}> = ({l, t}) => {
  if (t < l.at - 0.01) return null;
  const a = ramp(t, l.at, l.at + 0.45) * (l.out ? 1 - ramp(t, l.out, l.out + 0.4) : 1);
  const rise = (l.rise ?? 14) * (1 - ramp(t, l.at, l.at + 0.6));
  const pos: React.CSSProperties = {position: 'absolute'};
  for (const k of ['left', 'right', 'top', 'bottom'] as const) if (l[k] !== undefined) (pos as any)[k] = l[k];
  return (
    <div style={{...pos, direction: l.dir ?? (l.mono ? 'ltr' : 'rtl'), textAlign: l.align ?? 'right', opacity: a, transform: `translateY(${rise}px)`,
      fontFamily: l.mono ? '"DejaVu Sans Mono", monospace' : l.font ?? 'Alexandria', fontWeight: l.weight ?? 700, fontSize: l.size, lineHeight: 1.1,
      color: l.color ?? '#f1ede6', letterSpacing: l.tracking ? `${l.tracking}em` : undefined, whiteSpace: 'pre',
      textShadow: l.shadow === false ? undefined : l.shadow === 'strong' ? STRONG : '0 6px 36px rgba(0,0,0,0.55), 0 1px 2px rgba(0,0,0,0.4)',
      // scrim: a soft dark pool of light behind a label over bright footage (no box edge)
      ...(l.scrim ? {padding: '0.5em 0.9em', margin: '-0.5em -0.9em', background: 'radial-gradient(ellipse at center, rgba(0,0,0,0.5) 0%, rgba(0,0,0,0.28) 45%, rgba(0,0,0,0) 72%)'} : {})}}>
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

export const Plates: React.FC<PlatesProps> = (p) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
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
    </AbsoluteFill>
  );
};
