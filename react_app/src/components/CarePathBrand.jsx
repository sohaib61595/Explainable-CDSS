import React from "react";

/**
 * CarePath CDSS Medical Cross + ECG Pulse Icon
 */
export function CarePathLogo({ className = "w-12 h-12" }) {
  return (
    <svg
      viewBox="0 0 80 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <path
        d="M31 8C31 6.34315 32.3431 5 34 5H46C47.6569 5 49 6.34315 49 8V19H60C61.6569 19 63 20.3431 63 22V38C63 39.6569 61.6569 41 60 41H49V52C49 53.6569 47.6569 55 46 55H34C32.3431 55 31 53.6569 31 52V41H20C18.3431 41 17 39.6569 17 38V22C17 20.3431 18.3431 19 20 19H31V8Z"
        stroke="currentColor"
        strokeWidth="3.5"
        strokeLinejoin="round"
      />
      <path
        d="M8 31H26L31 20L37 42L43 16L48 36L52 31H72"
        stroke="currentColor"
        strokeWidth="3.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

/**
 * Admin Console Shield + Cross + ECG Icon
 */
export function CarePathShieldLogo({ className = "w-14 h-14" }) {
  return (
    <svg
      viewBox="0 0 80 84"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <path
        d="M40 6L12 16V40C12 58.2 24.1 72.7 40 78C55.9 72.7 68 58.2 68 40V16L40 6Z"
        stroke="currentColor"
        strokeWidth="3.5"
        strokeLinejoin="round"
      />
      <path
        d="M34 25H46V35H56V47H46V57H34V47H24V35H34V25Z"
        stroke="currentColor"
        strokeWidth="2.8"
        strokeLinejoin="round"
      />
      <path
        d="M19 41H30L34 32L39 50L44 29L48 44L51 41H61"
        stroke="currentColor"
        strokeWidth="2.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

/**
 * Subtle geometric constellation & medical-cross watermark overlay
 */
export function NetworkMeshBg({ className = "", position = "full" }) {
  return (
    <svg
      viewBox="0 0 400 400"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={`pointer-events-none select-none ${className}`}
      aria-hidden="true"
      preserveAspectRatio="xMidYMid slice"
    >
      <g stroke="white" strokeOpacity="0.14" strokeWidth="1">
        {position !== "bottom" && (
          <>
            <line x1="210" y1="0" x2="290" y2="55" />
            <line x1="290" y1="55" x2="365" y2="30" />
            <line x1="290" y1="55" x2="335" y2="120" />
            <line x1="365" y1="30" x2="400" y2="95" />
            <line x1="335" y1="120" x2="400" y2="95" />
            <line x1="245" y1="115" x2="290" y2="55" />
            <line x1="245" y1="115" x2="335" y2="120" />
            <line x1="245" y1="115" x2="305" y2="170" />
            <line x1="335" y1="120" x2="390" y2="180" />
          </>
        )}
        <line x1="0" y1="270" x2="65" y2="305" />
        <line x1="65" y1="305" x2="125" y2="280" />
        <line x1="65" y1="305" x2="45" y2="370" />
        <line x1="65" y1="305" x2="135" y2="355" />
        <line x1="125" y1="280" x2="135" y2="355" />
        <line x1="125" y1="280" x2="205" y2="335" />
        <line x1="135" y1="355" x2="205" y2="335" />
        <line x1="45" y1="370" x2="115" y2="400" />
        <line x1="135" y1="355" x2="115" y2="400" />
        <line x1="205" y1="335" x2="265" y2="390" />
      </g>
      <g fill="white" fillOpacity="0.22">
        {position !== "bottom" && (
          <>
            <circle cx="290" cy="55" r="3.5" />
            <circle cx="365" cy="30" r="3" />
            <circle cx="335" cy="120" r="4" />
            <circle cx="245" cy="115" r="2.8" />
            <circle cx="305" cy="170" r="2.5" />
          </>
        )}
        <circle cx="65" cy="305" r="4" />
        <circle cx="125" cy="280" r="3" />
        <circle cx="45" cy="370" r="2.8" />
        <circle cx="135" cy="355" r="3.5" />
        <circle cx="205" cy="335" r="2.8" />
      </g>
      {/* Subtle medical crosses */}
      <g fill="white" fillOpacity="0.08">
        {position !== "bottom" && (
          <>
            <path d="M238 40h10v-10h8v10h10v8h-10v10h-8v-10h-10z" />
            <path d="M352 135h7v-7h6v7h7v6h-7v7h-6v-7h-7z" />
          </>
        )}
        <path d="M26 230h9v-9h7v9h9v7h-9v9h-7v-9h-9z" />
        <path d="M168 355h8v-8h6v8h8v6h-8v8h-6v-8h-8z" />
      </g>
    </svg>
  );
}
