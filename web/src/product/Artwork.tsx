export function Artwork() {
  return <div className="album-art" role="img" aria-label="Original abstract artwork of a record and guitar strings">
    <svg viewBox="0 0 480 440" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <linearGradient id="cover-bg" x1="0" x2="1" y1="0" y2="1"><stop stopColor="#f4a16c"/><stop offset=".48" stopColor="#cd6144"/><stop offset="1" stopColor="#753c35"/></linearGradient>
        <radialGradient id="disc"><stop stopColor="#43514d"/><stop offset=".38" stopColor="#233632"/><stop offset="1" stopColor="#101e20"/></radialGradient>
        <pattern id="grain" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="1" cy="2" r=".7" fill="#fff" opacity=".22"/><circle cx="5" cy="5" r=".6" fill="#261b19" opacity=".25"/></pattern>
      </defs>
      <rect width="480" height="440" fill="url(#cover-bg)"/>
      <g transform="translate(270 204) rotate(-19)">
        <circle r="177" fill="#492d29" opacity=".4" transform="translate(8 10)"/>
        <circle r="173" fill="url(#disc)" stroke="#273633" strokeWidth="2"/>
        {Array.from({length:36},(_,i)=><circle key={i} r={55+i*3.2} fill="none" stroke={i%3===0?'#68746a':'#414f49'} strokeWidth={i%3===0?'.8':'.55'} opacity=".65"/>)}
        <circle r="48" fill="#e48b59"/><circle r="37" fill="none" stroke="#9d563e"/><circle r="7" fill="#20312d"/>
        <path d="M-145 -83 A167 167 0 0 1 -47 -159 L-17 -53 A56 56 0 0 0 -49 -29 Z" fill="#d3ddc2" opacity=".12"/>
      </g>
      <g transform="rotate(-32 240 220)">
        {Array.from({length:6},(_,i)=><line key={i} x1={-110+i*8} y1="-100" x2={-110+i*8} y2="610" stroke="#f8c99a" strokeWidth={1+i*.12} opacity=".7"/>)}
      </g>
      <rect width="480" height="440" fill="url(#grain)" opacity=".42"/>
    </svg>
    <div className="cover-caption"><span>GL / SOUND STUDIES</span><span>VOL. 01</span></div>
  </div>;
}
