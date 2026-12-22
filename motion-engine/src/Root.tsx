import React from 'react';
import { Composition } from 'remotion';
import { MotionReel } from './MotionReel';
import { ExplainReel } from './ExplainReel';
import { IslamicReel } from './IslamicReel';
import timeline from './data/timeline.generated.json';
import timelineExplain from './data/timeline.explain.generated.json';
import timelineIslamic from './data/timeline.islamic.generated.json';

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
    <Composition
      id="ExplainReel"
      component={ExplainReel}
      durationInFrames={timelineExplain.durationFrames}
      fps={timelineExplain.fps}
      width={timelineExplain.width}
      height={timelineExplain.height}
    />
    <Composition
      id="Explain"
      component={ExplainReel}
      durationInFrames={timelineExplain.durationFrames}
      fps={timelineExplain.fps}
      width={timelineExplain.width}
      height={timelineExplain.height}
    />
    <Composition
      id="IslamicReel"
      component={IslamicReel}
      durationInFrames={timelineIslamic.durationFrames}
      fps={timelineIslamic.fps}
      width={timelineIslamic.width}
      height={timelineIslamic.height}
    />
  </>
);
