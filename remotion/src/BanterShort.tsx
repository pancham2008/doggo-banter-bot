import React from "react";
import { AbsoluteFill, Audio, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export interface BanterLine {
  index: number;
  speaker: "A" | "B";
  text: string;
  emotion: string;
  emoji: string;
  startSec: number;
  endSec: number;
  imageSrc?: string;
}

export interface BanterProps {
  durationSec: number;
  audioUrl: string;
  brandTag: string;
  lines: BanterLine[];
}

export const BanterShort: React.FC<BanterProps> = ({ audioUrl, brandTag, lines }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  const active =
    lines.find((l) => sec >= l.startSec && sec <= l.endSec + 0.14) ||
    lines[lines.length - 1] || {
      index: 0,
      speaker: "A",
      text: "",
      emotion: "smug",
      emoji: "",
      startSec: 0,
      endSec: 1,
      imageSrc: "",
    };

  const localFrame = Math.max(0, frame - Math.floor(active.startSec * fps));
  const pop = spring({ frame: localFrame, fps, config: { damping: 14, stiffness: 210 } });
  const scale = interpolate(pop, [0, 1], [1.045, 1.0]);
  const captionScale = interpolate(pop, [0, 1], [0.92, 1.0]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#FFFFFF", justifyContent: "center", alignItems: "center" }}>
      {audioUrl ? <Audio src={staticFile(audioUrl)} /> : null}

      {/* Center 4:5 Expressive Character Photo Frame (exact @Undefined_Girl viral style) */}
      <div
        style={{
          width: 920,
          height: 1180,
          position: "relative",
          overflow: "hidden",
          backgroundColor: "#141414",
          borderRadius: 6,
        }}
      >
        {active.imageSrc ? (
          <Img
            src={staticFile(active.imageSrc)}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `scale(${scale})`,
            }}
          />
        ) : null}

        {/* Subtle bottom gradient for crisp caption readability */}
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            bottom: 0,
            height: 290,
            background: "linear-gradient(to top, rgba(0,0,0,0.68), rgba(0,0,0,0))",
          }}
        />

        {/* Bold Yellow-Outlined Comedy Captions + Emoji */}
        <div
          style={{
            position: "absolute",
            left: 36,
            right: 36,
            bottom: 58,
            textAlign: "center",
            transform: `scale(${captionScale})`,
          }}
        >
          <span
            style={{
              fontFamily: "DejaVu Sans, 'Noto Color Emoji', Arial, sans-serif",
              fontWeight: 900,
              fontSize: 54,
              lineHeight: 1.24,
              color: "#FFE600",
              WebkitTextStroke: "3px #000000",
              textShadow: "0 4px 14px rgba(0,0,0,0.95)",
              display: "inline-block",
            }}
          >
            {active.text} {active.emoji}
          </span>
        </div>
      </div>

      {/* Clean @Handle Watermark on White Border Below Frame */}
      <div
        style={{
          marginTop: 28,
          fontFamily: "DejaVu Sans, 'Noto Color Emoji', Arial, sans-serif",
          fontSize: 34,
          fontWeight: 600,
          color: "#222222",
          letterSpacing: 0.4,
        }}
      >
        {brandTag || "@DoggoLogic"}
      </div>
    </AbsoluteFill>
  );
};
