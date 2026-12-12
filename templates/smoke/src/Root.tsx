import React from "react";
import { Composition } from "remotion";
import { Smoke, type SmokeProps } from "./Smoke";

const FPS = 30;

export const Root: React.FC = () => (
  <Composition
    id="Smoke"
    component={Smoke}
    fps={FPS}
    width={1080}
    height={1920}
    durationInFrames={3 * FPS}
    defaultProps={{ title: "synthetic", seconds: 3 } satisfies SmokeProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.max(1, Math.round(Math.min(props.seconds, 10) * FPS)) })}
  />
);
