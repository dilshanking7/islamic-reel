import React from 'react';
import type { SceneProps } from '../retro';
import { HeroStampHook, BentoUnlockGrid, SpotlightRevealCard, AnimatedCounterMetric, SplitComparisonTimeline, InteractiveCtaPrompt } from './RetroScenes';

export const SCENE_COUNT = 6;

// 6 alag layouts; kind index in par map hota hai taaki consecutive beats kabhi ek jaise na dikhen.
export const RetroScene: React.FC<SceneProps & { kind: number }> = ({ kind, ...props }) => {
  switch (((kind % SCENE_COUNT) + SCENE_COUNT) % SCENE_COUNT) {
    case 0: return <HeroStampHook {...props} />;
    case 1: return <BentoUnlockGrid {...props} />;
    case 2: return <SpotlightRevealCard {...props} />;
    case 3: return <AnimatedCounterMetric {...props} />;
    case 4: return <SplitComparisonTimeline {...props} />;
    default: return <InteractiveCtaPrompt {...props} />;
  }
};
