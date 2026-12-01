// Shared helpers: time, easing, camera, fonts, film look.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Easing, Img, continueRender, delayRender, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

export type Cam = {from?: [number, number, number]; to?: [number, number, number]; ease?: 'inout' | 'out' | 'in' | 'linear'};

export const C = {
  ink: '#0f1216', board: '#14171d', paper: '#f4f1ea', amber: '#f5b301', red: '#e0322b', text: '#e9e6df', dim: '#8a909a',
  land: '#2b323d', land2: '#343c49', border: '#4d5767', sea: '#0f1318',
};

export const FONTS = {
  kufi: '"Kufi", "Noto Kufi Arabic", sans-serif',
  naskh: '"Naskh", serif',
  plex: '"Plex", sans-serif',
  ruqaa: '"Ruqaa", serif',
};

const EASE = {
  inout: Easing.bezier(0.45, 0, 0.55, 1),
  out: Easing.bezier(0.16, 1, 0.3, 1),
  in: Easing.bezier(0.7, 0, 0.84, 0),
  linear: (x: number) => x,
};

// absolute time of the current frame inside a shot (shots are Sequences that start at shot.start)
export const useT = (start: number) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  return start + f / fps;
};

export const ramp = (t: number, t0: number, t1: number, ease: keyof typeof EASE = 'inout') =>
  interpolate(t, [t0, Math.max(t1, t0 + 1e-3)], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: EASE[ease]});

export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;

// Camera: [scale, cx, cy] where (cx, cy) is the point of the 1920x1080 content (0..1) brought to the frame centre.
export const camAt = (cam: Cam | undefined, t: number, t0: number, t1: number) => {
  const from = cam?.from ?? [1, 0.5, 0.5];
  const to = cam?.to ?? from;
  const k = ramp(t, t0, t1, cam?.ease ?? 'inout');
  const s = Math.exp(lerp(Math.log(from[0]), Math.log(to[0]), k));
  return {s, cx: lerp(from[1], to[1], k), cy: lerp(from[2], to[2], k)};
};

export const CamWrap: React.FC<{cam?: Cam; t: number; t0: number; t1: number; children: React.ReactNode; W?: number; H?: number}> = ({cam, t, t0, t1, children, W = 1920, H = 1080}) => {
  const {s, cx, cy} = camAt(cam, t, t0, t1);
  const tx = W / 2 - cx * W * s;
  const ty = H / 2 - cy * H * s;
  return (
    <AbsoluteFill style={{transformOrigin: '0 0', transform: `translate(${tx}px, ${ty}px) scale(${s})`}}>{children}</AbsoluteFill>
  );
};

// handheld: slow, small, deterministic drift (never shaky)
export const Handheld: React.FC<{t: number; amount?: number; children: React.ReactNode}> = ({t, amount = 1, children}) => {
  const x = (Math.sin(t * 0.53) * 3 + Math.sin(t * 1.31 + 1) * 1.6) * amount;
  const y = (Math.cos(t * 0.41) * 2.4 + Math.sin(t * 1.07 + 2) * 1.2) * amount;
  const r = Math.sin(t * 0.29 + 0.5) * 0.12 * amount;
  return <AbsoluteFill style={{transform: `translate(${x}px, ${y}px) rotate(${r}deg) scale(${1 + 0.006 * amount})`}}>{children}</AbsoluteFill>;
};

export const Board: React.FC = () => <Img src={staticFile('tex/board.png')} style={{position: 'absolute', inset: 0, width: 1920, height: 1080}} />;

export const Grain: React.FC<{opacity?: number}> = ({opacity = 0.11}) => {
  const f = useCurrentFrame();
  const i = Math.floor(f / 2) % 8;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <Img src={staticFile(`tex/grain${i}.png`)} style={{width: 1920, height: 1080, mixBlendMode: 'overlay', opacity}} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,0.42) 100%)'}} />
    </AbsoluteFill>
  );
};

export const FontLoader: React.FC = () => {
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const list: [string, string, string][] = [
      ['Kufi', 'fonts/NotoKufiArabic[wght].ttf', '100 900'],
      ['Naskh', 'fonts/NotoNaskhArabic[wght].ttf', '400 700'],
      ['Plex', 'fonts/IBMPlexSansArabic-Bold.ttf', '700'],
      ['Ruqaa', 'fonts/ArefRuqaa-Regular.ttf', '400'],
    ];
    Promise.all(list.map(([n, p, w]) => new FontFace(n, `url(${staticFile(p)})`, {weight: w}).load().then((f) => (document as any).fonts.add(f))))
      .then(() => continueRender(handle))
      .catch((e) => {
        console.error(e);
        continueRender(handle);
      });
  }, [handle]);
  return null;
};

// date / place tag that types itself in
export const Stamp: React.FC<{text: string; t: number; at: number; style?: React.CSSProperties; color?: string}> = ({text, t, at, style, color = C.amber}) => {
  const k = ramp(t, at, at + 0.35, 'out');
  if (t < at) return null;
  return (
    <div style={{position: 'absolute', direction: 'rtl', fontFamily: FONTS.plex, fontSize: 34, color: '#111', background: color, padding: '6px 16px 8px',
      opacity: k, transform: `translateY(${(1 - k) * 12}px)`, boxShadow: '0 6px 18px rgba(0,0,0,0.35)', whiteSpace: 'nowrap', ...style}}>
      {text}
    </div>
  );
};
