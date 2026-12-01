// Map shots: Natural Earth (point-of-view edition) paths prepared by editor/geo.py; camera in projected degrees.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, staticFile} from 'remotion';
import {Board, C, FONTS, Handheld, lerp, ramp, useT} from './lib';
import type {Shot} from './shots';

const K = Math.cos((30 * Math.PI) / 180);
const P = (lon: number, lat: number): [number, number] => [lon * K, -lat];

const cache: Record<string, any> = {};
export const useGeo = (file: string) => {
  const [data, setData] = useState<any>(cache[file] ?? null);
  const [handle] = useState(() => (cache[file] ? null : delayRender('geo ' + file)));
  useEffect(() => {
    if (cache[file]) return;
    fetch(staticFile(file)).then((r) => r.json()).then((j) => {
      cache[file] = j;
      setData(j);
      if (handle !== null) continueRender(handle);
    });
  }, [file, handle]);
  return data;
};

type View = {lon: number; lat: number; span: number};
const viewAt = (s: Shot, t: number): View => {
  const a: View = s.view.from, b: View = s.view.to ?? s.view.from;
  const k = ramp(t, s.view.t0 ?? s.start, s.view.t1 ?? s.end, s.view.ease ?? 'inout');
  return {lon: lerp(a.lon, b.lon, k), lat: lerp(a.lat, b.lat, k), span: Math.exp(lerp(Math.log(a.span), Math.log(b.span), k))};
};

export const MapLayer: React.FC<{s: Shot; t: number; geo: any; W?: number; H?: number; style?: 'night' | 'bulletin'}> = ({s, t, geo, W = 1920, H = 1080, style = 'night'}) => {
  const v = viewAt(s, t);
  const [cx, cy] = P(v.lon, v.lat);
  const vh = (v.span * H) / W;
  const vx = cx - v.span / 2, vy = cy - vh / 2;
  const toScreen = (lon: number, lat: number) => {
    const [x, y] = P(lon, lat);
    return [((x - vx) / v.span) * W, ((y - vy) / vh) * H];
  };
  const upp = v.span / W; // units per pixel
  const hl = s.highlight ?? {};
  return (
    <AbsoluteFill>
      <svg width={W} height={H} viewBox={`${vx} ${vy} ${v.span} ${vh}`} style={{position: 'absolute', inset: 0}}>
        <defs>
          <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation={upp * 14} /></filter>
        </defs>
        {geo ? Object.entries(geo.countries).map(([code, c]: any) => {
          const h = hl[code];
          const k = h ? ramp(t, h.at, h.at + 0.5) : 0;
          const fill = h ? mix(style === 'bulletin' ? '#d9d2c3' : C.land, h.color ?? C.amber, k * (h.alpha ?? 1)) : (style === 'bulletin' ? '#d9d2c3' : C.land);
          return <path key={code} d={c.d} fill={fill} stroke={style === 'bulletin' ? '#9a9283' : C.border} strokeWidth={1.2} vectorEffect="non-scaling-stroke" />;
        }) : null}
        {(s.draw ?? []).map((d: any, i: number) => geo?.countries[d.code] ? (
          // no non-scaling-stroke here: with it Chrome reads the dash pattern in screen units and the outline draws as dashes
          <path key={'d' + i} d={geo.countries[d.code].d} fill="none" stroke={d.color ?? C.amber} strokeWidth={(d.width ?? 3) * upp} strokeLinejoin="round"
            pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - ramp(t, d.at, d.at + (d.dur ?? 1.2), 'inout')} />
        ) : null)}
        {(s.rings ?? []).map((r: any, i: number) => {
          const [x, y] = P(r.lon, r.lat);
          const n = r.count ?? 3, every = r.every ?? 0.7, life = r.life ?? 2.0;
          return Array.from({length: n}).map((_, j) => {
            const t0 = r.at + j * every;
            if (t < t0 || t > t0 + life) return null;
            const q = (t - t0) / life;
            return <circle key={`r${i}_${j}`} cx={x} cy={y} r={upp * lerp(8, r.max ?? 260, Math.sqrt(q))} fill="none" stroke={r.color ?? C.amber}
              strokeWidth={r.width ?? 4} vectorEffect="non-scaling-stroke" opacity={1 - q} />;
          });
        })}
      </svg>
      {(s.pins ?? []).map((p: any, i: number) => {
        if (t < p.at) return null;
        const [x, y] = toScreen(p.lon, p.lat);
        const q = ramp(t, p.at, p.at + 0.25, 'out');
        const col = p.color ?? C.amber;
        return (
          <React.Fragment key={'p' + i}>
            <div style={{position: 'absolute', left: x - 13, top: y - 13, width: 26, height: 26, borderRadius: 13, background: col, transform: `scale(${q * (1 + 0.6 * (1 - q))})`,
              boxShadow: `0 0 0 6px rgba(0,0,0,0.35), 0 0 30px ${col}`}} />
            {p.label ? (
              <div style={{position: 'absolute', top: y - 30, ...(p.side === 'left' ? {right: 1920 - x + 30} : {left: x + 30}), direction: 'rtl', whiteSpace: 'nowrap',
                fontFamily: FONTS.kufi, fontWeight: 800, fontSize: p.size ?? 44, color: '#fff', textShadow: '0 3px 14px rgba(0,0,0,0.9)', opacity: q}}>
                {p.label}
                {p.sub ? <div style={{fontFamily: FONTS.plex, fontWeight: 700, fontSize: (p.size ?? 44) * 0.62, color: col}}>{p.sub}</div> : null}
              </div>
            ) : null}
          </React.Fragment>
        );
      })}
      {(s.texts ?? []).map((x: any, i: number) => {
        if (t < x.at) return null;
        const [sx, sy] = toScreen(x.lon, x.lat);
        const q = ramp(t, x.at, x.at + 0.5, 'out');
        return <div key={'t' + i} style={{position: 'absolute', left: sx - 500, top: sy - (x.size ?? 60) * 0.7, width: 1000, textAlign: 'center', direction: 'rtl',
          fontFamily: FONTS.kufi, fontWeight: x.weight ?? 800, fontSize: x.size ?? 60, color: x.color ?? '#fff', letterSpacing: x.spacing ?? 0, opacity: q * (x.alpha ?? 1),
          textShadow: '0 3px 16px rgba(0,0,0,0.8)'}}>{x.text}</div>;
      })}
    </AbsoluteFill>
  );
};

