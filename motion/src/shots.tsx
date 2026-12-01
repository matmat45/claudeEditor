// Shot kinds. Every time in props is absolute (seconds on the output timeline); a shot reads t = useT(shot.start).
import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile, useVideoConfig} from 'remotion';
import {Board, C, Cam, CamWrap, FONTS, Handheld, Stamp, lerp, ramp, useT} from './lib';

type Box = [number, number, number, number];
type Mark = {type: 'hl' | 'circle' | 'underline' | 'strike'; box: Box; at: number; dur?: number; color?: string};
export type Item = {
  src: string; nat: [number, number]; crop: Box; w: number; x: number; y: number; rot?: number; at?: number;
  enter?: 'drop' | 'slide' | 'none'; marks?: Mark[]; stamp?: {text: string; at: number; pos?: 'tl' | 'tr' | 'bl' | 'br'; color?: string};
  out?: number; // time the item leaves (fades)
};
export type Shot = {id: string; kind: string; start: number; end: number; cam?: Cam; [k: string]: any};

// ---------- clipping: a crop of a screenshot printed on paper, with marker work ----------
const MarkEl: React.FC<{m: Mark; k: number; t: number; x0: number; y0: number}> = ({m, k, t, x0, y0}) => {
  const p = ramp(t, m.at, m.at + (m.dur ?? 0.45), 'out');
  if (t < m.at) return null;
  const [a, b, c, d] = m.box;
  const left = (a - x0) * k, top = (b - y0) * k, w = (c - a) * k, h = (d - b) * k;
  if (m.type === 'hl') {
    // highlighter sweeps right-to-left (Arabic reading direction)
    return <div style={{position: 'absolute', left: left + w * (1 - p), top, width: w * p, height: h, background: m.color ?? 'rgba(245,179,1,0.55)', mixBlendMode: 'multiply', borderRadius: 4}} />;
  }
  if (m.type === 'underline' || m.type === 'strike') {
    const y = m.type === 'strike' ? top + h * 0.55 : top + h + 4;
    return <div style={{position: 'absolute', left: left + w * (1 - p), top: y, width: w * p, height: Math.max(5, h * 0.09), background: m.color ?? C.red, borderRadius: 3}} />;
  }
  // circle: hand-drawn ellipse, drawn on
  const pad = 18;
  const W = w + pad * 2, H = h + pad * 2;
  const path = `M ${W * 0.92} ${H * 0.18} C ${W * 1.04} ${H * 0.55}, ${W * 0.8} ${H * 1.02}, ${W * 0.48} ${H * 0.97} C ${W * 0.1} ${H * 0.93}, ${-W * 0.03} ${H * 0.55}, ${W * 0.08} ${H * 0.22} C ${W * 0.2} ${-H * 0.06}, ${W * 0.72} ${-H * 0.04}, ${W * 0.97} ${H * 0.3}`;
  return (
    <svg style={{position: 'absolute', left: left - pad, top: top - pad, overflow: 'visible'}} width={W} height={H}>
      <path d={path} fill="none" stroke={m.color ?? C.red} strokeWidth={7} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
    </svg>
  );
};

