import React from 'react';
import { Composition } from 'remotion';
import { MotionReel } from './MotionReel';
import timeline from './data/timeline.generated.json';

export const Root: React.FC = () => (
  <>
    <Composition
      id="MotionReel"
      component={MotionReel}
      durationInFrames={timeline.durationFrames}
      fps={timeline.fps}
      width={timeline.width}
      height={timeline.height}
    />
  </>
);