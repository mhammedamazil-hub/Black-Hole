import React from 'react';
import { Composition } from 'remotion';
import { Reel } from './Reel';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="InstagramReel"
      component={Reel}
      durationInFrames={600}
      fps={30}
      width={1080}
      height={1920}
    />
  );
};