export const Clipping: React.FC<{it: Item; t: number}> = ({it, t}) => {
  const [x0, y0, x1, y1] = it.crop;
  const k = it.w / (x1 - x0);
  const h = (y1 - y0) * k;
  const at = it.at ?? -1e9;
  if (t < at) return null;
  const e = it.enter ?? 'drop';
  const p = e === 'none' ? 1 : ramp(t, at, at + (e === 'drop' ? 0.28 : 0.45), 'out');
  const outK = it.out !== undefined ? 1 - ramp(t, it.out, it.out + 0.3) : 1;
  const dropS = e === 'drop' ? lerp(1.12, 1, p) : 1;
  const dx = e === 'slide' ? (1 - p) * -260 : 0;
  const rot = (it.rot ?? 0) + (e === 'drop' ? (1 - p) * 2.5 : 0);
  const sh = lerp(40, 14, p);
  const st = it.stamp;
  const stampPos: React.CSSProperties = st ? ({
    tl: {left: -14, top: -24}, tr: {right: -14, top: -24}, bl: {left: -14, bottom: -24}, br: {right: -14, bottom: -24},
  } as any)[st.pos ?? 'br'] : {};
  return (
    <div style={{position: 'absolute', left: it.x - it.w / 2, top: it.y - h / 2, width: it.w, height: h, opacity: Math.min(p * 1.6, 1) * outK,
      transform: `translateX(${dx}px) rotate(${rot}deg) scale(${dropS})`}}>
      <div style={{position: 'absolute', inset: -14, background: C.paper, boxShadow: `0 ${sh * 0.6}px ${sh * 1.6}px rgba(0,0,0,0.55)`}} />
      <div style={{position: 'absolute', inset: 0, overflow: 'hidden'}}>
        <Img src={staticFile(it.src)} style={{position: 'absolute', left: -x0 * k, top: -y0 * k, width: it.nat[0] * k, height: it.nat[1] * k}} />
        {(it.marks ?? []).map((m, i) => <MarkEl key={i} m={m} k={k} t={t} x0={x0} y0={y0} />)}
        <Img src={staticFile('tex/paper.png')} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', mixBlendMode: 'multiply', opacity: 0.35, objectFit: 'cover'}} />
      </div>
      {st ? <Stamp text={st.text} t={t} at={st.at} color={st.color} style={stampPos} /> : null}
    </div>
  );
};

// ---------- board: clippings on the desk, optional links between them ----------
export const BoardShot: React.FC<{s: Shot}> = ({s}) => {
  const t = useT(s.start);
  const items: Item[] = s.items ?? [];
  return (
    <AbsoluteFill>
      <Board />
      <Handheld t={t}>
        <CamWrap cam={s.cam} t={t} t0={s.start} t1={s.end}>
          {items.map((it, i) => <Clipping key={i} it={it} t={t} />)}
          {(s.links ?? []).map((l: any, i: number) => {
            const a = items[l.from], b = items[l.to];
            const p = ramp(t, l.at, l.at + 0.6, 'out');
            if (t < l.at) return null;
            // from the inner edge of one clipping to the inner edge of the other
            const dir = Math.sign(b.x - a.x) || 1;
            const ax = a.x + dir * (a.w / 2 + 6), ay = a.y + (l.dy ?? 0), bx = b.x - dir * (b.w / 2 + 6), by = b.y + (l.dy ?? 0);
            const mx = lerp(ax, bx, p), my = lerp(ay, by, p);
            return (
              <React.Fragment key={i}>
                <svg style={{position: 'absolute', inset: 0}} width={1920} height={1080}>
                  <line x1={ax} y1={ay} x2={mx} y2={my} stroke={C.red} strokeWidth={6} strokeLinecap="round" />
                  <circle cx={ax} cy={ay} r={11} fill={C.red} />
                  {p > 0.98 ? <circle cx={bx} cy={by} r={11} fill={C.red} /> : null}
                </svg>
                {l.label && t > l.at + 0.35 ? (
                  <div style={{position: 'absolute', left: (ax + bx) / 2 - 150, top: (ay + by) / 2 - 140, width: 300, textAlign: 'center', direction: 'rtl',
                    fontFamily: FONTS.kufi, fontWeight: 800, fontSize: 64, color: '#fff', background: 'rgba(12,14,18,0.88)', borderRadius: 14, padding: '4px 0 10px', textShadow: 'none',
                    opacity: ramp(t, l.at + 0.35, l.at + 0.7, 'out')}}>
                    {l.label}
                  </div>
                ) : null}
              </React.Fragment>
            );
          })}
        </CamWrap>
      </Handheld>
    </AbsoluteFill>
  );
};

// ---------- photo: full frame with a slow camera move ----------
export const PhotoShot: React.FC<{s: Shot}> = ({s}) => {
  const t = useT(s.start);
  const [x0, y0, x1, y1]: Box = s.crop ?? [0, 0, s.nat[0], s.nat[1]];
  // cover the 1920x1080 frame with the crop
  const k = Math.max(1920 / (x1 - x0), 1080 / (y1 - y0));
  const ox = (1920 - (x1 - x0) * k) / 2, oy = (1080 - (y1 - y0) * k) / 2;
  const fade = s.fadeIn ? ramp(t, s.start, s.start + s.fadeIn) : 1;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Handheld t={t} amount={s.handheld ?? 1}>
        <CamWrap cam={s.cam} t={t} t0={s.start} t1={s.end}>
          <div style={{position: 'absolute', inset: 0, overflow: 'hidden', opacity: fade}}>
            <Img src={staticFile(s.src)} style={{position: 'absolute', left: ox - x0 * k, top: oy - y0 * k, width: s.nat[0] * k, height: s.nat[1] * k,
              filter: s.grade ?? 'saturate(0.8) contrast(1.05)'}} />
          </div>
        </CamWrap>
      </Handheld>
    </AbsoluteFill>
  );
};

