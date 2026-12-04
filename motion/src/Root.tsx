import React from 'react';
import {Composition} from 'remotion';
import {Plates} from './plates';

// One composition: the type layer of a plates build (editor/plates.py). The v1 shot-kind engine (Composition "Cut",
// shots.tsx, map.tsx, lib.tsx) was retired on 2026-12-02: its look was rejected in round 1 (docs/picture.md → History).
export const Root: React.FC = () => (
  <Composition
    id="Plates"
    component={Plates as any}
    width={1920}
    height={1080}
    fps={25}
    durationInFrames={250}
    defaultProps={{fps: 25, width: 1920, height: 1080, duration: 10, plates: []} as any}
    calculateMetadata={({props}: any) => ({
      durationInFrames: Math.max(1, props.sprite ? (props.texts ?? []).length : props.frames ? props.frames.length : Math.round(props.duration * props.fps)),
      fps: props.fps, width: props.width, height: props.height})}
  />
);
