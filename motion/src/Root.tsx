import React from 'react';
import {AbsoluteFill, Composition, Sequence, useCurrentFrame, useVideoConfig} from 'remotion';
import {C, FONTS, FontLoader, Grain, lerp, ramp, useT} from './lib';
import {BoardShot, ChainShot, CountShot, CounterShot, PhotoShot, Shot, TypeShot, VideoShot} from './shots';
import {MapShot, TvShot} from './map';
import {Plates} from './plates';

type Cut = {fps: number; width: number; height: number; duration: number; shots: Shot[]; flashes?: number[]; fadeOut?: [number, number]; grain?: number};

const KINDS: Record<string, React.FC<{s: Shot}>> = {
  board: BoardShot, photo: PhotoShot, video: VideoShot, count: CountShot, counter: CounterShot, type: TypeShot, chain: ChainShot, map: MapShot, tv: TvShot,
};

const Overlays: React.FC<{cut: Cut}> = ({cut}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  const flash = (cut.flashes ?? []).some((x) => t >= x && t < x + 2 / fps);
  const out = cut.fadeOut ? ramp(t, cut.fadeOut[0], cut.fadeOut[1]) : 0;
  return (
    <>
      <Grain opacity={cut.grain ?? 0.1} />
      {flash ? <AbsoluteFill style={{background: '#fff', opacity: 0.85}} /> : null}
      {out > 0 ? <AbsoluteFill style={{background: '#000', opacity: out}} /> : null}
    </>
  );
};

// shot-level fades, caption (name tag) and counter overlays work on any kind
const ShotFrame: React.FC<{s: Shot; K: React.FC<{s: Shot}>}> = ({s, K}) => {
  const t = useT(s.start);
  const fin = s.fadeIn ? ramp(t, s.start, s.start + s.fadeIn) : 1;
  const fout = s.fadeOut ? 1 - ramp(t, s.fadeOut[0], s.fadeOut[1]) : 1;
  const inner = {...s, fadeIn: undefined};
  const c = s.counter;
  const dim = c ? ramp(t, (c.dim ?? c.count)[0], (c.dim ?? c.count)[1]) : 0;
  return (
    <AbsoluteFill style={{opacity: fin * fout}}>
      <K s={inner} />
      {c ? (
        <>
          <AbsoluteFill style={{background: '#000', opacity: (c.dimAlpha ?? 0.62) * dim}} />
          {t >= c.count[0] - 0.1 ? (
            <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', direction: 'rtl'}}>
              <div style={{fontFamily: FONTS.kufi, fontWeight: 900, fontSize: 260, color: '#fff', lineHeight: 1.1, fontVariantNumeric: 'tabular-nums', textShadow: '0 8px 40px rgba(0,0,0,0.6)'}}>
                {Math.round(lerp(0, c.value, ramp(t, c.count[0], c.count[1], 'out'))).toLocaleString('en-US')}
              </div>
              <div style={{fontFamily: FONTS.kufi, fontWeight: 700, fontSize: 96, color: C.red, opacity: ramp(t, c.label.at, c.label.at + 0.3, 'out')}}>{c.label.text}</div>
            </AbsoluteFill>
          ) : null}
        </>
      ) : null}
      {s.caption && t >= s.caption.at ? (
        <div style={{position: 'absolute', right: 120, bottom: 120, direction: 'rtl', background: 'rgba(10,12,16,0.82)', padding: '18px 30px 22px', borderRight: `8px solid ${C.amber}`,
          opacity: ramp(t, s.caption.at, s.caption.at + 0.35, 'out') * (s.caption.until ? 1 - ramp(t, s.caption.until + 1.2, s.caption.until + 1.6) : 1)}}>
          <div style={{fontFamily: FONTS.kufi, fontWeight: 800, fontSize: 54, color: '#fff'}}>{s.caption.text}</div>
          {s.caption.sub ? <div style={{fontFamily: FONTS.plex, fontSize: 30, color: C.amber, marginTop: 4}}>{s.caption.sub}</div> : null}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

export const CutComp: React.FC<Cut> = (cut) => {
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <FontLoader />
      {cut.shots.map((s) => {
        const K = KINDS[s.kind];
        const from = Math.round(s.start * fps);
        const dur = Math.max(1, Math.round(s.end * fps) - from);
        return K ? (
          <Sequence key={s.id} from={from} durationInFrames={dur} name={`${s.id} ${s.kind}`}>
            <ShotFrame s={s} K={K} />
          </Sequence>
        ) : null;
      })}
      <Overlays cut={cut} />
    </AbsoluteFill>
  );
};

export const Root: React.FC = () => (
  <>
  <Composition
    id="Cut"
    component={CutComp as any}
    width={1920}
    height={1080}
    fps={30}
    durationInFrames={300}
    defaultProps={{fps: 30, width: 1920, height: 1080, duration: 10, shots: []} as any}
    calculateMetadata={({props}: any) => ({durationInFrames: Math.round(props.duration * props.fps), fps: props.fps, width: props.width, height: props.height})}
  />
  <Composition
    id="Plates"
    component={Plates as any}
    width={1920}
    height={1080}
    fps={25}
    durationInFrames={250}
    defaultProps={{fps: 25, width: 1920, height: 1080, duration: 10, plates: []} as any}
    calculateMetadata={({props}: any) => ({durationInFrames: Math.round(props.duration * props.fps), fps: props.fps, width: props.width, height: props.height})}
  />
  </>
);