const Caption: React.FC<{c: {text: string; at: number; sub?: string}; t: number}> = ({c, t}) => {
  if (t < c.at) return null;
  const p = ramp(t, c.at, c.at + 0.4, 'out');
  return (
    <div style={{position: 'absolute', right: 110, bottom: 110, direction: 'rtl', opacity: p, transform: `translateY(${(1 - p) * 14}px)`}}>
      <div style={{fontFamily: FONTS.kufi, fontWeight: 800, fontSize: 58, color: '#fff', textShadow: '0 3px 18px rgba(0,0,0,0.7)'}}>{c.text}</div>
      {c.sub ? <div style={{fontFamily: FONTS.plex, fontSize: 32, color: C.amber, marginTop: 6, textShadow: '0 2px 10px rgba(0,0,0,0.7)'}}>{c.sub}</div> : null}
    </div>
  );
};

// ---------- video: a source clip, in its own time ----------
export const VideoShot: React.FC<{s: Shot}> = ({s}) => {
  const t = useT(s.start);
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <CamWrap cam={s.cam} t={t} t0={s.start} t1={s.end}>
        <OffthreadVideo src={staticFile(s.src)} startFrom={Math.round(s.from * fps)} muted style={{width: 1920, height: 1080, objectFit: 'cover', filter: s.grade}} />
      </CamWrap>
    </AbsoluteFill>
  );
};

