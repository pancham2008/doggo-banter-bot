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

  const activeIdx = Math.max(
    0,
    lines.findIndex((l) => sec >= l.startSec && sec <= l.endSec + 0.14)
  );
  const active = lines[activeIdx] ||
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

  const lineStartFrame = Math.floor(active.startSec * fps);
  const lineDurFrames = Math.max(12, Math.ceil((active.endSec - active.startSec) * fps));
  const localFrame = Math.max(0, frame - lineStartFrame);
  const progress = Math.min(1, localFrame / lineDurFrames);

  // Dynamic alternating Zoom-In & Zoom-Out + Punch-Zoom on shocked/angry/crying!
  const isDramatic = active.emotion === "shocked" || active.emotion === "angry" || active.emotion === "crying";
  const zoomIn = activeIdx % 2 === 0;
  const baseScale = isDramatic
    ? interpolate(progress, [0, 0.25, 1], [1.0, 1.18, 1.12])
    : zoomIn
      ? interpolate(progress, [0, 1], [1.0, 1.14])
      : interpolate(progress, [0, 1], [1.14, 1.0]);

  // Subtle comedic shake during the first 10 frames of dramatic reactions
  const shakeX = isDramatic && localFrame < 10 ? Math.sin(localFrame * 2.6) * 9 : 0;
  const shakeRot = isDramatic && localFrame < 10 ? Math.sin(localFrame * 2.1) * 1.4 : active.emotion === "smug" ? interpolate(progress, [0, 1], [-1.2, 1.2]) : 0;

  const pop = spring({ frame: localFrame, fps, config: { damping: 12, stiffness: 230 } });
  const captionScale = interpolate(pop, [0, 1], [0.88, 1.0]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#FFFFFF", justifyContent: "center", alignItems: "center" }}>
      {audioUrl ? <Audio src={staticFile(audioUrl)} /> : null}

      {/* Center 4:5 Expressive Meme Photo Frame with Zoom-In / Zoom-Out & Shake */}
      <div
        style={{
          width: 920,
          height: 1180,
          position: "relative",
          overflow: "hidden",
          backgroundColor: "#141414",
          borderRadius: 8,
        }}
      >
        {active.imageSrc ? (
          <Img
            src={staticFile(active.imageSrc)}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `translateX(${shakeX}px) scale(${baseScale}) rotate(${shakeRot}deg)`,
            }}
          />
        ) : null}

        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            bottom: 0,
            height: 300,
            background: "linear-gradient(to top, rgba(0,0,0,0.72), rgba(0,0,0,0))",
          }}
        />

        {/* Bold Yellow-Outlined Captions + Full-Color Emojis */}
        <div
          style={{
            position: "absolute",
            left: 34,
            right: 34,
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

      {/* Clean @Handle Watermark on White Border */}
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