const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const mix = (a: string, b: string, k: number) => {
  const A = hex(a), B = hex(b);
  return `rgb(${A.map((v, i) => Math.round(lerp(v, B[i], k))).join(',')})`;
};

export const MapShot: React.FC<{s: Shot}> = ({s}) => {
  const t = useT(s.start);
  const geo = useGeo(s.geo ?? 'geo/world_mar.json');
  const fade = s.fadeIn ? ramp(t, s.start, s.start + s.fadeIn) : 1;
  return (
    <AbsoluteFill style={{background: C.sea}}>
      <Board />
      <AbsoluteFill style={{opacity: fade}}>
        <Handheld t={t} amount={0.6}>
          <MapLayer s={s} t={t} geo={geo} />
        </Handheld>
      </AbsoluteFill>
      {s.stamp && t > s.stamp.at ? (
        <div style={{position: 'absolute', right: 110, top: 90, direction: 'rtl', fontFamily: FONTS.plex, fontSize: 40, color: '#111', background: s.stamp.color ?? C.amber,
          padding: '8px 22px 10px', opacity: ramp(t, s.stamp.at, s.stamp.at + 0.3, 'out')}}>{s.stamp.text}</div>
      ) : null}
    </AbsoluteFill>
  );
};

// ---------- TV: a weather bulletin on an old screen, pulled back into a dark room ----------
export const TvShot: React.FC<{s: Shot}> = ({s}) => {
  const t = useT(s.start);
  const geo = useGeo('geo/morocco_fine.json');
  const k = ramp(t, s.pull[0], s.pull[1], 'inout');
  const scale = Math.exp(lerp(Math.log(s.zoom[0]), Math.log(s.zoom[1]), k));
  const SW = 1120, SH = 760; // screen size in px (content rendered at 1920x1080, then fit)
  const room = lerp(0.0, 1, k);
  const flick = 0.93 + 0.07 * Math.sin(t * 61) * Math.sin(t * 17);
  return (
    <AbsoluteFill style={{background: '#07080a'}}>
      <Handheld t={t} amount={0.7}>
        <AbsoluteFill style={{transform: `scale(${scale})`, transformOrigin: '50% 50%'}}>
          {/* glow of the screen on the room */}
          <div style={{position: 'absolute', left: 960 - 900, top: 540 - 700, width: 1800, height: 1400, borderRadius: '50%',
            background: 'radial-gradient(closest-side, rgba(120,160,210,0.16), rgba(0,0,0,0))', opacity: room}} />
          {/* set */}
          <div style={{position: 'absolute', left: 960 - SW / 2 - 70, top: 540 - SH / 2 - 60, width: SW + 140, height: SH + 150, borderRadius: 46,
            background: 'linear-gradient(#2a2723, #171513)', boxShadow: '0 40px 120px rgba(0,0,0,0.8), inset 0 2px 0 rgba(255,255,255,0.06)'}} />
          {/* screen */}
          <div style={{position: 'absolute', left: 960 - SW / 2, top: 540 - SH / 2, width: SW, height: SH, borderRadius: 60, overflow: 'hidden', background: '#0b1a2b', filter: `brightness(${flick})`}}>
            <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transform: `scale(${SW / 1920 * 1.0})`, transformOrigin: '0 0'}}>
              <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(#123150, #0a1b2e)'}} />
              <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transform: 'translateY(40px)'}}>
                <MapLayer s={{...s, view: s.view}} t={t} geo={geo} style="bulletin" />
                {/* vigilance zones */}
                <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, mixBlendMode: 'multiply'}}>
                  <defs><filter id="bz"><feGaussianBlur stdDeviation={38} /></filter></defs>
                  {(s.zones ?? []).map((z: any, i: number) => <ellipse key={i} cx={z.x} cy={z.y} rx={z.rx} ry={z.ry} fill={z.color} filter="url(#bz)" opacity={0.95} />)}
                </svg>
              </div>
              <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 150, background: C.red, direction: 'rtl', display: 'flex', alignItems: 'center',
                padding: '0 90px', fontFamily: FONTS.kufi, fontWeight: 900, fontSize: 84, color: '#fff'}}>{s.title}</div>
              <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 120, background: 'rgba(5,10,20,0.85)', direction: 'rtl', display: 'flex', alignItems: 'center',
                padding: '0 90px', fontFamily: FONTS.plex, fontSize: 56, color: C.amber}}>{s.ticker}</div>
            </div>
            {/* CRT: scanlines, curvature shading */}
            <div style={{position: 'absolute', inset: 0, background: 'repeating-linear-gradient(0deg, rgba(0,0,0,0.22) 0px, rgba(0,0,0,0.22) 2px, rgba(0,0,0,0) 2px, rgba(0,0,0,0) 5px)'}} />
            <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at center, rgba(255,255,255,0.05) 0%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.65) 100%)'}} />
          </div>
        </AbsoluteFill>
      </Handheld>
    </AbsoluteFill>
  );
};
