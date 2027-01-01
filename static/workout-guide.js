/* Visual Workout Guide tab for Lifeline (uses Lifeline's api(), logWorkoutSegment(), toast(), currentPerson) */
(function () {
  const STOIC_PROMPTS = [
    "Focus only on what is in your control today; let the rest pass like weather.",
    "Do the next right thing calmly — steady effort beats rushing every time.",
    "Meet today's friction with patience; a calm mind is stronger than anger.",
    "Discipline is choosing what you want most over what is easiest right now.",
    "Be fully present with the people in front of you today — nothing else needs your worry.",
    "Small daily habits quietly build the strength you'll thank yourself for next year.",
    "Rest is part of the work; breathe slow, recover well, and move forward steady."
  ];

  const SVGS = {
    warmup: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Arm circles and torso twist warm-up">
        <g transform="translate(82, 10)">
          <path d="M -52 38 A 14 14 0 1 1 -52 62" fill="none" stroke="#f97316" stroke-width="2.6" stroke-dasharray="4 3"/>
          <polygon points="-52,33 -57,41 -47,41" fill="#f97316"/>
          <path d="M 52 38 A 14 14 0 1 0 52 62" fill="none" stroke="#f97316" stroke-width="2.6" stroke-dasharray="4 3"/>
          <polygon points="52,33 47,41 57,41" fill="#f97316"/>
          <circle cx="0" cy="18" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 15 Q 0 3 11 15" fill="#64748b"/>
          <rect x="-15" y="33" width="30" height="42" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <circle cx="-15" cy="40" r="6" fill="#ef4444" opacity="0.45"/>
          <circle cx="15" cy="40" r="6" fill="#ef4444" opacity="0.45"/>
          <line x1="-15" y1="42" x2="-48" y2="48" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="15" y1="42" x2="48" y2="48" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <path d="M -15 74 L 15 74 L 18 96 L 3 96 L 0 85 L -3 96 L -18 96 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-9" y1="96" x2="-10" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="9" y1="96" x2="10" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <ellipse cx="-11" cy="126" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="11" cy="126" rx="8" ry="4" fill="#475569"/>
        </g>
        <g transform="translate(236, 10)">
          <path d="M -28 58 Q 0 70 28 58" fill="none" stroke="#14b8a6" stroke-width="2.6"/>
          <polygon points="31,56 23,54 27,63" fill="#14b8a6"/>
          <polygon points="-31,56 -23,54 -27,63" fill="#14b8a6"/>
          <circle cx="0" cy="18" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 15 Q 0 3 11 15" fill="#64748b"/>
          <rect x="-14" y="33" width="28" height="42" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <path d="M -14 43 L -26 52 L -6 54" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 14 43 L 26 52 L 6 54" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M -14 74 L 14 74 L 18 96 L 3 96 L 0 85 L -3 96 L -18 96 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-10" y1="96" x2="-16" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="10" y1="96" x2="16" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <ellipse cx="-17" cy="126" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="17" cy="126" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    psvr2: `
      <svg viewBox="0 0 320 148" role="img" aria-label="PSVR2 cardio active stance">
        <path d="M 60 40 Q 74 28 92 32" fill="none" stroke="#38bdf8" stroke-width="3" stroke-linecap="round"/>
        <path d="M 52 54 Q 68 46 82 48" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" opacity="0.7"/>
        <path d="M 260 40 Q 246 28 228 32" fill="none" stroke="#f97316" stroke-width="3" stroke-linecap="round"/>
        <path d="M 268 54 Q 252 46 238 48" fill="none" stroke="#f97316" stroke-width="2.5" stroke-linecap="round" opacity="0.7"/>
        <g transform="translate(160, 8)">
          <circle cx="0" cy="22" r="13" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -12 18 Q 0 6 12 18" fill="#64748b"/>
          <rect x="-15" y="14" width="30" height="12" rx="6" fill="#f8fafc" stroke="#1e293b" stroke-width="2.2"/>
          <rect x="-11" y="17" width="22" height="6" rx="3" fill="#0f172a"/>
          <rect x="-16" y="38" width="32" height="42" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <circle cx="4" cy="52" r="7" fill="#ef4444" opacity="0.45"/>
          <path d="M -16 47 L -38 58 L -48 40" fill="none" stroke="#e2b99b" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="-50" cy="36" r="10" fill="none" stroke="#f8fafc" stroke-width="3.5"/>
          <circle cx="-50" cy="36" r="10" fill="none" stroke="#334155" stroke-width="1"/>
          <line x1="-50" y1="36" x2="-50" y2="44" stroke="#1e293b" stroke-width="4" stroke-linecap="round"/>
          <path d="M 16 47 L 40 52 L 50 32" fill="none" stroke="#e2b99b" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="52" cy="28" r="10" fill="none" stroke="#f8fafc" stroke-width="3.5"/>
          <circle cx="52" cy="28" r="10" fill="none" stroke="#334155" stroke-width="1"/>
          <line x1="52" y1="28" x2="52" y2="36" stroke="#1e293b" stroke-width="4" stroke-linecap="round"/>
          <path d="M -16 78 L 16 78 L 22 100 L 4 100 L 0 88 L -4 100 L -22 100 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <path d="M -12 100 L -22 114 L -18 128" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 12 100 L 22 114 L 18 128" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <ellipse cx="-19" cy="131" rx="9" ry="4" fill="#475569"/>
          <ellipse cx="19" cy="131" rx="9" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    kb_halo: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Kettlebell halo 15 lb">
        <g transform="translate(160, 10)">
          <ellipse cx="0" cy="24" rx="48" ry="15" fill="none" stroke="#f97316" stroke-width="2.6" stroke-dasharray="6 4"/>
          <polygon points="-48,19 -53,28 -43,27" fill="#f97316"/>
          <polygon points="48,19 43,27 53,28" fill="#f97316"/>
          <circle cx="0" cy="22" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 18 Q 0 6 11 18" fill="#64748b"/>
          <rect x="-17" y="37" width="34" height="46" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <rect x="-10" y="54" width="20" height="24" rx="4" fill="#ef4444" opacity="0.38"/>
          <circle cx="-17" cy="43" r="6" fill="#ef4444" opacity="0.45"/>
          <circle cx="17" cy="43" r="6" fill="#ef4444" opacity="0.45"/>
          <path d="M -17 44 L -26 60 L -11 54" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 17 44 L 26 60 L 11 54" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M -10 58 L -10 49 Q 0 44 10 49 L 10 58" fill="none" stroke="#0f172a" stroke-width="4" stroke-linecap="round"/>
          <circle cx="0" cy="43" r="11" fill="#1e293b" stroke="#0f172a" stroke-width="1.5"/>
          <text x="0" y="47" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="bold">15</text>
          <path d="M -17 82 L 17 82 L 20 104 L 3 104 L 0 92 L -3 104 L -20 104 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-10" y1="104" x2="-12" y2="126" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="10" y1="104" x2="12" y2="126" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <ellipse cx="-13" cy="129" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="13" cy="129" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    plank: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Forearm plank on mat">
        <line x1="60" y1="52" x2="258" y2="95" stroke="#14b8a6" stroke-width="2" stroke-dasharray="5 4"/>
        <text x="165" y="45" text-anchor="middle" fill="#14b8a6" font-size="12" font-weight="bold">STRAIGHT LINE</text>
        <rect x="28" y="116" width="264" height="12" rx="6" fill="#3b82f6" opacity="0.85"/>
        <path d="M 94 74 L 94 112 L 64 112" fill="none" stroke="#e2b99b" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="64" cy="70" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 55 62 Q 67 54 75 66" fill="#64748b"/>
        <path d="M 78 65 L 166 79 L 162 96 L 76 82 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="132" cy="84" rx="22" ry="7" fill="#ef4444" opacity="0.48" transform="rotate(9 132 84)"/>
        <path d="M 164 78 L 204 86 L 200 101 L 160 95 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="201" y1="93" x2="256" y2="108" stroke="#e2b99b" stroke-width="10" stroke-linecap="round"/>
        <path d="M 255 104 L 263 115 L 252 115 Z" fill="#475569"/>
      </svg>`,

    pushup: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Pushup form">
        <rect x="28" y="118" width="264" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <path d="M 92 72 L 88 114 L 78 114" fill="none" stroke="#e2b99b" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="66" cy="56" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 57 48 Q 69 40 77 52" fill="#64748b"/>
        <path d="M 80 56 L 168 78 L 162 95 L 75 74 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="105" cy="71" rx="14" ry="7" fill="#ef4444" opacity="0.5" transform="rotate(14 105 71)"/>
        <path d="M 165 78 L 205 88 L 200 103 L 160 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="202" y1="95" x2="258" y2="112" stroke="#e2b99b" stroke-width="9.5" stroke-linecap="round"/>
        <path d="M 257 107 L 265 117 L 254 117 Z" fill="#475569"/>
        <path d="M 122 44 L 122 26" stroke="#f97316" stroke-width="3" stroke-linecap="round"/>
        <polygon points="122,20 116,30 128,30" fill="#f97316"/>
      </svg>`,

    goblet_squat: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Goblet squat 30 lb">
        <g transform="translate(160, 12)">
          <circle cx="0" cy="20" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 16 Q 0 4 11 16" fill="#64748b"/>
          <rect x="-16" y="34" width="32" height="40" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <path d="M -16 42 L -24 56 L -10 54" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 16 42 L 24 56 L 10 54" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="0" cy="54" r="12" fill="#1e293b" stroke="#0f172a" stroke-width="1.5"/>
          <text x="0" y="58" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="bold">30</text>
          <path d="M -18 72 L 18 72 L 32 96 L 14 98 L 0 84 L -14 98 L -32 96 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
          <ellipse cx="-22" cy="86" rx="10" ry="6" fill="#ef4444" opacity="0.45"/>
          <ellipse cx="22" cy="86" rx="10" ry="6" fill="#ef4444" opacity="0.45"/>
          <line x1="-26" y1="96" x2="-24" y2="122" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="26" y1="96" x2="24" y2="122" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <ellipse cx="-26" cy="126" rx="10" ry="4.5" fill="#475569"/>
          <ellipse cx="26" cy="126" rx="10" ry="4.5" fill="#475569"/>
        </g>
      </svg>`,

    overhead_press: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Single-arm overhead press 30 lb">
        <g transform="translate(160, 12)">
          <path d="M 38 48 L 38 14" stroke="#f97316" stroke-width="3" stroke-linecap="round"/>
          <polygon points="38,8 32,18 44,18" fill="#f97316"/>
          <circle cx="0" cy="34" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -10 31 Q 0 21 10 31" fill="#64748b"/>
          <rect x="-15" y="47" width="30" height="40" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <circle cx="15" cy="52" r="6" fill="#ef4444" opacity="0.5"/>
          <line x1="-15" y1="54" x2="-28" y2="74" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="15" y1="52" x2="18" y2="14" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <circle cx="18" cy="6" r="11" fill="#1e293b" stroke="#0f172a" stroke-width="1.5"/>
          <text x="18" y="10" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="bold">30</text>
          <path d="M -15 86 L 15 86 L 18 106 L 3 106 L 0 95 L -3 106 L -18 106 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-9" y1="106" x2="-11" y2="128" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="9" y1="106" x2="11" y2="128" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <ellipse cx="-12" cy="131" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="12" cy="131" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    tricep_ext: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Overhead tricep extension 15 lb">
        <g transform="translate(160, 12)">
          <circle cx="0" cy="34" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -10 31 Q 0 21 10 31" fill="#64748b"/>
          <rect x="-15" y="47" width="30" height="42" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <path d="M -15 53 L -19 26 L -8 12" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 15 53 L 19 26 L 8 12" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <ellipse cx="-18" cy="36" rx="5" ry="9" fill="#ef4444" opacity="0.45"/>
          <ellipse cx="18" cy="36" rx="5" ry="9" fill="#ef4444" opacity="0.45"/>
          <circle cx="0" cy="8" r="10" fill="#1e293b" stroke="#0f172a" stroke-width="1.5"/>
          <text x="0" y="12" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="bold">15</text>
          <path d="M -15 88 L 15 88 L 18 108 L 3 108 L 0 97 L -3 108 L -18 108 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-9" y1="108" x2="-10" y2="128" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="9" y1="108" x2="10" y2="128" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <ellipse cx="-11" cy="131" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="11" cy="131" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    situp: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Bent-knee situp on mat">
        <rect x="28" y="118" width="264" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <path d="M 185 46 Q 158 34 140 50" fill="none" stroke="#f97316" stroke-width="2.6"/>
        <polygon points="135,54 146,53 140,44" fill="#f97316"/>
        <circle cx="204" cy="54" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 195 48 Q 207 40 215 52" fill="#64748b"/>
        <path d="M 194 66 L 154 106 L 138 96 L 178 58 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="164" cy="86" rx="14" ry="7" fill="#ef4444" opacity="0.48" transform="rotate(-40 164 86)"/>
        <path d="M 186 70 L 168 78 L 180 86" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M 152 104 L 116 74 L 106 86 L 136 114 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="112" y1="80" x2="86" y2="114" stroke="#e2b99b" stroke-width="9" stroke-linecap="round"/>
        <ellipse cx="80" cy="116" rx="10" ry="4.5" fill="#475569"/>
      </svg>`,

    kb_row: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Single-arm kettlebell row 30 lb">
        <g transform="translate(152, 10)">
          <path d="M 24 88 L 24 58" stroke="#f97316" stroke-width="3" stroke-linecap="round"/>
          <polygon points="24,52 18,62 30,62" fill="#f97316"/>
          <circle cx="38" cy="28" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M 29 22 Q 41 14 49 26" fill="#64748b"/>
          <path d="M 26 36 L -28 52 L -22 70 L 32 54 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <ellipse cx="2" cy="52" rx="16" ry="6" fill="#ef4444" opacity="0.48" transform="rotate(-16 2 52)"/>
          <line x1="22" y1="50" x2="26" y2="82" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <path d="M 6 48 L -6 66 L 2 84" fill="none" stroke="#e2b99b" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="2" cy="96" r="12" fill="#1e293b" stroke="#0f172a" stroke-width="1.5"/>
          <text x="2" y="100" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="bold">30</text>
          <path d="M -28 52 L -8 68 L -18 92 L -36 86 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="26" y1="82" x2="24" y2="124" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="-26" y1="88" x2="-48" y2="124" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <ellipse cx="26" cy="127" rx="10" ry="4.5" fill="#475569"/>
          <ellipse cx="-50" cy="127" rx="10" ry="4.5" fill="#475569"/>
        </g>
      </svg>`,

    kb_swing: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Two-hand kettlebell swing 30 lb">
        <g transform="translate(82, 12)">
          <circle cx="16" cy="30" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M 8 40 L -24 62 L -16 76 L 16 54 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="6" y1="54" x2="-6" y2="92" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <circle cx="-8" cy="100" r="10" fill="#1e293b"/>
          <text x="-8" y="104" text-anchor="middle" fill="#f8fafc" font-size="9" font-weight="bold">30</text>
          <path d="M -24 62 L -6 74 L -12 96 L -28 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.6"/>
          <line x1="-18" y1="94" x2="-12" y2="122" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <ellipse cx="-10" cy="125" rx="9" ry="4" fill="#475569"/>
        </g>
        <path d="M 122 72 L 154 72" stroke="#f97316" stroke-width="3" stroke-linecap="round"/>
        <polygon points="160,72 150,66 150,78" fill="#f97316"/>
        <g transform="translate(212, 12)">
          <circle cx="0" cy="18" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-12" y="32" width="24" height="42" rx="7" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="10" y1="42" x2="54" y2="42" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <circle cx="64" cy="42" r="11" fill="#1e293b"/>
          <text x="64" y="46" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="bold">30</text>
          <path d="M -12 73 L 12 73 L 14 96 L -14 96 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.6"/>
          <ellipse cx="-6" cy="84" rx="8" ry="6" fill="#ef4444" opacity="0.48"/>
          <line x1="-2" y1="96" x2="-2" y2="122" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <ellipse cx="2" cy="125" rx="10" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    kb_curl: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Kettlebell bicep curl 15 lb">
        <g transform="translate(160, 10)">
          <path d="M 38 78 A 22 22 0 0 0 34 46" fill="none" stroke="#f97316" stroke-width="2.8"/>
          <polygon points="31,42 30,52 39,47" fill="#f97316"/>
          <circle cx="0" cy="18" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 15 Q 0 3 11 15" fill="#64748b"/>
          <rect x="-15" y="33" width="30" height="44" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="-15" y1="42" x2="-20" y2="76" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <path d="M 15 42 L 18 66 L 26 48" fill="none" stroke="#e2b99b" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="20" cy="54" r="6" fill="#ef4444" opacity="0.5"/>
          <circle cx="28" cy="40" r="10" fill="#1e293b"/>
          <text x="28" y="44" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="bold">15</text>
          <path d="M -15 76 L 15 76 L 18 98 L 3 98 L 0 87 L -3 98 L -18 98 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-9" y1="98" x2="-10" y2="124" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="9" y1="98" x2="10" y2="124" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <ellipse cx="-11" cy="128" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="11" cy="128" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    treadmill: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Flat treadmill brisk walk">
        <rect x="64" y="122" width="194" height="12" rx="6" fill="#334155"/>
        <line x1="234" y1="122" x2="246" y2="56" stroke="#475569" stroke-width="7" stroke-linecap="round"/>
        <path d="M 222 58 L 258 46" stroke="#1e293b" stroke-width="9" stroke-linecap="round"/>
        <text x="148" y="132" text-anchor="middle" fill="#5eb0ff" font-size="10" font-weight="bold">FLAT 0% INCLINE</text>
        <g transform="translate(154, 8)">
          <circle cx="8" cy="18" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -2 15 Q 9 5 18 15" fill="#64748b"/>
          <path d="M 0 32 L 22 34 L 16 74 L -6 72 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <circle cx="8" cy="48" r="6" fill="#ef4444" opacity="0.45"/>
          <path d="M 10 42 L 28 56 L 40 48" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 4 42 L -16 58 L -26 52" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M -6 72 L 16 74 L 24 94 L -14 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="12" y1="92" x2="32" y2="112" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="-6" y1="92" x2="-26" y2="112" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <ellipse cx="36" cy="114" rx="9" ry="4" fill="#475569"/>
          <ellipse cx="-28" cy="114" rx="9" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    suitcase_carry: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Kettlebell suitcase carry 30 lb">
        <g transform="translate(160, 10)">
          <line x1="-36" y1="36" x2="36" y2="36" stroke="#14b8a6" stroke-width="2" stroke-dasharray="4 3"/>
          <text x="0" y="10" text-anchor="middle" fill="#14b8a6" font-size="11" font-weight="bold">SHOULDERS LEVEL</text>
          <circle cx="0" cy="24" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-15" y="38" width="30" height="42" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <rect x="-14" y="52" width="8" height="24" rx="3" fill="#ef4444" opacity="0.5"/>
          <line x1="-15" y1="44" x2="-24" y2="76" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="15" y1="44" x2="22" y2="82" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <circle cx="24" cy="94" r="11" fill="#1e293b"/>
          <text x="24" y="98" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="bold">30</text>
          <path d="M -15 79 L 15 79 L 18 100 L 3 100 L 0 90 L -3 100 L -18 100 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-9" y1="100" x2="-12" y2="126" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="9" y1="100" x2="12" y2="126" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <ellipse cx="-13" cy="129" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="13" cy="129" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    cooldown: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Cross-body shoulder stretch and Child's Pose">
        <g transform="translate(76, 8)">
          <circle cx="0" cy="18" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -10 15 Q 0 5 10 15" fill="#64748b"/>
          <rect x="-14" y="32" width="28" height="40" rx="7" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <circle cx="-13" cy="39" r="6" fill="#ef4444" opacity="0.45"/>
          <line x1="-13" y1="40" x2="26" y2="42" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <path d="M 14 40 L 18 56 L 6 44" fill="none" stroke="#e2b99b" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M -14 71 L 14 71 L 17 92 L 3 92 L 0 82 L -3 92 L -17 92 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.6"/>
          <line x1="-8" y1="92" x2="-9" y2="112" stroke="#e2b99b" stroke-width="6.5" stroke-linecap="round"/>
          <line x1="8" y1="92" x2="9" y2="112" stroke="#e2b99b" stroke-width="6.5" stroke-linecap="round"/>
          <text x="0" y="132" text-anchor="middle" fill="currentColor" font-size="12" font-weight="bold">Shoulder 30s</text>
        </g>
        <g transform="translate(222, 8)">
          <rect x="-70" y="102" width="144" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
          <path d="M 12 96 L 44 96 L 34 72 Q 18 68 8 82 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <path d="M 16 74 Q -8 68 -28 84 L -24 96 L 14 94 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <ellipse cx="-6" cy="82" rx="14" ry="5" fill="#ef4444" opacity="0.35"/>
          <circle cx="-34" cy="91" r="10" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <line x1="-24" y1="88" x2="-60" y2="98" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <text x="2" y="132" text-anchor="middle" fill="currentColor" font-size="12" font-weight="bold">Child's Pose 45s</text>
        </g>
      </svg>`,

    meditation: `
      <svg viewBox="0 0 180 144" style="max-width:165px" role="img" aria-label="Seated meditation posture">
        <circle cx="90" cy="64" r="50" fill="none" stroke="#14b8a6" stroke-width="1.6" opacity="0.25"/>
        <circle cx="90" cy="64" r="36" fill="none" stroke="#14b8a6" stroke-width="1.6" opacity="0.45"/>
        <rect x="26" y="122" width="128" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <circle cx="90" cy="30" r="13" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 78 26 Q 90 14 102 26" fill="#64748b"/>
        <path d="M 84 31 Q 86 33 88 31" fill="none" stroke="#334155" stroke-width="1.6" stroke-linecap="round"/>
        <path d="M 92 31 Q 94 33 96 31" fill="none" stroke="#334155" stroke-width="1.6" stroke-linecap="round"/>
        <rect x="74" y="46" width="32" height="46" rx="10" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <path d="M 74 90 Q 48 94 46 112 Q 64 122 90 118 Q 116 122 134 112 Q 132 94 106 90 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <path d="M 74 56 L 56 84 L 62 104" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M 106 56 L 124 84 L 118 104" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>`,

    yoga_mountain: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Mountain Breath pose">
        <rect x="78" y="128" width="164" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <g transform="translate(160, 8)">
          <circle cx="0" cy="18" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 15 Q 0 3 11 15" fill="#64748b"/>
          <rect x="-15" y="32" width="30" height="44" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <ellipse cx="0" cy="58" rx="9" ry="12" fill="#ef4444" opacity="0.38"/>
          <line x1="-15" y1="40" x2="-22" y2="78" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="15" y1="40" x2="22" y2="78" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <path d="M -15 75 L 15 75 L 17 97 L 3 97 L 0 86 L -3 97 L -17 97 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-8" y1="97" x2="-8" y2="120" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="8" y1="97" x2="8" y2="120" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
        </g>
      </svg>`,

    yoga_warrior1: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Warrior I pose">
        <rect x="46" y="128" width="228" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <g transform="translate(160, 6)">
          <line x1="-4" y1="46" x2="-4" y2="10" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="6" y1="46" x2="6" y2="10" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <circle cx="0" cy="34" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-12" y="46" width="24" height="36" rx="7" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <path d="M -14 82 L 16 82 L 34 102 L 12 104 L -2 92 L -22 106 L -32 98 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="26" y1="100" x2="26" y2="122" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="-24" y1="100" x2="-52" y2="122" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
        </g>
      </svg>`,

    yoga_warrior2: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Warrior II pose">
        <rect x="42" y="128" width="236" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <g transform="translate(160, 10)">
          <circle cx="0" cy="20" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-14" y="34" width="28" height="40" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="-68" y1="44" x2="68" y2="44" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <path d="M -16 74 L 16 74 L 40 96 L 20 98 L 0 86 L -22 98 L -38 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="34" y1="95" x2="36" y2="118" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="-30" y1="94" x2="-56" y2="118" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
        </g>
      </svg>`,

    yoga_low_lunge: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Low lunge pose">
        <rect x="42" y="126" width="236" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <rect x="114" y="118" width="38" height="8" rx="4" fill="#94a3b8"/>
        <g transform="translate(160, 10)">
          <circle cx="0" cy="22" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-13" y="36" width="26" height="40" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="4" y1="50" x2="10" y2="74" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <path d="M -14 76 L 14 76 L 38 92 L 26 102 L 2 88 L -18 112 L -32 106 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <ellipse cx="-8" cy="92" rx="8" ry="6" fill="#ef4444" opacity="0.5"/>
          <line x1="34" y1="94" x2="34" y2="116" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="-26" y1="112" x2="-62" y2="114" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
        </g>
      </svg>`,

    yoga_downdog: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Downward dog pose">
        <rect x="34" y="122" width="252" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <line x1="88" y1="118" x2="148" y2="48" stroke="#e2b99b" stroke-width="8.5" stroke-linecap="round"/>
        <path d="M 134 62 L 172 34 L 184 48 L 146 76 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <circle cx="122" cy="78" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 172 34 L 204 72 L 190 82 L 164 48 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="198" y1="76" x2="224" y2="118" stroke="#e2b99b" stroke-width="8.5" stroke-linecap="round"/>
        <ellipse cx="208" cy="92" rx="7" ry="14" fill="#ef4444" opacity="0.45" transform="rotate(-28 208 92)"/>
      </svg>`,

    yoga_sphinx: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Sphinx pose">
        <rect x="28" y="118" width="264" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <path d="M 100 84 L 100 114 L 70 114" fill="none" stroke="#e2b99b" stroke-width="8.5" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="88" cy="60" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 96 74 Q 130 100 170 102 L 170 114 L 94 110 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="136" cy="98" rx="16" ry="5" fill="#ef4444" opacity="0.45" transform="rotate(14 136 98)"/>
        <rect x="168" y="100" width="42" height="14" rx="5" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="210" y1="110" x2="266" y2="113" stroke="#e2b99b" stroke-width="9" stroke-linecap="round"/>
      </svg>`,

    yoga_bridge: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Glute bridge pose">
        <rect x="28" y="118" width="264" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <circle cx="72" cy="106" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 86 106 L 166 72 L 172 88 L 94 116 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <path d="M 166 72 L 214 68 L 216 84 L 170 88 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <ellipse cx="188" cy="78" rx="16" ry="7" fill="#ef4444" opacity="0.5"/>
        <line x1="214" y1="76" x2="232" y2="115" stroke="#e2b99b" stroke-width="9" stroke-linecap="round"/>
        <line x1="94" y1="114" x2="176" y2="114" stroke="#e2b99b" stroke-width="6.5" stroke-linecap="round"/>
      </svg>`,

    yoga_twist: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Supine spinal twist">
        <rect x="28" y="114" width="264" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <circle cx="88" cy="96" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <line x1="88" y1="90" x2="128" y2="66" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
        <path d="M 98 96 L 166 92 L 166 110 L 98 110 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="146" cy="100" rx="14" ry="6" fill="#ef4444" opacity="0.45"/>
        <path d="M 164 90 L 204 86 L 200 108 L 164 110 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="200" y1="104" x2="262" y2="110" stroke="#e2b99b" stroke-width="8.5" stroke-linecap="round"/>
        <path d="M 192 92 L 214 72 L 234 94" fill="none" stroke="#e2b99b" stroke-width="8.5" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>`,

    yoga_child: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Child's Pose">
        <rect x="34" y="114" width="252" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <path d="M 188 108 L 234 108 L 222 78 Q 202 72 184 90 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <path d="M 194 80 Q 160 72 132 94 L 138 108 L 190 106 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="164" cy="92" rx="18" ry="6" fill="#ef4444" opacity="0.4"/>
        <circle cx="122" cy="100" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <line x1="136" y1="98" x2="82" y2="109" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
      </svg>`,

    stretch_standing: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Standing upper body stretches">
        <g transform="translate(94, 8)">
          <circle cx="4" cy="18" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-14" y="32" width="28" height="42" rx="7" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <path d="M 14 40 L 22 24 L 8 14" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
          <line x1="-14" y1="42" x2="-18" y2="78" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <path d="M -14 73 L 14 73 L 17 94 L 3 94 L 0 84 L -3 94 L -17 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.6"/>
          <line x1="-8" y1="94" x2="-9" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="8" y1="94" x2="9" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
        </g>
        <g transform="translate(226, 8)">
          <circle cx="0" cy="18" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-14" y="32" width="28" height="42" rx="7" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="-14" y1="40" x2="26" y2="42" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <path d="M 14 40 L 18 56 L 6 44" fill="none" stroke="#e2b99b" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M -14 73 L 14 73 L 17 94 L 3 94 L 0 84 L -3 94 L -17 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.6"/>
          <line x1="-8" y1="94" x2="-9" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="8" y1="94" x2="9" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
        </g>
      </svg>`
  };

  let wgWeekData = null;
  let wgSelectedDate = null;
  let wgStoicOffset = 0;

  // Timer state
  let timerSec = 45;
  let timerInit = 45;
  let timerHandle = null;
  let soundOn = true;
  let audioCtx = null;

  // Breath pacer state
  let breathHandle = null;
  let breathTick = 0;

  function wgEsc(s) {
    return String(s ?? '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function stateKey(dateStr) {
    const p = (typeof currentPerson !== 'undefined' && currentPerson) ? currentPerson : 'jack';
    return `lifeline_wg_${p}_${dateStr}`;
  }
  function getDayState(dateStr) {
    try { return JSON.parse(localStorage.getItem(stateKey(dateStr)) || '{}'); }
    catch { return {}; }
  }
  function setDayState(dateStr, obj) {
    try { localStorage.setItem(stateKey(dateStr), JSON.stringify(obj)); } catch {}
  }

  function primeAudio() {
    if (!soundOn) return;
    try {
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === 'suspended') audioCtx.resume();
    } catch {}
  }
  function beep(freq, dur, vol = 0.16, delay = 0) {
    if (!soundOn) return;
    try {
      primeAudio();
      const t = audioCtx.currentTime + delay;
      const osc = audioCtx.createOscillator();
      const g = audioCtx.createGain();
      osc.type = 'sine';
      osc.frequency.value = freq;
      g.gain.setValueAtTime(0.001, t);
      g.gain.exponentialRampToValueAtTime(vol, t + 0.02);
      g.gain.exponentialRampToValueAtTime(0.001, t + dur);
      osc.connect(g); g.connect(audioCtx.destination);
      osc.start(t); osc.stop(t + dur + 0.03);
    } catch {}
  }
  function finishChime() {
    beep(523.25, 0.35, 0.22, 0.00);
    beep(659.25, 0.35, 0.22, 0.16);
    beep(783.99, 0.55, 0.25, 0.32);
  }
  function fmtTime(s) {
    return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
  }

  let wgLbIndex = -1;
  let wgLbItems = [];
  let wgLbKeyBound = false;

  function syncTimerDom() {
    const dig = document.getElementById('wgTimerDigits');
    const tog = document.getElementById('wgTimerToggle');
    const snd = document.getElementById('wgSoundBtn');
    const txt = fmtTime(timerSec);
    const isWarn = timerHandle !== null && timerSec > 0 && timerSec <= 5;
    const isDone = timerSec === 0;
    if (dig) {
      dig.textContent = txt;
      dig.classList.toggle('warn', isWarn);
      dig.classList.toggle('done', isDone);
    }
    if (tog) tog.textContent = timerHandle ? 'Pause' : 'Start';
    if (snd) snd.textContent = soundOn ? '🔔 On' : '🔕 Off';
    const lbDig = document.getElementById('wgLbDigits');
    const lbTog = document.getElementById('wgLbToggle');
    if (lbDig) {
      lbDig.textContent = txt;
      lbDig.classList.toggle('warn', isWarn);
      lbDig.classList.toggle('done', isDone);
    }
    if (lbTog) lbTog.textContent = timerHandle ? 'Pause' : 'Start';
  }

  function wgStartPreset(sec, label, sub) {
    if (timerHandle) { clearInterval(timerHandle); timerHandle = null; }
    timerSec = sec;
    timerInit = sec;
    const lbl = document.getElementById('wgTimerLabel');
    const sEl = document.getElementById('wgTimerSub');
    if (lbl) lbl.textContent = label;
    if (sEl) sEl.textContent = sub || 'Breathe steady';
    syncTimerDom();
    wgToggleTimer();
  }

  function wgToggleTimer() {
    if (timerHandle) {
      clearInterval(timerHandle);
      timerHandle = null;
      syncTimerDom();
      return;
    }
    if (timerSec <= 0) timerSec = timerInit;
    primeAudio();
    timerHandle = setInterval(() => {
      if (timerSec > 0) {
        timerSec -= 1;
        if (timerSec > 0 && timerSec <= 3) beep(440, 0.12, 0.14);
        syncTimerDom();
      }
      if (timerSec === 0) {
        clearInterval(timerHandle);
        timerHandle = null;
        const sEl = document.getElementById('wgTimerSub');
        if (sEl) sEl.textContent = 'Done! Nice work.';
        syncTimerDom();
        finishChime();
      }
    }, 1000);
    syncTimerDom();
  }

  function wgResetTimer() {
    if (timerHandle) { clearInterval(timerHandle); timerHandle = null; }
    timerSec = timerInit;
    syncTimerDom();
  }

  function wgAddTimer(delta) {
    timerSec += delta;
    timerInit = Math.max(timerInit, timerSec);
    syncTimerDom();
  }

  function wgToggleSound() {
    soundOn = !soundOn;
    syncTimerDom();
    if (soundOn) beep(660, 0.12, 0.12);
  }

  function stopBreath() {
    if (breathHandle) { clearInterval(breathHandle); breathHandle = null; }
  }

  function wgToggleBreath() {
    const btn = document.getElementById('wgBreathBtn');
    const ring = document.getElementById('wgBreathRing');
    if (!btn || !ring) return;
    if (breathHandle) {
      stopBreath();
      btn.textContent = 'Start Pacer';
      ring.style.transform = 'scale(1)';
      ring.innerHTML = '4-4-4-4<br>Box';
      return;
    }
    breathTick = 0;
    btn.textContent = 'Stop Pacer';
    breathHandle = setInterval(() => {
      const rEl = document.getElementById('wgBreathRing');
      if (!rEl) { stopBreath(); return; }
      const sec = (breathTick % 160) / 10;
      if (sec < 4) {
        rEl.style.transform = `scale(${(0.84 + (sec / 4) * 0.42).toFixed(2)})`;
        rEl.innerHTML = `Inhale<br>${Math.ceil(4 - sec)}`;
      } else if (sec < 8) {
        rEl.style.transform = 'scale(1.26)';
        rEl.innerHTML = `Hold<br>${Math.ceil(8 - sec)}`;
      } else if (sec < 12) {
        rEl.style.transform = `scale(${(1.26 - ((sec - 8) / 4) * 0.42).toFixed(2)})`;
        rEl.innerHTML = `Exhale<br>${Math.ceil(12 - sec)}`;
      } else {
        rEl.style.transform = 'scale(0.84)';
        rEl.innerHTML = `Hold<br>${Math.ceil(16 - sec)}`;
      }
      breathTick += 1;
    }, 100);
  }

  function ensureShell() {
    const host = document.getElementById('view-guide');
    if (!host || host.dataset.built) return;
    host.innerHTML = `
      <div class="wg-box">
        <div class="wg-top-row">
          <div>
            <div class="wg-kicker" id="wgWeekRange">Weekly Visual Workout Guide</div>
            <h2 class="wg-heading">Visual Workout Guide</h2>
          </div>
          <div class="wg-nav-btns">
            <button class="wg-btn" id="wgPrevBtn">← Prev Week</button>
            <button class="wg-btn wg-btn-primary" id="wgTodayBtn">Today</button>
            <button class="wg-btn" id="wgNextBtn">Next Week →</button>
            <button class="wg-btn" id="wgCalBtn">Calendar View</button>
            <button class="wg-btn wg-btn-go-bar" id="wgGoBtn" title="Launch TV Mode and run the entire workout hands-free">&#9654; GO</button>
            <button class="wg-btn wg-btn-tv" id="wgTvBtn" title="Big Screen / TV Mode for across-the-room workouts">&#128250; TV Mode</button>
          </div>
        </div>
        <div class="wg-week-strip" id="wgWeekStrip"></div>
      </div>

      <div class="wg-timer-bar">
        <div class="wg-timer-left">
          <div id="wgTimerDigits" class="wg-timer-digits">00:45</div>
          <div>
            <div id="wgTimerLabel" class="wg-timer-label">Ready — tap any exercise timer below</div>
            <div id="wgTimerSub" class="wg-timer-sub">3-2-1 beeps + chime when finished</div>
          </div>
        </div>
        <div class="wg-btn-group">
          <button class="wg-btn wg-btn-primary" id="wgTimerToggle">Start</button>
          <button class="wg-btn" id="wgTimerPlus">+15s</button>
          <button class="wg-btn" id="wgTimerReset">Reset</button>
          <button class="wg-btn" id="wgSoundBtn">🔔 On</button>
        </div>
      </div>

      <div class="wg-box wg-day-banner" id="wgDayBanner"></div>
      <div id="wgGroupBanners"></div>
      <div class="wg-grid" id="wgCardsGrid"></div>

      <div class="wg-box wg-safety">
        <div class="wg-safety-main">EXHALE ON EVERY PUSH, STAND &amp; PRESS — NEVER HOLD YOUR BREATH</div>
        <div class="wg-safety-sub">HYDRATE • PICK UP &amp; SET DOWN BELLS WITH A FLAT SPINE • STAND UP SLOWLY FROM THE MAT</div>
      </div>
    `;
    document.getElementById('wgPrevBtn').addEventListener('click', () => wgWeekData && window.renderVisualGuide(wgWeekData.prev_week));
    document.getElementById('wgTodayBtn').addEventListener('click', () => { wgSelectedDate = null; window.renderVisualGuide(null); });
    document.getElementById('wgNextBtn').addEventListener('click', () => wgWeekData && window.renderVisualGuide(wgWeekData.next_week));
    document.getElementById('wgCalBtn').addEventListener('click', () => { if (typeof switchNav === 'function') switchNav('workout'); });
    document.getElementById('wgGoBtn').addEventListener('click', () => { openTvMode(0); setTimeout(() => { if (typeof window.tvStartGuidedNow === 'function') window.tvStartGuidedNow(); }, 250); });
    document.getElementById('wgTvBtn').addEventListener('click', () => openTvMode(0));
    document.getElementById('wgTimerToggle').addEventListener('click', wgToggleTimer);
    document.getElementById('wgTimerPlus').addEventListener('click', () => wgAddTimer(15));
    document.getElementById('wgTimerReset').addEventListener('click', wgResetTimer);
    document.getElementById('wgSoundBtn').addEventListener('click', wgToggleSound);
    host.dataset.built = '1';
    syncTimerDom();
  }

  async function logCardToLifeline(dateStr, rawActivity, durationMin, plannedId, editFirst) {
    if (typeof logWorkoutSegment !== 'function' || typeof currentPerson === 'undefined' || !currentPerson) return;
    let act = rawActivity;
    if (editFirst) {
      const updated = window.prompt('Log what you actually hit (edit sets/reps so next week scales from it):', rawActivity);
      if (updated === null) return;
      act = updated.trim() || rawActivity;
    }
    const ok = await logWorkoutSegment(currentPerson, dateStr, act, durationMin || 5);
    if (!ok) return;
    if (plannedId) {
      try {
        await api(`/api/planned-exercise?person=${encodeURIComponent(currentPerson)}&id=${plannedId}`, { method: 'DELETE' });
      } catch {}
    }
    if (typeof toast === 'function') toast(`Logged ${act}`);
    if (typeof diaryDate !== 'undefined' && diaryDate && diaryDate.value === dateStr && typeof refreshToday === 'function') {
      refreshToday();
    }
    await window.renderVisualGuide(wgWeekData ? wgWeekData.week_start : null);
  }

  const WG_IMG_VER = '20261231-warmup1';
  const wgImgUrl = slug => `/exercises/${wgEsc(slug || 'warmup')}.webp?v=${WG_IMG_VER}`;

  function renderView() {
    if (!wgWeekData) return;
    const first = wgWeekData.days[0];
    const last = wgWeekData.days[6];
    document.getElementById('wgWeekRange').textContent =
      `${first.month_short} ${first.day_num} – ${last.month_short} ${last.day_num} • Synced with Lifeline`;

    // 7-day strip
    const strip = document.getElementById('wgWeekStrip');
    strip.innerHTML = wgWeekData.days.map(d => {
      const active = d.date === wgSelectedDate;
      const st = getDayState(d.date);
      const checked = d.cards.filter(c => c.logged || st[`card_${c.num}`]).length;
      const allDone = d.card_count > 0 && checked >= d.card_count;
      const badge = d.is_today
        ? `<span class="wg-today-pill">Today</span>`
        : ((d.source === 'logged' || allDone) ? `<span class="wg-logged-tick">✓</span>` : '');
      return `
        <button class="wg-day-tab ${active ? 'active' : ''}" data-wg-day="${d.date}">
          <div class="wg-day-head"><span>${d.weekday_short} ${d.day_num}</span>${badge}</div>
          <div class="wg-day-short">${wgEsc(d.short)}</div>
          <div class="wg-day-meta"><span>~${d.total_min} min</span><span>${checked}/${d.card_count}</span></div>
        </button>`;
    }).join('');
    strip.querySelectorAll('[data-wg-day]').forEach(btn => {
      btn.addEventListener('click', () => {
        stopBreath();
        wgSelectedDate = btn.dataset.wgDay;
        renderView();
      });
    });

    const day = wgWeekData.days.find(d => d.date === wgSelectedDate) || wgWeekData.days[0];
    const st = getDayState(day.date);
    const doneCount = day.cards.filter(c => c.logged || st[`card_${c.num}`]).length;
    const pct = day.card_count ? Math.round((doneCount / day.card_count) * 100) : 0;

    let srcLabel = 'Planned in Lifeline';
    let srcCls = 'wg-src-planned';
    if (day.source === 'logged') { srcLabel = 'Logged in Lifeline'; srcCls = 'wg-src-logged'; }
    else if (day.source === 'mixed') { srcLabel = 'In Progress • Lifeline'; srcCls = 'wg-src-planned'; }
    else if (day.source === 'split') { srcLabel = 'Standard Weekly Split'; srcCls = 'wg-src-split'; }

    document.getElementById('wgDayBanner').innerHTML = `
      <div>
        <span class="wg-source-pill ${srcCls}">${srcLabel}</span>
        <h3 class="wg-day-title">${day.weekday_name}, ${day.month_short} ${day.day_num} — ${wgEsc(day.theme)}</h3>
        <div class="wg-day-sub">~${day.total_min} min total • ${wgEsc(day.equipment)}</div>
      </div>
      <div class="wg-prog-wrap">
        <div>
          <div style="font-size:0.78rem; color:var(--muted); font-weight:700;">Checked</div>
          <div class="wg-prog-num">${doneCount} / ${day.card_count}</div>
        </div>
        <div class="wg-prog-track"><div class="wg-prog-fill" style="width:${pct}%"></div></div>
        <button class="wg-btn wg-btn-sm" id="wgResetChecks">Reset</button>
      </div>
    `;
    document.getElementById('wgResetChecks').addEventListener('click', () => {
      setDayState(day.date, {});
      renderView();
    });

    // Multi-pose group log banner (Yoga 9-pose / 12-stretch)
    const grpHost = document.getElementById('wgGroupBanners');
    const groups = day.group_actions || [];
    grpHost.innerHTML = groups.map((g, idx) => `
      <div class="wg-group-banner">
        <div>
          <strong>${wgEsc(g.label)}</strong>
          <div style="font-size:0.86rem; color:var(--muted);">Tap through the poses below, then log the whole session in Lifeline with one tap.</div>
        </div>
        ${g.logged
          ? `<span class="wg-badge wg-badge-logged" style="margin:0; font-size:0.9rem;">✓ Logged in Lifeline</span>`
          : `<button class="wg-btn wg-btn-ok" data-wg-grp-log="${idx}">✓ Log Full Session in Lifeline</button>`}
      </div>
    `).join('');
    grpHost.querySelectorAll('[data-wg-grp-log]').forEach(btn => {
      btn.addEventListener('click', () => {
        const g = groups[parseInt(btn.dataset.wgGrpLog, 10)];
        if (g) logCardToLifeline(day.date, g.raw_activity, g.duration_min, g.planned_id, false);
      });
    });

    // Render exercise cards + build ordered full-screen playlist
    const dayIdx = new Date(day.date + 'T12:00:00').getDay();
    const stoicText = STOIC_PROMPTS[(dayIdx + wgStoicOffset) % STOIC_PROMPTS.length];
    wgLbItems = [];

    const grid = document.getElementById('wgCardsGrid');
    grid.innerHTML = day.cards.map((c, cIdx) => {
      const isDone = Boolean(c.logged || st[`card_${c.num}`]);
      const svg = SVGS[c.icon] || SVGS.warmup;
      const badgeCls = c.badge_tone === 'calm' ? 'wg-badge-calm' : 'wg-badge-work';
      const loggedBadge = c.logged ? `<span class="wg-badge wg-badge-logged">✓ Logged</span>` : '';

      const actionBtns = c.logged
        ? `<span class="wg-badge wg-badge-logged" style="margin:0;">✓ Logged</span>`
        : (c.group_member
            ? `<button class="wg-btn wg-btn-sm ${isDone ? 'wg-btn-ok' : ''}" data-wg-check="${c.num}">${isDone ? '✓ Done' : 'Done'}</button>`
            : `<div class="wg-btn-group">
                 <button class="wg-btn wg-btn-sm" data-wg-edit="${cIdx}" title="Edit actual sets/reps & log">✎</button>
                 <button class="wg-btn wg-btn-sm wg-btn-ok" data-wg-log="${cIdx}">✓ Log</button>
               </div>`);

      const pacerHtml = c.is_meditation ? `
        <div class="wg-pacer">
          <div class="wg-pacer-stage"><div id="wgBreathRing" class="wg-pacer-ring">4-4-4-4<br>Box</div></div>
          <button id="wgBreathBtn" class="wg-btn wg-btn-sm">Start Pacer</button>
        </div>` : '';

      const chipsHtml = (c.chips && c.chips.length)
        ? `<div class="wg-chips">${c.chips.map(ch => `<span class="wg-chip">${wgEsc(ch)}</span>`).join('')}</div>`
        : '';

      const stoicHtml = c.is_meditation ? `
        <div class="wg-stoic">
          <span><strong>Stoic intention:</strong> ${wgEsc(stoicText)}</span>
          <button class="wg-btn wg-btn-sm" id="wgNextStoic" style="flex-shrink:0;">Next</button>
        </div>` : '';

      const setsHtml = (c.sets && c.sets.length)
        ? `<div class="wg-btn-group">${c.sets.map((sLbl, sIdx) => {
            const sDone = Boolean(c.logged || st[`set_${c.num}_${sIdx}`]);
            return `<button class="wg-btn wg-btn-sm ${sDone ? 'wg-btn-ok' : ''}" data-wg-set="${c.num}:${sIdx}:${c.sets.length}">${sDone ? '✓ ' : ''}${wgEsc(sLbl)}</button>`;
          }).join('')}</div>`
        : '<div></div>';

      const timersHtml = (c.timers && c.timers.length)
        ? `<div class="wg-btn-group">${c.timers.map((t, tIdx) => `
            <button class="wg-btn wg-btn-sm ${t.primary ? 'wg-btn-primary' : ''}" data-wg-timer="${cIdx}:${tIdx}">
              ⏱ ${wgEsc(t.label)}
            </button>`).join('')}</div>`
        : '';

      const hasSubsteps = Array.isArray(c.substeps) && c.substeps.length > 0;
      let subDoneCount = 0;
      let substepsHtml = '';
      if (hasSubsteps) {
        const subCards = c.substeps.map((sub, subIdx) => {
          const checks = (sub.checks && sub.checks.length) ? sub.checks : ['Done'];
          const allSubDone = c.logged || checks.every((_, bIdx) => Boolean(st[`sub_${c.num}_${subIdx}_${bIdx}`]));
          if (allSubDone) subDoneCount += 1;
          const lbIdx = wgLbItems.length;
          wgLbItems.push({
            kind: 'sub',
            cIdx,
            cardNum: c.num,
            subIdx,
            groupTitle: c.title,
            title: sub.title,
            badge: sub.hold,
            badgeTone: 'calm',
            icon: sub.icon || 'warmup',
            cues: sub.cues || [],
            checks,
            timers: sub.timers || [],
            logged: Boolean(c.logged),
            isLastSub: subIdx === c.substeps.length - 1,
            rawActivity: c.raw_activity,
            durationMin: c.duration_min,
            plannedId: c.planned_id,
            date: day.date,
          });
          const subChecksHtml = checks.map((lbl, bIdx) => {
            const bDone = Boolean(c.logged || st[`sub_${c.num}_${subIdx}_${bIdx}`]);
            return `<button class="wg-btn wg-btn-sm ${bDone ? 'wg-btn-ok' : ''}" data-wg-subcheck="${c.num}:${subIdx}:${bIdx}:${checks.length}:${c.substeps.length}">${bDone ? '✓ ' : ''}${wgEsc(lbl)}</button>`;
          }).join('');
          const subTimersHtml = (sub.timers || []).map((t, tIdx) => `
            <button class="wg-btn wg-btn-sm wg-btn-primary" data-wg-subtimer="${cIdx}:${subIdx}:${tIdx}">
              ⏱ ${wgEsc(t.label)}
            </button>`).join('');
          return `
            <div class="wg-subcard ${allSubDone ? 'is-done' : ''}">
              <div class="wg-subcard-top">
                <div class="wg-subcard-head">
                  <h5 class="wg-subcard-title">${subIdx + 1}. ${wgEsc(sub.title)}</h5>
                  <span class="wg-badge wg-badge-calm wg-sub-badge">${wgEsc(sub.hold)}</span>
                </div>
                <div class="wg-subart wg-zoomable" data-wg-open-lb="${lbIdx}" title="Click for full-screen view (← → arrows to step through)">
                  <img class="wg-subart-img" src="${wgImgUrl(sub.icon)}" alt="${wgEsc(sub.title)}">
                  <span class="wg-zoom-hint" aria-hidden="true">⤢</span>
                </div>
                <ul class="wg-subcues">${(sub.cues || []).map(x => `<li>${wgEsc(x)}</li>`).join('')}</ul>
              </div>
              <div class="wg-subfoot">
                <div class="wg-btn-group">${subChecksHtml}</div>
                <div class="wg-btn-group">${subTimersHtml}</div>
              </div>
            </div>`;
        }).join('');
        substepsHtml = `
          ${c.subtitle ? `<p class="wg-subtitle">${wgEsc(c.subtitle)}</p>` : ''}
          <div class="wg-substeps-grid">${subCards}</div>`;
      }

      const subProgHtml = hasSubsteps
        ? `<div class="wg-subprog"><strong>${subDoneCount} / ${c.substeps.length}</strong> stretches completed${subDoneCount === c.substeps.length && !c.logged ? ' — ready to Log!' : ''}</div>`
        : setsHtml;

      let cardLbIdx = -1;
      if (!hasSubsteps) {
        cardLbIdx = wgLbItems.length;
        wgLbItems.push({
          kind: 'card',
          cIdx,
          cardNum: c.num,
          groupTitle: day.theme,
          title: c.title,
          badge: c.badge,
          badgeTone: c.badge_tone || 'work',
          icon: c.icon || 'warmup',
          cues: c.cues || [],
          sets: c.sets || [],
          timers: c.timers || [],
          logged: Boolean(c.logged),
          groupMember: Boolean(c.group_member),
          rawActivity: c.raw_activity,
          durationMin: c.duration_min,
          plannedId: c.planned_id,
          isMeditation: Boolean(c.is_meditation),
          stoicText,
          date: day.date,
        });
      }

      const imgHtml = `<img class="wg-art-img" src="${wgImgUrl(c.icon)}" alt="${wgEsc(c.title)}">`;
      const artContent = c.is_meditation
        ? `<div class="wg-art-img-frame wg-zoomable" data-wg-open-lb="${cardLbIdx}" title="Click for full-screen view (← → arrows to step through)">${imgHtml}<span class="wg-zoom-hint" aria-hidden="true">⤢</span></div>${pacerHtml}`
        : `${imgHtml}<span class="wg-zoom-hint" aria-hidden="true">⤢</span>`;

      return `
        <article class="wg-card ${c.full_width || hasSubsteps ? 'wg-card-wide' : ''} ${isDone ? 'is-done' : ''}">
          <div style="display:flex; flex-direction:column; gap:12px;">
            <div class="wg-card-head">
              <div>
                <h4 class="wg-card-title">${c.num}. ${wgEsc(c.title)}</h4>
                <div><span class="wg-badge ${badgeCls}">${wgEsc(c.badge)}</span>${loggedBadge}</div>
              </div>
              ${actionBtns}
            </div>
            ${hasSubsteps
              ? substepsHtml
              : `<div class="wg-art ${c.is_meditation ? 'wg-art-meditation' : 'wg-zoomable'}" ${c.is_meditation ? '' : `data-wg-open-lb="${cardLbIdx}" title="Click for full-screen view (← → arrows to step through)"`}>${artContent}</div>
                 <ul class="wg-cues">${(c.cues || []).map(x => `<li>${wgEsc(x)}</li>`).join('')}</ul>`}
            ${chipsHtml}
            ${stoicHtml}
          </div>
          <div class="wg-card-foot">
            ${subProgHtml}
            ${timersHtml}
          </div>
        </article>`;
    }).join('');

    // Auto-retry any exercise illustration if a transient TLS/network hiccup drops it
    grid.querySelectorAll('img').forEach(img => {
      img.addEventListener('error', () => {
        const tries = parseInt(img.dataset.retry || '0', 10);
        if (tries >= 2) return;
        img.dataset.retry = String(tries + 1);
        const base = img.getAttribute('src').split('?')[0];
        setTimeout(() => { img.src = `${base}?r=${tries + 1}`; }, 500 * (tries + 1));
      });
    });

    // Bind card handlers
    grid.querySelectorAll('[data-wg-check]').forEach(btn => {
      btn.addEventListener('click', () => {
        const num = parseInt(btn.dataset.wgCheck, 10);
        const cur = getDayState(day.date);
        cur[`card_${num}`] = !cur[`card_${num}`];
        setDayState(day.date, cur);
        renderView();
      });
    });

    grid.querySelectorAll('[data-wg-set]').forEach(btn => {
      btn.addEventListener('click', () => {
        const [num, sIdx, total] = btn.dataset.wgSet.split(':').map(Number);
        const cur = getDayState(day.date);
        const k = `set_${num}_${sIdx}`;
        cur[k] = !cur[k];
        let all = true;
        for (let i = 0; i < total; i++) if (!cur[`set_${num}_${i}`]) all = false;
        if (all) cur[`card_${num}`] = true;
        setDayState(day.date, cur);
        renderView();
      });
    });

    grid.querySelectorAll('[data-wg-subcheck]').forEach(btn => {
      btn.addEventListener('click', () => {
        const [num, subIdx, bIdx, btnTotal, subTotal] = btn.dataset.wgSubcheck.split(':').map(Number);
        const cur = getDayState(day.date);
        const k = `sub_${num}_${subIdx}_${bIdx}`;
        cur[k] = !cur[k];
        const card = day.cards.find(x => x.num === num);
        if (card && Array.isArray(card.substeps)) {
          const allDone = card.substeps.every((sub, sI) => {
            const cnt = (sub.checks && sub.checks.length) ? sub.checks.length : 1;
            for (let j = 0; j < cnt; j++) {
              if (!cur[`sub_${num}_${sI}_${j}`]) return false;
            }
            return true;
          });
          cur[`card_${num}`] = allDone;
        }
        setDayState(day.date, cur);
        renderView();
      });
    });

    grid.querySelectorAll('[data-wg-subtimer]').forEach(btn => {
      btn.addEventListener('click', () => {
        const [cIdx, subIdx, tIdx] = btn.dataset.wgSubtimer.split(':').map(Number);
        const card = day.cards[cIdx];
        const sub = card && card.substeps && card.substeps[subIdx];
        const t = sub && sub.timers && sub.timers[tIdx];
        if (t) wgStartPreset(t.sec, `${sub.title} — ${t.label}`, t.sub || '');
      });
    });

    grid.querySelectorAll('[data-wg-timer]').forEach(btn => {
      btn.addEventListener('click', () => {
        const [cIdx, tIdx] = btn.dataset.wgTimer.split(':').map(Number);
        const card = day.cards[cIdx];
        const t = card && card.timers && card.timers[tIdx];
        if (t) wgStartPreset(t.sec, `${card.title} — ${t.label}`, t.sub || '');
      });
    });

    grid.querySelectorAll('[data-wg-log]').forEach(btn => {
      btn.addEventListener('click', () => {
        const card = day.cards[parseInt(btn.dataset.wgLog, 10)];
        if (card) logCardToLifeline(day.date, card.raw_activity, card.duration_min, card.planned_id, false);
      });
    });

    grid.querySelectorAll('[data-wg-edit]').forEach(btn => {
      btn.addEventListener('click', () => {
        const card = day.cards[parseInt(btn.dataset.wgEdit, 10)];
        if (card) logCardToLifeline(day.date, card.raw_activity, card.duration_min, card.planned_id, true);
      });
    });

    grid.querySelectorAll('[data-wg-open-lb]').forEach(el => {
      el.addEventListener('click', (e) => {
        if (e.target && e.target.closest('button')) return;
        const idx = parseInt(el.dataset.wgOpenLb, 10);
        if (!Number.isNaN(idx)) openLightbox(idx);
      });
    });

    const breathBtn = document.getElementById('wgBreathBtn');
    if (breathBtn) breathBtn.addEventListener('click', wgToggleBreath);

    const stoicBtn = document.getElementById('wgNextStoic');
    if (stoicBtn) stoicBtn.addEventListener('click', () => {
      wgStoicOffset = (wgStoicOffset + 1) % STOIC_PROMPTS.length;
      renderView();
    });

    if (wgLbIndex >= 0) renderLightbox();
  }

  function ensureLightbox() {
    let el = document.getElementById('wgLightbox');
    if (!el) {
      el = document.createElement('div');
      el.id = 'wgLightbox';
      el.className = 'wg-lb hidden';
      el.setAttribute('role', 'dialog');
      el.setAttribute('aria-modal', 'true');
      el.innerHTML = `<div class="wg-lb-panel" id="wgLbPanel"></div>`;
      el.addEventListener('click', (e) => {
        if (e.target === el) closeLightbox();
      });
      document.body.appendChild(el);
    }
    if (!wgLbKeyBound) {
      wgLbKeyBound = true;
      document.addEventListener('keydown', (e) => {
        if (wgLbIndex < 0) return;
        const tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : '';
        if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
        if (e.key === 'Escape') {
          e.preventDefault();
          closeLightbox();
        } else if (e.key === 'ArrowRight') {
          e.preventDefault();
          stepLightbox(1);
        } else if (e.key === 'ArrowLeft') {
          e.preventDefault();
          stepLightbox(-1);
        } else if (e.key === ' ') {
          e.preventDefault();
          wgToggleTimer();
        }
      });
    }
    return el;
  }

  function openLightbox(idx) {
    if (!wgLbItems.length) return;
    ensureLightbox();
    wgLbIndex = Math.max(0, Math.min(idx, wgLbItems.length - 1));
    document.getElementById('wgLightbox').classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    renderLightbox();
  }

  function closeLightbox() {
    wgLbIndex = -1;
    const el = document.getElementById('wgLightbox');
    if (el) el.classList.add('hidden');
    document.body.style.overflow = '';
  }

  function stepLightbox(delta) {
    if (wgLbIndex < 0 || !wgLbItems.length) return;
    const next = wgLbIndex + delta;
    if (next < 0 || next >= wgLbItems.length) return;
    wgLbIndex = next;
    renderLightbox();
  }

  function renderLightbox() {
    const panel = document.getElementById('wgLbPanel');
    if (!panel || wgLbIndex < 0 || !wgLbItems.length) return;
    if (wgLbIndex >= wgLbItems.length) wgLbIndex = wgLbItems.length - 1;
    const item = wgLbItems[wgLbIndex];
    const st = getDayState(item.date);
    const badgeCls = item.badgeTone === 'calm' ? 'wg-badge-calm' : 'wg-badge-work';
    const hasPrev = wgLbIndex > 0;
    const hasNext = wgLbIndex < wgLbItems.length - 1;

    let checksHtml = '';
    if (item.kind === 'sub') {
      checksHtml = item.checks.map((lbl, bIdx) => {
        const bDone = Boolean(item.logged || st[`sub_${item.cardNum}_${item.subIdx}_${bIdx}`]);
        return `<button class="wg-btn ${bDone ? 'wg-btn-ok' : ''}" data-lb-subcheck="${bIdx}">${bDone ? '✓ ' : ''}${wgEsc(lbl)}</button>`;
      }).join('');
    } else if (item.sets && item.sets.length) {
      checksHtml = item.sets.map((sLbl, sIdx) => {
        const sDone = Boolean(item.logged || st[`set_${item.cardNum}_${sIdx}`]);
        return `<button class="wg-btn ${sDone ? 'wg-btn-ok' : ''}" data-lb-set="${sIdx}">${sDone ? '✓ ' : ''}${wgEsc(sLbl)}</button>`;
      }).join('');
    } else if (item.groupMember) {
      const cDone = Boolean(item.logged || st[`card_${item.cardNum}`]);
      checksHtml = `<button class="wg-btn ${cDone ? 'wg-btn-ok' : ''}" data-lb-cardcheck="1">${cDone ? '✓ Done' : 'Done'}</button>`;
    }

    const logBtnHtml = (item.kind === 'card' && !item.groupMember)
      ? (item.logged
          ? `<span class="wg-badge wg-badge-logged" style="margin:0; font-size:0.95rem;">✓ Logged</span>`
          : `<button class="wg-btn wg-btn-ok" id="wgLbLogBtn">✓ Log Exercise</button>`)
      : (item.logged ? `<span class="wg-badge wg-badge-logged" style="margin:0; font-size:0.95rem;">✓ Logged</span>` : '');

    const presetsHtml = (item.timers || []).map((t, tIdx) => `
      <button class="wg-btn wg-btn-primary" data-lb-timer="${tIdx}">⏱ ${wgEsc(t.label)}</button>
    `).join('');

    const stoicBlock = item.isMeditation && item.stoicText
      ? `<div class="wg-lb-stoic"><strong>Stoic intention:</strong> ${wgEsc(item.stoicText)}</div>`
      : '';

    panel.innerHTML = `
      <div class="wg-lb-head">
        <div class="wg-lb-head-left">
          <div class="wg-lb-kicker">Step ${wgLbIndex + 1} of ${wgLbItems.length} • ${wgEsc(item.groupTitle)}</div>
          <div class="wg-lb-title-row">
            <h3 class="wg-lb-title">${wgEsc(item.title)}</h3>
            <span class="wg-badge ${badgeCls} wg-lb-badge">${wgEsc(item.badge)}</span>
          </div>
        </div>
        <div class="wg-btn-group">
          ${logBtnHtml}
          <button class="wg-btn" id="wgLbClose" title="Close (Esc)">✕ Close</button>
        </div>
      </div>

      <div class="wg-lb-stage">
        <button class="wg-lb-arrow" id="wgLbPrev" ${hasPrev ? '' : 'disabled'} aria-label="Previous exercise" title="Previous (←)">‹</button>
        <div class="wg-lb-art">
          <img class="wg-lb-img" src="${wgImgUrl(item.icon)}" alt="${wgEsc(item.title)}">
        </div>
        <button class="wg-lb-arrow" id="wgLbNext" ${hasNext ? '' : 'disabled'} aria-label="Next exercise" title="Next (→)">›</button>
      </div>

      <ul class="wg-lb-cues">${(item.cues || []).map(x => `<li>${wgEsc(x)}</li>`).join('')}</ul>
      ${stoicBlock}

      <div class="wg-lb-foot">
        <div class="wg-btn-group">
          ${checksHtml}
          ${presetsHtml}
        </div>
        <div class="wg-lb-timer">
          <div id="wgLbDigits" class="wg-lb-digits">${fmtTime(timerSec)}</div>
          <button class="wg-btn wg-btn-sm wg-btn-primary" id="wgLbToggle">${timerHandle ? 'Pause' : 'Start'}</button>
          <button class="wg-btn wg-btn-sm" id="wgLbPlus">+15s</button>
          <button class="wg-btn wg-btn-sm" id="wgLbReset">Reset</button>
        </div>
      </div>
      <div class="wg-lb-keys">← / → Arrow keys to scroll through workout • Space to Start / Pause timer • Esc to close</div>
    `;

    document.getElementById('wgLbClose').addEventListener('click', closeLightbox);
    document.getElementById('wgLbPrev').addEventListener('click', () => stepLightbox(-1));
    document.getElementById('wgLbNext').addEventListener('click', () => stepLightbox(1));
    document.getElementById('wgLbToggle').addEventListener('click', wgToggleTimer);
    document.getElementById('wgLbPlus').addEventListener('click', () => wgAddTimer(15));
    document.getElementById('wgLbReset').addEventListener('click', wgResetTimer);

    const logBtn = document.getElementById('wgLbLogBtn');
    if (logBtn) {
      logBtn.addEventListener('click', () => {
        logCardToLifeline(item.date, item.rawActivity, item.durationMin, item.plannedId, false);
      });
    }

    panel.querySelectorAll('[data-lb-timer]').forEach(btn => {
      btn.addEventListener('click', () => {
        const t = item.timers[parseInt(btn.dataset.lbTimer, 10)];
        if (t) wgStartPreset(t.sec, `${item.title} — ${t.label}`, t.sub || '');
      });
    });

    panel.querySelectorAll('[data-lb-subcheck]').forEach(btn => {
      btn.addEventListener('click', () => {
        const bIdx = parseInt(btn.dataset.lbSubcheck, 10);
        const cur = getDayState(item.date);
        const k = `sub_${item.cardNum}_${item.subIdx}_${bIdx}`;
        cur[k] = !cur[k];
        const day = wgWeekData && wgWeekData.days.find(d => d.date === item.date);
        const card = day && day.cards.find(x => x.num === item.cardNum);
        if (card && Array.isArray(card.substeps)) {
          cur[`card_${item.cardNum}`] = card.substeps.every((sub, sI) => {
            const cnt = (sub.checks && sub.checks.length) ? sub.checks.length : 1;
            for (let j = 0; j < cnt; j++) if (!cur[`sub_${item.cardNum}_${sI}_${j}`]) return false;
            return true;
          });
        }
        setDayState(item.date, cur);
        renderView();
      });
    });

    panel.querySelectorAll('[data-lb-set]').forEach(btn => {
      btn.addEventListener('click', () => {
        const sIdx = parseInt(btn.dataset.lbSet, 10);
        const cur = getDayState(item.date);
        const k = `set_${item.cardNum}_${sIdx}`;
        cur[k] = !cur[k];
        let all = true;
        for (let i = 0; i < item.sets.length; i++) if (!cur[`set_${item.cardNum}_${i}`]) all = false;
        if (all) cur[`card_${item.cardNum}`] = true;
        setDayState(item.date, cur);
        renderView();
      });
    });

    panel.querySelectorAll('[data-lb-cardcheck]').forEach(btn => {
      btn.addEventListener('click', () => {
        const cur = getDayState(item.date);
        cur[`card_${item.cardNum}`] = !cur[`card_${item.cardNum}`];
        setDayState(item.date, cur);
        renderView();
      });
    });

    syncTimerDom();
  }

  window.renderVisualGuide = async function (startIso) {
    ensureShell();
    if (typeof currentPerson === 'undefined' || !currentPerson) return;
    const todayStr = (typeof localDateStr === 'function') ? localDateStr() : new Date().toISOString().slice(0, 10);
    const qs = new URLSearchParams({ person: currentPerson, client_date: todayStr });
    if (startIso) qs.set('start', startIso);
    try {
      wgWeekData = await api(`/api/workout-guide/week?${qs.toString()}`);
      const todayDay = wgWeekData.days.find(d => d.is_today);
      if (!wgSelectedDate || !wgWeekData.days.some(d => d.date === wgSelectedDate)) {
        wgSelectedDate = todayDay ? todayDay.date : wgWeekData.days[0].date;
      }
      renderView();
    } catch (err) {
      const g = document.getElementById('wgCardsGrid');
      if (g) g.innerHTML = `<div class="wg-box">Could not load visual workout guide.</div>`;
    }
  };

  /* ============================================================
   * BIG SCREEN / TV MODE + FULL HANDS-FREE AUTO-RUN & AUTO-LOG
   * ============================================================ */
  let tvOpen = false;
  let tvIdx = 0;
  let tvVoiceOn = true;
  let tvBoxHandle = null;
  let tvBoxTick = 0;
  let tvBoxLastPhase = -1;
  let tvBoxCycles = 0;
  let tvTimerHandle = null;
  let tvTimerSec = 45;
  let tvTimerInitial = 45;
  let tvTimerRunning = false;

  let tvGuideQueue = [];
  let tvGuidePos = -1;
  let tvGuideRunning = false;
  let tvGuideHandle = null;
  let tvGuideSecLeft = 0;
  let tvGuidePhaseDur = 0;
  let tvGuideAutoAdvance = true;
  let tvGuideEverStarted = false;
  let tvTransitionHandle = null;
  let tvMicOn = false;
  let tvRec = null;

  function tvSpeak(text) {
    if (!tvVoiceOn || typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    try {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(String(text));
      u.rate = 0.96;
      u.pitch = 1.0;
      u.volume = 1.0;
      window.speechSynthesis.speak(u);
    } catch (_) {}
  }

  function tvStopBox() {
    if (tvBoxHandle) { clearInterval(tvBoxHandle); tvBoxHandle = null; }
    tvBoxLastPhase = -1;
  }

  function tvStopTimer() {
    if (tvTimerHandle) { clearInterval(tvTimerHandle); tvTimerHandle = null; }
    tvTimerRunning = false;
  }

  function tvStopGuide() {
    if (tvGuideHandle) { clearInterval(tvGuideHandle); tvGuideHandle = null; }
    if (tvTransitionHandle) { clearTimeout(tvTransitionHandle); tvTransitionHandle = null; }
    tvGuideRunning = false;
  }

  function tvFormat(s) {
    const t = Math.max(0, Math.round(s));
    const m = Math.floor(t / 60);
    const r = t % 60;
    return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
  }

  function tvUpdateTimerDom() {
    const d = document.getElementById('wgTvDigits');
    const b = document.getElementById('wgTvTimerToggle');
    if (d && !tvGuideRunning && tvGuidePos < 0) {
      d.textContent = tvFormat(tvTimerSec);
      d.classList.toggle('warn', tvTimerRunning && tvTimerSec > 0 && tvTimerSec <= 5);
      d.classList.toggle('done', !tvTimerRunning && tvTimerSec === 0);
    }
    if (b) b.textContent = tvTimerRunning ? 'Pause' : (tvTimerSec === 0 ? 'Restart' : 'Timer');
  }

  function tvStartPreset(sec) {
    primeAudio();
    tvStopGuide();
    tvGuidePos = -1;
    tvStopTimer();
    tvTimerInitial = Math.max(5, Math.round(sec));
    tvTimerSec = tvTimerInitial;
    tvTimerRunning = true;
    tvUpdateTimerDom();
    tvTimerHandle = setInterval(() => {
      tvTimerSec = Math.max(0, tvTimerSec - 1);
      if (tvTimerSec > 0 && tvTimerSec <= 3) beep(660, 0.1, 0.18);
      tvUpdateTimerDom();
      if (tvTimerSec === 0) {
        tvStopTimer();
        finishChime();
        tvSpeak('Time is up.');
        tvUpdateTimerDom();
      }
    }, 1000);
  }

  function tvToggleTimer() {
    primeAudio();
    tvStopGuide();
    tvGuidePos = -1;
    if (tvTimerRunning) {
      tvStopTimer();
      tvUpdateTimerDom();
      return;
    }
    if (tvTimerSec <= 0) tvTimerSec = tvTimerInitial || 45;
    tvTimerRunning = true;
    tvUpdateTimerDom();
    tvTimerHandle = setInterval(() => {
      tvTimerSec = Math.max(0, tvTimerSec - 1);
      if (tvTimerSec > 0 && tvTimerSec <= 3) beep(660, 0.1, 0.18);
      tvUpdateTimerDom();
      if (tvTimerSec === 0) {
        tvStopTimer();
        finishChime();
        tvSpeak('Time is up.');
        tvUpdateTimerDom();
      }
    }, 1000);
  }

  function tvToggleBox() {
    const btn = document.getElementById('wgTvBoxBtn');
    const phaseEl = document.getElementById('wgTvBoxPhase');
    const countEl = document.getElementById('wgTvBoxCount');
    const sqEl = document.getElementById('wgTvBoxSquare');
    const dotEl = document.getElementById('wgTvBoxDot');
    if (tvBoxHandle) {
      tvStopBox();
      if (btn) btn.textContent = 'Start Box Breathing';
      if (phaseEl) phaseEl.textContent = 'READY';
      if (countEl) countEl.textContent = '4-4-4-4';
      if (sqEl) sqEl.classList.remove('active', 'p0', 'p1', 'p2', 'p3');
      if (dotEl) { dotEl.style.left = '0%'; dotEl.style.top = '0%'; }
      return;
    }
    primeAudio();
    tvBoxTick = 0;
    tvBoxCycles = 0;
    tvBoxLastPhase = -1;
    if (btn) btn.textContent = 'Stop Box Breathing';
    if (sqEl) sqEl.classList.add('active');
    const labels = ['INHALE', 'HOLD', 'EXHALE', 'HOLD'];
    const spoken = ['Inhale', 'Hold', 'Exhale', 'Hold'];
    const runTick = () => {
      const pEl = document.getElementById('wgTvBoxPhase');
      const cEl = document.getElementById('wgTvBoxCount');
      const cyEl = document.getElementById('wgTvBoxCycles');
      const sEl = document.getElementById('wgTvBoxSquare');
      const dEl = document.getElementById('wgTvBoxDot');
      if (!pEl || !tvOpen) { tvStopBox(); return; }
      const cyclePos = (tvBoxTick % 160) / 10;
      const phase = Math.min(3, Math.floor(cyclePos / 4));
      const inPhase = cyclePos - phase * 4;
      const pct = Math.min(1, Math.max(0, inPhase / 4)) * 100;
      const rem = Math.ceil(4 - inPhase);
      if (phase !== tvBoxLastPhase) {
        if (tvBoxLastPhase === 3 && phase === 0) tvBoxCycles += 1;
        tvBoxLastPhase = phase;
        beep(phase === 0 ? 520 : (phase === 2 ? 390 : 450), 0.08, 0.12);
        tvSpeak(spoken[phase]);
        if (sEl) {
          sEl.classList.remove('p0', 'p1', 'p2', 'p3');
          sEl.classList.add('p' + phase);
        }
      }
      pEl.textContent = labels[phase];
      if (cEl) cEl.textContent = String(rem);
      if (cyEl) cyEl.textContent = `Cycle ${tvBoxCycles + 1}`;
      if (dEl) {
        if (phase === 0) { dEl.style.left = `${pct}%`; dEl.style.top = '0%'; }
        else if (phase === 1) { dEl.style.left = '100%'; dEl.style.top = `${pct}%`; }
        else if (phase === 2) { dEl.style.left = `${100 - pct}%`; dEl.style.top = '100%'; }
        else { dEl.style.left = '0%'; dEl.style.top = `${100 - pct}%`; }
      }
      tvBoxTick += 1;
    };
    runTick();
    tvBoxHandle = setInterval(runTick, 100);
  }

  function tvBuildExerciseQueue(item) {
    const raw = (item.rawActivity || item.title || '').toLowerCase();
    const badge = (item.badge || '').toLowerCase();
    const q = [];

    // 1. Post-workout Box Breathing
    if (item.isMeditation) {
      q.push({
        kind: 'box',
        label: 'BOX BREATHING (4-4-4-4)',
        say: 'Starting box breathing. Inhale 4, hold 4, exhale 4, hold 4.',
        sec: Math.max(60, Math.round((item.durationMin || 8) * 60)),
      });
      return q;
    }

    // 2. Substep items (Warm-Up 7 joints, Cooldown 8 stretches, Yoga 9 poses)
    if (item.kind === 'sub') {
      const checks = (item.checks && item.checks.length) ? item.checks : ['Done'];
      const perSec = (item.timers && item.timers[0] && item.timers[0].sec) ? Math.max(5, Math.round(item.timers[0].sec)) : 20;
      q.push({
        kind: 'prep',
        label: `GET READY • ${item.title.toUpperCase()}`,
        say: `${item.title}. Ready?`,
        sec: 4,
      });
      checks.forEach((chk, idx) => {
        if (idx > 0) {
          q.push({ kind: 'prep', label: `SWITCH • ${chk.toUpperCase()}`, say: `Switch to ${chk}.`, sec: 4 });
        }
        q.push({
          kind: 'work',
          label: `${item.title.toUpperCase()} • ${chk.toUpperCase()}`,
          say: checks.length > 1 ? `${chk}. Go!` : 'Begin!',
          sec: perSec,
          subCheckIdx: idx,
        });
      });
      return q;
    }

    // 2b. Grouped pose cards (e.g. 9-pose Yoga where each card has groupMember: true and durationMin is the FULL 18m group)
    if (item.groupMember && item.timers && item.timers.length && item.timers[0].sec) {
      const holdSec = Math.max(10, Math.round(item.timers[0].sec));
      const isSided = /\/\s*side|per side/i.test(badge) || /\/\s*side/i.test(item.timers[0].label || '');
      const multM = badge.match(/[x×]\s*(\d+)/i);
      const repsCount = multM ? Math.max(1, parseInt(multM[1], 10)) : 1;
      for (let r = 1; r <= repsCount; r++) {
        q.push({
          kind: 'prep',
          label: repsCount > 1 ? `GET READY • HOLD ${r} OF ${repsCount}` : `GET READY • ${item.title.toUpperCase()}`,
          say: r === 1 ? `${item.title}. Ready?` : `Round ${r}. Ready?`,
          sec: 4,
        });
        if (isSided) {
          q.push({ kind: 'work', label: `${item.title.toUpperCase()} • LEFT SIDE`, say: 'Left side. Begin.', sec: holdSec });
          q.push({ kind: 'prep', label: 'SWITCH SIDES', say: 'Switch sides.', sec: 5 });
          q.push({ kind: 'work', label: `${item.title.toUpperCase()} • RIGHT SIDE`, say: 'Right side. Begin.', sec: holdSec });
        } else {
          q.push({ kind: 'work', label: `${item.title.toUpperCase()}${repsCount > 1 ? ` (${r}/${repsCount})` : ''}`, say: 'Begin.', sec: holdSec });
        }
        if (r < repsCount) {
          q.push({ kind: 'rest', label: 'SHORT REST', say: 'Relax for 15 seconds.', sec: 15 });
        }
      }
      return q;
    }

    // 3. Regular exercise cards
    const nSets = (item.sets && item.sets.length) ? item.sets.length : 1;
    const isSided = /\/\s*side|\/\s*arm|per side|per arm/.test(raw) || /\/\s*side|\/\s*arm/.test(badge);

    let restSec = 60;
    const rm = badge.match(/(\d+)\s*s\s*rest/);
    if (rm) restSec = parseInt(rm[1], 10);
    else if (item.timers) {
      const rt = item.timers.find(t => /rest/i.test(t.label));
      if (rt && rt.sec) restSec = rt.sec;
    }

    const holdMatch = raw.match(/(\d+)\s*s(?:ec|\b)/) || badge.match(/×\s*(\d+)\s*s/);
    const repMatch = raw.match(/[x×]\s*(\d+)/i) || badge.match(/×\s*(\d+)/i);

    if (nSets > 1 && holdMatch) {
      const holdSec = Math.max(10, parseInt(holdMatch[1], 10));
      for (let s = 1; s <= nSets; s++) {
        q.push({
          kind: 'prep',
          label: `GET READY • SET ${s} OF ${nSets}`,
          say: s === 1 ? `${item.title}. ${nSets} sets. Get ready!` : `Get ready for set ${s}.`,
          sec: 5,
          setIdx: s - 1,
        });
        if (isSided) {
          q.push({ kind: 'work', label: `SET ${s}/${nSets} • LEFT SIDE`, say: `Set ${s}, left side. Go!`, sec: holdSec, setIdx: s - 1 });
          q.push({ kind: 'prep', label: 'SWITCH SIDES', say: 'Switch sides.', sec: 5, setIdx: s - 1 });
          q.push({ kind: 'work', label: `SET ${s}/${nSets} • RIGHT SIDE`, say: 'Right side. Go!', sec: holdSec, setIdx: s - 1, completeSet: true });
        } else {
          q.push({ kind: 'work', label: `SET ${s}/${nSets} • HOLD`, say: `Set ${s}. Go!`, sec: holdSec, setIdx: s - 1, completeSet: true });
        }
        if (s < nSets) {
          q.push({ kind: 'rest', label: `REST • NEXT: SET ${s + 1}`, say: `Rest for ${restSec} seconds.`, sec: restSec });
        }
      }
      return q;
    }

    if (nSets > 1 && repMatch) {
      const reps = Math.max(1, parseInt(repMatch[1], 10));
      const workSec = Math.min(75, Math.max(20, reps * 3));
      for (let s = 1; s <= nSets; s++) {
        q.push({
          kind: 'prep',
          label: `GET READY • SET ${s} OF ${nSets}`,
          say: s === 1 ? `${item.title}. ${nSets} sets of ${reps}. Get ready!` : `Get ready for set ${s}.`,
          sec: 5,
          setIdx: s - 1,
        });
        if (isSided) {
          q.push({ kind: 'work', label: `SET ${s}/${nSets} • LEFT (${reps} REPS)`, say: `Left side, ${reps} reps. Go!`, sec: workSec, setIdx: s - 1 });
          q.push({ kind: 'prep', label: 'SWITCH SIDES', say: 'Switch sides.', sec: 5, setIdx: s - 1 });
          q.push({ kind: 'work', label: `SET ${s}/${nSets} • RIGHT (${reps} REPS)`, say: `Right side, ${reps} reps. Go!`, sec: workSec, setIdx: s - 1, completeSet: true });
        } else {
          q.push({ kind: 'work', label: `SET ${s}/${nSets} • ${reps} REPS`, say: `Set ${s}, ${reps} reps. Go!`, sec: workSec, setIdx: s - 1, completeSet: true });
        }
        if (s < nSets) {
          q.push({ kind: 'rest', label: `REST • NEXT: SET ${s + 1}`, say: `Set ${s} done. Rest for ${restSec} seconds.`, sec: restSec });
        }
      }
      return q;
    }

    // Single timed block (PSVR2 cardio, treadmill, etc.)
    const blockSec = Math.max(30, Math.round((item.durationMin || 5) * 60));
    q.push({ kind: 'prep', label: 'GET READY', say: `${item.title}. Starting in 5 seconds.`, sec: 5 });
    q.push({ kind: 'work', label: item.title.toUpperCase(), say: 'Begin!', sec: blockSec });
    return q;
  }

  function tvGuideUpdateDom() {
    const banner = document.getElementById('wgTvPhaseBanner');
    const digits = document.getElementById('wgTvDigits');
    const nextEl = document.getElementById('wgTvUpNext');
    const btn = document.getElementById('wgTvGuideBtn');
    const bar = document.getElementById('wgTvPhaseBar');
    const step = tvGuideQueue[tvGuidePos];
    if (!step) {
      if (banner) { banner.textContent = 'HIT GO TO RUN HANDS-FREE'; banner.className = 'wg-tv-phase-banner'; }
      if (nextEl) {
        const nxtItem = wgLbItems[tvIdx + 1];
        nextEl.textContent = nxtItem ? `Next exercise: ${nxtItem.title}` : 'Final step of today\'s workout';
      }
      if (btn) btn.textContent = '▶ GO';
      if (bar) bar.style.width = '0%';
      return;
    }
    if (banner) {
      banner.textContent = step.label;
      banner.className = `wg-tv-phase-banner kind-${step.kind}`;
    }
    if (digits) {
      digits.textContent = tvFormat(tvGuideSecLeft);
      digits.classList.toggle('warn', tvGuideRunning && tvGuideSecLeft > 0 && tvGuideSecLeft <= 5);
      digits.classList.toggle('done', !tvGuideRunning && tvGuideSecLeft === 0);
    }
    if (bar && tvGuidePhaseDur > 0) {
      const donePct = Math.min(100, Math.max(0, Math.round(((tvGuidePhaseDur - tvGuideSecLeft) / tvGuidePhaseDur) * 100)));
      bar.style.width = `${donePct}%`;
    }
    if (nextEl) {
      const nxt = tvGuideQueue[tvGuidePos + 1];
      if (nxt) {
        nextEl.textContent = `Up next: ${nxt.label} (${tvFormat(nxt.sec)})`;
      } else {
        const nxtItem = wgLbItems[tvIdx + 1];
        nextEl.textContent = (tvGuideAutoAdvance && nxtItem)
          ? `Up next: ${nxtItem.title} (auto-advance)`
          : 'Last phase of today\'s workout';
      }
    }
    if (btn) btn.textContent = tvGuideRunning ? '⏸ PAUSE' : '▶ GO';
  }

  async function tvAutoLogItem(item) {
    if (!item || item.logged || !item.rawActivity) return;
    if (item.kind === 'sub' && !item.isLastSub) return;
    if (item.groupMember) {
      const next = wgLbItems[tvIdx + 1];
      if (next && next.groupMember && next.rawActivity === item.rawActivity && next.date === item.date) return;
    }
    try {
      await logCardToLifeline(item.date, item.rawActivity, item.durationMin, item.plannedId, false);
      // Mark matching items logged locally so we never double-log
      wgLbItems.forEach(x => {
        if ((x.cardNum === item.cardNum || (item.groupMember && x.groupMember && x.rawActivity === item.rawActivity)) && x.date === item.date) x.logged = true;
      });
    } catch (_) {}
  }

  function tvAdvanceToNextExercise() {
    if (!tvOpen) return;
    const prevIdx = tvIdx;
    const item = wgLbItems[prevIdx];
    const nextIdx = prevIdx + 1;
    const hasNext = nextIdx < wgLbItems.length;

    // Auto-log completed exercise (or parent group on final substep) without waiting for user!
    const doLog = item ? tvAutoLogItem(item) : Promise.resolve();

    if (!tvGuideAutoAdvance || !hasNext) {
      doLog.finally(() => {
        tvSpeak(hasNext ? (item ? `Good job on ${item.title}. Logged and ready for the next one.` : 'Exercise logged. Ready for the next one.') : (item ? `Good job on ${item.title}. Workout complete and logged. Great job!` : 'Workout complete! Every exercise logged. Great job!'));
        tvGuidePos = -1;
        tvGuideUpdateDom();
        if (tvOpen) renderTvMode(false);
      });
      return;
    }

    const nextItem = wgLbItems[nextIdx];
    const transitionSec = (item && item.kind === 'sub' && nextItem.kind === 'sub' && item.cardNum === nextItem.cardNum) ? 2 : 6;
    tvGuideQueue = [{
      kind: 'rest',
      label: `DONE! NEXT: ${nextItem.title.toUpperCase()}`,
      say: item ? `Good job on ${item.title}. Up next: ${nextItem.title}.` : `Up next: ${nextItem.title}.`,
      sec: transitionSec,
    }];
    tvGuidePos = 0;
    tvGuidePhaseDur = transitionSec;
    tvGuideSecLeft = transitionSec;
    tvGuideRunning = true;
    tvSpeak(tvGuideQueue[0].say);
    tvGuideUpdateDom();

    tvGuideHandle = setInterval(() => {
      tvGuideSecLeft = Math.max(0, tvGuideSecLeft - 1);
      if (tvGuideSecLeft > 0 && tvGuideSecLeft <= 3) beep(660, 0.08, 0.16);
      tvGuideUpdateDom();
      if (tvGuideSecLeft <= 0) {
        tvStopGuide();
        doLog.finally(() => {
          if (!tvOpen) return;
          // Safely locate nextItem by cardNum+subIdx in case renderView() rebuilt wgLbItems
          let target = nextIdx;
          const found = wgLbItems.findIndex(x => x.cardNum === nextItem.cardNum && (x.subIdx === nextItem.subIdx) && x.date === nextItem.date);
          if (found !== -1) target = found;
          tvIdx = target;
          tvGuidePos = -1;
          tvGuideQueue = [];
          renderTvMode(false);
          tvStartGuided();
        });
      }
    }, 1000);
  }

  function tvMarkCheckOrSet(item, step) {
    if (!item || !step) return;
    if (step.completeSet && typeof step.setIdx === 'number') {
      const cur = getDayState(item.date);
      cur[`set_${item.cardNum}_${step.setIdx}`] = true;
      setDayState(item.date, cur);
      const setBtn = document.querySelector(`[data-tv-set="${step.setIdx}"]`);
      if (setBtn) {
        setBtn.classList.add('done');
        setBtn.innerHTML = `&#10003; ${wgEsc((item.sets && item.sets[step.setIdx]) || ('Set ' + (step.setIdx + 1)))}`;
      }
    }
    if (typeof step.subCheckIdx === 'number') {
      const cur = getDayState(item.date);
      cur[`sub_${item.cardNum}_${item.subIdx}_${step.subCheckIdx}`] = true;
      setDayState(item.date, cur);
    }
  }

  function tvRunGuideStep(pos) {
    const item = wgLbItems[tvIdx];
    if (!item) return;
    if (pos >= tvGuideQueue.length) {
      tvStopGuide();
      finishChime();
      tvAdvanceToNextExercise();
      return;
    }
    tvGuidePos = pos;
    const step = tvGuideQueue[pos];
    tvGuidePhaseDur = step.sec;
    tvGuideSecLeft = step.sec;
    tvGuideRunning = true;

    if (step.kind === 'box') {
      tvSpeak(step.say);
      tvGuideUpdateDom();
      if (!tvBoxHandle) tvToggleBox();
      tvGuideHandle = setInterval(() => {
        tvGuideSecLeft = Math.max(0, tvGuideSecLeft - 1);
        tvGuideUpdateDom();
        if (tvGuideSecLeft <= 0) {
          tvStopGuide();
          tvStopBox();
          finishChime();
          tvAutoLogItem(item);
          tvSpeak('Box breathing complete. Workout logged! Great job today.');
          tvGuidePos = -1;
          tvGuideUpdateDom();
        }
      }, 1000);
      return;
    }

    beep(step.kind === 'work' ? 780 : (step.kind === 'rest' ? 420 : 540), 0.12, 0.2);
    tvSpeak(step.say);
    tvGuideUpdateDom();

    tvGuideHandle = setInterval(() => {
      tvGuideSecLeft = Math.max(0, tvGuideSecLeft - 1);
      if (tvGuideSecLeft > 0 && tvGuideSecLeft <= 3) beep(660, 0.09, 0.18);
      tvGuideUpdateDom();
      if (tvGuideSecLeft <= 0) {
        tvStopGuide();
        tvMarkCheckOrSet(item, step);
        tvRunGuideStep(pos + 1);
      }
    }, 1000);
  }

  function tvStartGuided() {
    primeAudio();
    tvStopTimer();
    const item = wgLbItems[tvIdx];
    if (!item) return;
    if (tvGuideRunning) {
      tvStopGuide();
      tvGuideUpdateDom();
      return;
    }
    tvGuideEverStarted = true;
    if (tvGuidePos >= 0 && tvGuidePos < tvGuideQueue.length && tvGuideSecLeft > 0) {
      tvGuideRunning = true;
      tvGuideUpdateDom();
      const step = tvGuideQueue[tvGuidePos];
      tvGuideHandle = setInterval(() => {
        tvGuideSecLeft = Math.max(0, tvGuideSecLeft - 1);
        if (tvGuideSecLeft > 0 && tvGuideSecLeft <= 3) beep(660, 0.09, 0.18);
        tvGuideUpdateDom();
        if (tvGuideSecLeft <= 0) {
          tvStopGuide();
          tvMarkCheckOrSet(item, step);
          tvRunGuideStep(tvGuidePos + 1);
        }
      }, 1000);
      return;
    }
    tvGuideQueue = tvBuildExerciseQueue(item);
    tvRunGuideStep(0);
  }

  function tvSkipPhase() {
    if (tvGuideQueue.length && tvGuidePos >= 0) {
      tvStopGuide();
      tvRunGuideStep(tvGuidePos + 1);
    } else {
      stepTvMode(1);
    }
  }

  function tvStopMic() {
    tvMicOn = false;
    if (tvRec) { try { tvRec.onend = null; tvRec.stop(); } catch (_) {} tvRec = null; }
  }

  function tvToggleMic() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      tvSpeak('Voice commands are not supported in this browser.');
      if (typeof toast === 'function') toast('Voice commands not supported in this browser');
      return;
    }
    if (tvMicOn) {
      tvStopMic();
      renderTvMode(false);
      return;
    }
    tvMicOn = true;
    try {
      tvRec = new SR();
      tvRec.continuous = true;
      tvRec.interimResults = false;
      tvRec.lang = 'en-US';
      tvRec.onresult = (ev) => {
        const res = ev.results[ev.results.length - 1];
        if (!res || !res[0]) return;
        const txt = res[0].transcript.trim().toLowerCase();
        if (!tvOpen) return;
        if (/\b(pause|stop|hold on)\b/.test(txt)) { tvStopGuide(); tvStopBox(); tvStopTimer(); tvSpeak('Paused'); tvGuideUpdateDom(); tvUpdateTimerDom(); }
        else if (/\b(start|go|begin|resume|continue)\b/.test(txt)) { tvStartGuided(); }
        else if (/\b(skip|next phase)\b/.test(txt)) { tvSkipPhase(); }
        else if (/\b(next|forward)\b/.test(txt)) { stepTvMode(1); }
        else if (/\b(back|previous|prev)\b/.test(txt)) { stepTvMode(-1); }
        else if (/\b(done|log|finished)\b/.test(txt)) {
          const lb = document.getElementById('wgTvLogBtn');
          if (lb) lb.click();
        }
        else if (/\b(restart|repeat)\b/.test(txt)) { tvStopGuide(); tvGuidePos = -1; tvStartGuided(); }
      };
      tvRec.onend = () => { if (tvMicOn && tvOpen) { try { tvRec.start(); } catch (_) {} } };
      tvRec.start();
    } catch (_) {
      tvMicOn = false;
    }
    renderTvMode(false);
  }

  function ensureTvOverlay() {
    let el = document.getElementById('wgTvOverlay');
    if (el) return el;
    el = document.createElement('div');
    el.id = 'wgTvOverlay';
    el.className = 'wg-tv-overlay';
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-modal', 'true');
    el.setAttribute('aria-label', 'Big Screen Workout TV Mode');
    el.innerHTML = `<div id="wgTvStage" class="wg-tv-stage"></div>`;
    document.body.appendChild(el);

    document.addEventListener('keydown', (e) => {
      if (!tvOpen) return;
      if (e.key === 'Escape') { e.preventDefault(); closeTvMode(); }
      else if (e.key === 'ArrowRight') { e.preventDefault(); stepTvMode(1); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); stepTvMode(-1); }
      else if (e.key === ' ') { e.preventDefault(); tvStartGuided(); }
      else if (e.key.toLowerCase() === 'v') { e.preventDefault(); tvVoiceOn = !tvVoiceOn; renderTvMode(false); }
      else if (e.key.toLowerCase() === 'b') {
        const item = wgLbItems[tvIdx];
        if (item && item.isMeditation) { e.preventDefault(); tvToggleBox(); }
      }
    });
    return el;
  }

  function openTvMode(startIdx) {
    if (!Array.isArray(wgLbItems) || !wgLbItems.length) {
      if (typeof toast === 'function') toast('Load a workout day first');
      return;
    }
    if (typeof closeLightbox === 'function') closeLightbox();
    const el = ensureTvOverlay();
    tvIdx = Math.max(0, Math.min(wgLbItems.length - 1, startIdx || 0));
    tvOpen = true;
    tvGuidePos = -1;
    tvGuideQueue = [];
    el.classList.add('open');
    document.body.style.overflow = 'hidden';
    if (el.requestFullscreen && !document.fullscreenElement) {
      el.requestFullscreen().catch(() => {});
    }
    renderTvMode(true);
  }

  function closeTvMode() {
    tvOpen = false;
    tvStopBox();
    tvStopTimer();
    tvStopGuide();
    tvStopMic();
    if ('speechSynthesis' in window) { try { window.speechSynthesis.cancel(); } catch (_) {} }
    const el = document.getElementById('wgTvOverlay');
    if (el) el.classList.remove('open');
    document.body.style.overflow = '';
    if (document.fullscreenElement && document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    }
  }

  function stepTvMode(delta) {
    if (!wgLbItems.length) return;
    if (delta > 0 && tvIdx >= wgLbItems.length - 1) {
      closeTvMode();
      return;
    }
    tvStopBox();
    tvStopTimer();
    tvStopGuide();
    tvGuidePos = -1;
    tvGuideQueue = [];
    tvIdx = Math.max(0, Math.min(wgLbItems.length - 1, tvIdx + delta));
    renderTvMode(true);
  }

  function renderTvMode(announce) {
    const stage = document.getElementById('wgTvStage');
    const item = wgLbItems[tvIdx];
    if (!stage || !item) return;

    const total = wgLbItems.length;
    const pct = Math.round(((tvIdx + 1) / Math.max(1, total)) * 100);
    const dayState = getDayState(item.date);
    const firstTimer = (item.timers && item.timers[0]) ? item.timers[0] : { label: '45s', sec: 45 };
    if (announce) {
      tvTimerInitial = firstTimer.sec || 45;
      tvTimerSec = tvTimerInitial;
      tvSpeak(item.title);
    }

    const leftHtml = item.isMeditation ? `
      <div class="wg-tv-box-wrap">
        <div id="wgTvBoxSquare" class="wg-tv-box-sq">
          <div class="wg-tv-edge wg-tv-edge-t"><span>INHALE 4s</span></div>
          <div class="wg-tv-edge wg-tv-edge-r"><span>HOLD 4s</span></div>
          <div class="wg-tv-edge wg-tv-edge-b"><span>EXHALE 4s</span></div>
          <div class="wg-tv-edge wg-tv-edge-l"><span>HOLD 4s</span></div>
          <svg class="wg-tv-yinyang" viewBox="0 0 100 100" aria-hidden="true">
            <circle cx="50" cy="50" r="49" fill="#ffffff" stroke="rgba(255,255,255,0.45)" stroke-width="1"/>
            <path d="M50,1 A49,49 0 0,1 50,99 A24.5,24.5 0 0,1 50,50 A24.5,24.5 0 0,0 50,1 Z" fill="#0b0b10"/>
            <circle cx="50" cy="25.5" r="24.5" fill="#ffffff"/>
            <circle cx="50" cy="74.5" r="24.5" fill="#0b0b10"/>
            <circle cx="50" cy="25.5" r="7.2" fill="#0b0b10"/>
            <circle cx="50" cy="74.5" r="7.2" fill="#ffffff"/>
          </svg>
          <div id="wgTvBoxDot" class="wg-tv-box-dot"></div>
          <div class="wg-tv-box-center">
            <div id="wgTvBoxPhase" class="wg-tv-box-phase">READY</div>
            <div id="wgTvBoxCount" class="wg-tv-box-count">4-4-4-4</div>
            <div id="wgTvBoxCycles" class="wg-tv-box-cycles">Cycle 1</div>
          </div>
        </div>
        <button id="wgTvBoxBtn" class="wg-tv-btn wg-tv-btn-primary wg-tv-btn-lg">Start Box Breathing</button>
      </div>
    ` : `
      <div class="wg-tv-art-frame">
        <img class="wg-tv-art-img" src="${wgImgUrl(item.icon)}" alt="${wgEsc(item.title)}">
      </div>
    `;

    const cuesHtml = (item.cues || []).map(c => `<li>${wgEsc(c)}</li>`).join('');
    const setsHtml = (item.sets && item.sets.length) ? `
      <div class="wg-tv-sets">
        ${item.sets.map((s, i) => {
          const done = Boolean(dayState[`set_${item.cardNum}_${i}`]);
          return `<button class="wg-tv-set ${done ? 'done' : ''}" data-tv-set="${i}">${done ? '&#10003; ' : ''}${wgEsc(s)}</button>`;
        }).join('')}
      </div>
    ` : '';

    stage.innerHTML = `
      <div class="wg-tv-topbar">
        <div class="wg-tv-meta">
          <div class="wg-tv-kicker">STEP ${tvIdx + 1} OF ${total} &bull; ${wgEsc(item.groupTitle || 'WORKOUT TV MODE')}</div>
          <div class="wg-tv-progress"><div class="wg-tv-progress-fill" style="width:${pct}%"></div></div>
        </div>
        <div class="wg-tv-top-actions">
          <button id="wgTvMicBtn" class="wg-tv-btn ${tvMicOn ? 'wg-tv-btn-active' : ''}">${tvMicOn ? '&#127908; Mic On' : '&#127908; Mic Off'}</button>
          <button id="wgTvAutoBtn" class="wg-tv-btn ${tvGuideAutoAdvance ? 'wg-tv-btn-active' : ''}">${tvGuideAutoAdvance ? '&#9193; Auto-Next On' : '&#9193; Auto-Next Off'}</button>
          <button id="wgTvVoiceBtn" class="wg-tv-btn">${tvVoiceOn ? '&#128266; Voice On' : '&#128263; Voice Off'}</button>
          <button id="wgTvCloseBtn" class="wg-tv-btn">&#10005; Exit</button>
        </div>
      </div>

      <div class="wg-tv-body">
        <div class="wg-tv-left">${leftHtml}</div>
        <div class="wg-tv-right">
          <div class="wg-tv-badge">${wgEsc(item.badge || '')}</div>
          <h1 class="wg-tv-title">${wgEsc(item.title)}</h1>
          ${cuesHtml ? `<ul class="wg-tv-cues">${cuesHtml}</ul>` : ''}
          ${setsHtml}
          <div class="wg-tv-timer-card">
            <div id="wgTvPhaseBanner" class="wg-tv-phase-banner">HIT GO TO RUN HANDS-FREE</div>
            <div class="wg-tv-phase-track"><div id="wgTvPhaseBar" class="wg-tv-phase-bar"></div></div>
            <div class="wg-tv-clock-row">
              <div id="wgTvDigits" class="wg-tv-digits">${tvFormat(tvTimerSec)}</div>
              <div id="wgTvUpNext" class="wg-tv-upnext"></div>
            </div>
            <div class="wg-tv-timer-btns">
              <button id="wgTvGuideBtn" class="wg-tv-btn wg-tv-btn-go">&#9654; GO</button>
              <button id="wgTvSkipBtn" class="wg-tv-btn">Skip Phase &rarr;</button>
              <button id="wgTvTimerToggle" class="wg-tv-btn">Timer</button>
              <button id="wgTvTimerPlus" class="wg-tv-btn">+15s</button>
            </div>
          </div>
          <div class="wg-tv-nav-row">
            <button id="wgTvPrevBtn" class="wg-tv-btn">&larr; Prev</button>
            <button id="wgTvLogBtn" class="wg-tv-btn wg-tv-btn-log">${item.logged ? '&#10003; Logged' : '&#10003; Log Now'}</button>
            <button id="wgTvNextBtn" class="wg-tv-btn ${tvIdx >= total - 1 ? 'wg-tv-btn-log' : ''}">${tvIdx >= total - 1 ? '&#10003; Finish &amp; Exit' : 'Next &rarr;'}</button>
          </div>
        </div>
      </div>

      <div class="wg-tv-keys">
        Hit <strong>GO</strong> once to auto-run sets, rests, auto-log &amp; auto-advance &bull; Space Go/Pause &bull; &larr;/&rarr; Prev/Next &bull; V Voice &bull; Esc Exit
      </div>
    `;

    document.getElementById('wgTvCloseBtn').addEventListener('click', closeTvMode);
    document.getElementById('wgTvVoiceBtn').addEventListener('click', () => { tvVoiceOn = !tvVoiceOn; renderTvMode(false); });
    document.getElementById('wgTvMicBtn').addEventListener('click', tvToggleMic);
    document.getElementById('wgTvAutoBtn').addEventListener('click', () => { tvGuideAutoAdvance = !tvGuideAutoAdvance; renderTvMode(false); });
    document.getElementById('wgTvPrevBtn').addEventListener('click', () => stepTvMode(-1));
    document.getElementById('wgTvNextBtn').addEventListener('click', () => stepTvMode(1));
    document.getElementById('wgTvTimerToggle').addEventListener('click', tvToggleTimer);
    document.getElementById('wgTvTimerPlus').addEventListener('click', () => {
      if (tvGuideRunning || tvGuidePos >= 0) { tvGuideSecLeft += 15; tvGuideUpdateDom(); }
      else { tvTimerSec += 15; tvUpdateTimerDom(); }
    });
    const guideBtn = document.getElementById('wgTvGuideBtn');
    if (guideBtn) guideBtn.addEventListener('click', tvStartGuided);
    const skipBtn = document.getElementById('wgTvSkipBtn');
    if (skipBtn) skipBtn.addEventListener('click', tvSkipPhase);
    const boxBtn = document.getElementById('wgTvBoxBtn');
    if (boxBtn) boxBtn.addEventListener('click', tvToggleBox);

    const logBtn = document.getElementById('wgTvLogBtn');
    if (logBtn) {
      logBtn.addEventListener('click', async () => {
        await tvAutoLogItem(item);
        tvSpeak(`Logged ${item.title}`);
        renderTvMode(false);
      });
    }

    stage.querySelectorAll('[data-tv-set]').forEach(btn => {
      btn.addEventListener('click', () => {
        const sIdx = parseInt(btn.dataset.tvSet, 10);
        const cur = getDayState(item.date);
        const k = `set_${item.cardNum}_${sIdx}`;
        cur[k] = !cur[k];
        if (cur[k]) tvSpeak(`Set ${sIdx + 1} done`);
        setDayState(item.date, cur);
        renderView();
        renderTvMode(false);
      });
    });

    tvUpdateTimerDom();
    tvGuideUpdateDom();
  }

  window.openWorkoutTvMode = openTvMode;
  window.tvStartGuidedNow = tvStartGuided;

})();
