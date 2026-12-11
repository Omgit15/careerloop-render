import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

export type SmokeProps = { title: string; seconds: number };

// A synthetic frame: a title that fades in over a slate ground and a counter that runs to 100.
export const Smoke: React.FC<SmokeProps> = ({ title }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const n = Math.round(interpolate(frame, [0, durationInFrames - 1], [0, 100], { extrapolateRight: "clamp" }));
  return (
    <AbsoluteFill style={{ background: "#222222", color: "#FFFFFF", fontFamily: "Noto Sans, sans-serif",
      alignItems: "center", justifyContent: "center", gap: 40 }}>
      <div style={{ fontSize: 96, fontWeight: 800, maxWidth: 900, textAlign: "center", opacity: interpolate(frame, [0, 15], [0, 1], { extrapolateRight: "clamp" }) }}>{title}</div>
      <div style={{ fontSize: 220, fontWeight: 900, color: "#3399FF" }}>{n}</div>
    </AbsoluteFill>
  );
};
