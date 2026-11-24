import React from "react";
import { Composition } from "remotion";
import { BanterShort, BanterProps } from "./BanterShort";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="BanterShort"
      component={BanterShort}
      durationInFrames={1200}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={{
        durationSec: 40,
        audioUrl: "mixed_audio.mp3",
        brandTag: "@DoggoLogic",
        lines: [],
      }}
      calculateMetadata={({ props }) => ({
        durationInFrames: Math.max(90, Math.ceil((props.durationSec || 40) * 30)),
      })}
    />
  );
};