// ---------- count: a number that the voice says, with one tick per unit ----------
export const CountShot: React.FC<{s: Shot}> = ({s}) => {
  const t = useT(s.start);
  const fade = 1; // fades are applied by ShotFrame
  const n: number = s.ticks ?? 0;
  return (
    <AbsoluteFill>
      <Board />
      <AbsoluteFill style={{opacity: fade}}>
        <Handheld t={t}>
          <CamWrap cam={s.cam} t={t} t0={s.start} t1={s.end}>
            <div style={{position: 'absolute', left: 0, right: 0, top: 250, textAlign: 'center', direction: 'rtl'}}>
              <span style={{fontFamily: FONTS.kufi, fontWeight: 900, fontSize: 330, color: C.amber, lineHeight: 1}}>{s.big}</span>
              <span style={{fontFamily: FONTS.kufi, fontWeight: 700, fontSize: 120, color: C.text, marginRight: 40}}>{s.unit}</span>
            </div>
            <div style={{position: 'absolute', top: 720, left: 0, right: 0, display: 'flex', justifyContent: 'center', gap: 18, direction: 'rtl'}}>
              {Array.from({length: n}).map((_, i) => {
                const at = lerp(s.tick0, s.tick1, n > 1 ? i / (n - 1) : 0);
                const on = ramp(t, at, at + 0.12, 'out');
                return <div key={i} style={{width: 54, height: 54, border: `3px solid ${on > 0 ? C.amber : '#3a4049'}`, background: `rgba(245,179,1,${on})`,
                  transform: `scale(${1 + (1 - on) * (on > 0 ? 0.25 : 0)})`}} />;
              })}
            </div>
            {s.sub ? <div style={{position: 'absolute', top: 820, left: 0, right: 0, textAlign: 'center', direction: 'rtl', fontFamily: FONTS.plex, fontSize: 40,
              color: C.dim, opacity: ramp(t, s.sub.at, s.sub.at + 0.4)}}>{s.sub.text}</div> : null}
          </CamWrap>
        </Handheld>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------- counter over a darkened photo ----------
export const CounterShot: React.FC<{s: Shot}> = ({s}) => {
  const t = useT(s.start);
  const p = ramp(t, s.count[0], s.count[1], 'out');
  const v = Math.round(lerp(0, s.value, p));
  const show = ramp(t, s.count[0] - 0.15, s.count[0] + 0.15);
  return (
    <AbsoluteFill>
      <PhotoShot s={{...s, kind: 'photo', grade: `${s.grade ?? 'saturate(0.6)'} brightness(${lerp(1, 0.38, show)})`}} />
      <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', direction: 'rtl', opacity: show}}>
        <div style={{fontFamily: FONTS.kufi, fontWeight: 900, fontSize: 260, color: '#fff', lineHeight: 1, fontVariantNumeric: 'tabular-nums', textShadow: '0 8px 40px rgba(0,0,0,0.6)'}}>
          {v.toLocaleString('en-US')}
        </div>
        <div style={{fontFamily: FONTS.kufi, fontWeight: 700, fontSize: 96, color: C.red, marginTop: 10, opacity: ramp(t, s.label.at, s.label.at + 0.3, 'out')}}>{s.label.text}</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------- type card: a sentence on paper, with a strike and a verdict ----------
export const TypeShot: React.FC<{s: Shot}> = ({s}) => {
  const t = useT(s.start);
  return (
    <AbsoluteFill>
      <Board />
      <Handheld t={t}>
        <CamWrap cam={s.cam} t={t} t0={s.start} t1={s.end}>
          <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', direction: 'rtl', gap: 30}}>
            {s.lines.map((l: any, i: number) => {
              if (t < l.at) return <div key={i} style={{height: l.size * 1.4}} />;
              const p = ramp(t, l.at, l.at + 0.35, 'out');
              return (
                <div key={i} style={{position: 'relative', fontFamily: FONTS.kufi, fontWeight: l.weight ?? 800, fontSize: l.size, color: l.color ?? C.text,
                  opacity: p, transform: `translateY(${(1 - p) * 18}px)`}}>
                  {l.parts ? l.parts.map((pt: any, j: number) => (
                    <span key={j} style={{position: 'relative', color: pt.color ?? undefined}}>
                      {pt.text}
                      {pt.strike !== undefined && t > pt.strike ? (
                        <span style={{position: 'absolute', right: 0, top: '54%', height: 10, background: C.red, borderRadius: 4,
                          width: `${ramp(t, pt.strike, pt.strike + 0.35, 'out') * 100}%`}} />
                      ) : null}
                    </span>
                  )) : l.text}
                </div>
              );
            })}
          </AbsoluteFill>
        </CamWrap>
      </Handheld>
    </AbsoluteFill>
  );
};

// ---------- chain: the links of a warning chain, one missing ----------
export const ChainShot: React.FC<{s: Shot}> = ({s}) => {
  const t = useT(s.start);
  const n = s.links.length;
  const bw = 330, gap = 90, total = n * bw + (n - 1) * gap, x0 = (1920 - total) / 2;
  return (
    <AbsoluteFill>
      <Board />
      <Handheld t={t}>
        <CamWrap cam={s.cam} t={t} t0={s.start} t1={s.end}>
          {s.links.map((l: any, i: number) => {
            // right to left
            const x = x0 + (n - 1 - i) * (bw + gap);
            const p = ramp(t, l.at, l.at + 0.3, 'out');
            const missing = !!l.missing;
            const blink = missing && t > (s.blink ?? 1e9) ? 0.55 + 0.45 * Math.cos((t - s.blink) * 7) : 1;
            return (
              <React.Fragment key={i}>
                {i > 0 ? <div style={{position: 'absolute', left: x + bw, top: 538, width: gap * p, height: 6, background: missing || s.links[i - 1].missing ? C.red : '#59606b'}} /> : null}
                <div style={{position: 'absolute', left: x, top: 440, width: bw, height: 200, opacity: p * blink, border: missing ? `5px dashed ${C.red}` : `3px solid #59606b`,
                  background: missing ? 'rgba(224,50,43,0.08)' : '#1c2129', borderRadius: 18, display: 'flex', alignItems: 'center', justifyContent: 'center', direction: 'rtl',
                  fontFamily: FONTS.kufi, fontWeight: 800, fontSize: missing ? 120 : 50, color: missing ? C.red : C.text, transform: `scale(${lerp(0.9, 1, p)})`}}>
                  {l.text}
                </div>
              </React.Fragment>
            );
          })}
        </CamWrap>
      </Handheld>
    </AbsoluteFill>
  );
};
