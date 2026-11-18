"use client"

import React from "react"

export function ThinkingBubble({ label }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="self-start max-w-[75%] px-4 py-3 rounded-2xl border border-purple-500/20 bg-zinc-900/70 text-gray-100 backdrop-blur-sm flex items-center gap-3 thinking-bubble"
    >
      <div className="dots flex items-end gap-1.5">
        <span className="dot" />
        <span className="dot" />
        <span className="dot" />
      </div>
      <span className="text-sm text-gray-300 tracking-wide">{label}</span>
      <span className="shimmer" aria-hidden />
      <style jsx>{`
        .thinking-bubble {
          position: relative;
          overflow: hidden;
        }
        .dots .dot {
          width: 7px;
          height: 7px;
          border-radius: 9999px;
          background: linear-gradient(180deg, #c4b5fd, #8b5cf6);
          opacity: 0.6;
          transform-origin: center;
          animation: pulse 1.2s cubic-bezier(0.4, 0, 0.2, 1) infinite;
        }
        .dots .dot:nth-child(2) { animation-delay: 0.15s; }
        .dots .dot:nth-child(3) { animation-delay: 0.3s; }
        @keyframes pulse {
          0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
          40%           { transform: scale(1);   opacity: 1; }
        }
        .shimmer {
          position: absolute;
          inset: 0;
          background: linear-gradient(
            100deg,
            transparent 30%,
            rgba(168, 85, 247, 0.12) 50%,
            transparent 70%
          );
          transform: translateX(-100%);
          animation: shimmer 2s ease-in-out infinite;
          pointer-events: none;
        }
        @keyframes shimmer {
          0%   { transform: translateX(-100%); }
          100% { transform: translateX(100%); }
        }
      `}</style>
    </div>
  )
}

export function ListeningBubble({ label }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="self-start max-w-[75%] px-4 py-3 rounded-2xl border border-cyan-400/25 bg-zinc-900/70 text-gray-100 backdrop-blur-sm flex items-center gap-3 listening-bubble"
    >
      <div className="bars flex items-center gap-1 h-5">
        <span className="bar" />
        <span className="bar" />
        <span className="bar" />
        <span className="bar" />
        <span className="bar" />
      </div>
      <span className="text-sm text-gray-300 tracking-wide">{label}</span>
      <style jsx>{`
        .bars .bar {
          width: 3px;
          height: 100%;
          border-radius: 9999px;
          background: linear-gradient(180deg, #67e8f9, #06b6d4);
          transform-origin: center;
          animation: wave 1s ease-in-out infinite;
        }
        .bars .bar:nth-child(1) { animation-delay: 0s; }
        .bars .bar:nth-child(2) { animation-delay: 0.12s; }
        .bars .bar:nth-child(3) { animation-delay: 0.24s; }
        .bars .bar:nth-child(4) { animation-delay: 0.12s; }
        .bars .bar:nth-child(5) { animation-delay: 0s; }
        @keyframes wave {
          0%, 100% { transform: scaleY(0.35); opacity: 0.55; }
          50%      { transform: scaleY(1);    opacity: 1; }
        }
      `}</style>
    </div>
  )
}

export function FullScreenStatus({ mode, label }) {
  const palette =
    mode === "thinking"
      ? { core: "#a78bfa", glow: "rgba(168,85,247,0.45)" }
      : { core: "#22d3ee", glow: "rgba(34,211,238,0.45)" }

  return (
    <div
      role="status"
      aria-live="assertive"
      className="fixed inset-0 z-40 flex flex-col items-center justify-center bg-black/70 backdrop-blur-md fs-status"
    >
      <div className="visual">
        <span className="ring r1" />
        <span className="ring r2" />
        <span className="ring r3" />
        {mode === "thinking" ? (
          <div className="dots flex items-end gap-3">
            <span className="dot" />
            <span className="dot" />
            <span className="dot" />
          </div>
        ) : (
          <div className="bars flex items-center gap-2">
            <span className="bar" />
            <span className="bar" />
            <span className="bar" />
            <span className="bar" />
            <span className="bar" />
            <span className="bar" />
            <span className="bar" />
          </div>
        )}
      </div>
      <p className="mt-10 text-2xl tracking-wide text-gray-100 font-light">{label}</p>

      <style jsx>{`
        .fs-status { animation: fade-in 240ms ease-out; }
        @keyframes fade-in {
          from { opacity: 0; }
          to   { opacity: 1; }
        }
        .visual {
          position: relative;
          width: 320px;
          height: 320px;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        .ring {
          position: absolute;
          inset: 0;
          border-radius: 9999px;
          border: 2px solid ${palette.core};
          opacity: 0;
          animation: ring 2.6s cubic-bezier(0.22, 1, 0.36, 1) infinite;
          box-shadow: 0 0 80px ${palette.glow};
        }
        .ring.r2 { animation-delay: 0.65s; }
        .ring.r3 { animation-delay: 1.3s; }
        @keyframes ring {
          0%   { transform: scale(0.4); opacity: 0.85; }
          70%  { opacity: 0.08; }
          100% { transform: scale(1.4); opacity: 0; }
        }
        .dots .dot {
          width: 22px;
          height: 22px;
          border-radius: 9999px;
          background: ${palette.core};
          box-shadow: 0 0 30px ${palette.glow};
          animation: dpulse 1.2s cubic-bezier(0.4, 0, 0.2, 1) infinite;
        }
        .dots .dot:nth-child(2) { animation-delay: 0.18s; }
        .dots .dot:nth-child(3) { animation-delay: 0.36s; }
        @keyframes dpulse {
          0%, 80%, 100% { transform: translateY(0)      scale(0.7); opacity: 0.45; }
          40%           { transform: translateY(-18px)  scale(1);   opacity: 1; }
        }
        .bars .bar {
          width: 8px;
          height: 100px;
          border-radius: 9999px;
          background: linear-gradient(180deg, ${palette.core}, ${palette.core}aa);
          box-shadow: 0 0 24px ${palette.glow};
          transform-origin: center;
          animation: bwave 1s ease-in-out infinite;
        }
        .bars .bar:nth-child(1) { animation-delay: 0s;    }
        .bars .bar:nth-child(2) { animation-delay: 0.08s; }
        .bars .bar:nth-child(3) { animation-delay: 0.16s; }
        .bars .bar:nth-child(4) { animation-delay: 0.24s; }
        .bars .bar:nth-child(5) { animation-delay: 0.16s; }
        .bars .bar:nth-child(6) { animation-delay: 0.08s; }
        .bars .bar:nth-child(7) { animation-delay: 0s;    }
        @keyframes bwave {
          0%, 100% { transform: scaleY(0.25); opacity: 0.5; }
          50%      { transform: scaleY(1);    opacity: 1; }
        }
      `}</style>
    </div>
  )
}
