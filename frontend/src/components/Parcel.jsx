import React from "react";
export default function Parcel() {
  return (
    <svg
      className="parcel"
      viewBox="0 0 260 184"
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse">
          <circle cx="2" cy="2" r="1.2" fill="#84bcaa" />
        </pattern>
      </defs>
      <path d="M5 18H253V173H5z" fill="url(#dots)" opacity=".55" />
      <path d="M10 135l99-48 131 54-93 42z" fill="#bddfd2" />
      <g stroke="#175749" strokeWidth="2" strokeLinejoin="round">
        <path d="M46 59l73-34 79 32-73 37z" fill="#ffdc9f" />
        <path d="M46 59v73l79 37V94z" fill="#f9bd72" />
        <path d="M125 94l73-37v76l-73 36z" fill="#e99b51" />
        <path d="M72 47l76 35v23l22-11V71L94 36z" fill="#fff0ce" />
        <path d="M60 95l36 16v25l-36-16z" fill="#fffaf1" />
        <path d="M67 105l20 9m-20-2l13 6" />
        <path d="M150 138l31-15m-23 5v-14l-4 7m4-7l4 3m11 4v-14l-4 7m4-7l4 3" />
        <circle cx="195" cy="49" r="30" fill="#17725f" />
        <path
          d="M182 48l9 9 17-18"
          stroke="#fff"
          strokeWidth="5"
          strokeLinecap="round"
        />
        <path d="M26 37h14m-7-7v14m186 62h14m-7-7v14" strokeLinecap="round" />
      </g>
    </svg>
  );
}
