// Ilustração vetorial própria em vista frontal. Cada instância tem seus gradientes.
function drawShirt(variant, design) {
  const navy = variant === "navy";
  const test = design === "test";
  const count = (drawShirt.count = (drawShirt.count || 0) + 1);
  const id = "tee-" + (navy ? "navy" : "white") + "-" + count + "-";
  const ref = (name) => "url(#" + id + name + ")";
  const ink = navy ? "#040d22" : "#687590";
  const light = navy ? "#92a8ce" : "#ffffff";
  const fabric = navy
    ? ["#111d37", "#293d60", "#1d2f50", "#243755", "#162642", "#0d1931"]
    : ["#c1cad8", "#f8fafc", "#eff2f6", "#ffffff", "#e3e8ef", "#b3bece"];
  const body =
    "M136 19 Q180 29 224 19 L280 40 Q297 46 304 61 L347 142 Q328 160 291 172 L273 139 C264 195 280 271 278 327 Q243 338 180 336 Q117 338 82 327 C80 271 96 195 87 139 L69 172 Q32 160 13 142 L56 61 Q63 46 80 40 Z";
  const sleeve = (right) => `
    <g transform="${right ? "translate(360 0) scale(-1 1)" : "translate(0 0)"}">
      <path d="M75 42 C94 67 96 110 87 139 L69 172 Q32 160 13 142 L56 61 Q63 46 75 42" fill="${ref("sleeve")}"/>
      <path d="M60 56 Q54 80 24 133 C47 108 57 79 60 56" fill="${light}" opacity=".18"/>
      <path d="M86 80 C79 106 54 138 35 156 L45 163 Q73 129 86 80" fill="${ref("crease")}" opacity=".52"/>
      <path d="M87 110 Q78 131 51 165 Q73 147 87 110" fill="${light}" opacity=".27"/>
      <path d="M87 139 Q79 148 69 172 L57 168 C77 134 84 131 88 105 Z" fill="${ink}" opacity=".16"/>
      <path d="M63 160 Q82 137 86 127 Q90 140 63 160" fill="${ink}" opacity=".13"/>
      <path d="M75 42 C94 67 96 110 87 139" fill="none" stroke="${ink}" opacity=".35" stroke-width="1.2"/>
      <path d="M77 43 C96 68 98 110 89 140" fill="none" stroke="${light}" opacity=".47"/>
      <path d="M79 41 L133 23" stroke="${ink}" opacity=".33"/>
      <path d="M80 43 L132 26" stroke="${light}" opacity=".42"/>
      <path d="M132 26 Q112 34 94 51 Q102 39 132 26" fill="${ink}" opacity=".11"/>
      <path d="M18 133 Q38 150 74 162 M19 131 Q39 148 75 160" fill="none" stroke="${ink}" opacity=".48" stroke-width=".85" stroke-dasharray="1.8 1.1"/>
      <path d="M17 135 Q37 152 73 164" fill="none" stroke="${light}" opacity=".4"/>
      <path d="M88 126 C95 165 89 261 85 327" fill="none" stroke="${ink}" opacity=".23" stroke-width="1.2"/>
      <path d="M86 130 Q103 144 128 189 C101 162 89 153 86 130" fill="${ref("crease")}"/>
      <path d="M88 136 Q96 150 112 156 Q93 151 88 136" fill="${light}" opacity=".42"/>
      <path d="M88 137 C98 172 104 205 124 227 Q96 208 92 251 Q87 208 88 137" fill="${ref("crease")}" opacity=".68"/>
      <path d="M94 151 Q114 199 118 237 Q101 212 94 151" fill="${light}" opacity=".16"/>
    </g>`;
  const art = test
    ? `
    <g font-family="Arial, Helvetica, sans-serif" text-anchor="middle" font-weight="900">
      <rect x="111" y="96" width="138" height="97" rx="11" fill="${ref("print")}"/>
      <path d="M111 175 Q145 151 186 170 Q223 188 249 145 V182 Q249 193 238 193 H122 Q111 193 111 182Z" fill="#381876" opacity=".31"/>
      <path d="M123 106 H151 M209 182 H237" stroke="#fff572" stroke-width="3" stroke-linecap="round"/>
      <text x="178" y="149" fill="#ffffff" font-size="44" letter-spacing="-2">M&amp;M</text>
      <text x="181" y="173" fill="#fff56b" font-size="19" letter-spacing="1.5" stroke="#2d1859" stroke-width="1" paint-order="stroke">TEST 001</text>
      <path d="M232 100 L234 106 L240 108 L234 110 L232 116 L230 110 L224 108 L230 106Z" fill="#fff56b"/>
    </g>`
    : "";
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 360" width="100%" role="img" aria-label="Camiseta ${navy ? "azul-marinho" : "branca"} ${test ? "com estampa M&amp;M TEST 001" : "lisa"}">
    <defs>
      <linearGradient id="${id}fabric" x1="0" y1="0" x2="1" y2=".08">
        ${fabric.map((color, i) => `<stop offset="${[0, 0.17, 0.34, 0.55, 0.83, 1][i]}" stop-color="${color}"/>`).join("")}
      </linearGradient>
      <linearGradient id="${id}sleeve" x1="0" y1="0" x2=".9" y2=".48">
        <stop stop-color="${fabric[0]}"/><stop offset=".42" stop-color="${fabric[1]}"/>
        <stop offset=".72" stop-color="${fabric[2]}"/><stop offset="1" stop-color="${fabric[5]}"/>
      </linearGradient>
      <linearGradient id="${id}crease" x1="0" y1="0" x2=".67" y2="1">
        <stop stop-color="${ink}" stop-opacity=".54"/>
        <stop offset=".64" stop-color="${ink}" stop-opacity=".15"/>
        <stop offset="1" stop-color="${ink}" stop-opacity="0"/>
      </linearGradient>
      <linearGradient id="${id}side">
        <stop stop-color="${ink}" stop-opacity=".35"/><stop offset=".1" stop-color="${ink}" stop-opacity="0"/>
        <stop offset=".84" stop-color="${ink}" stop-opacity="0"/><stop offset="1" stop-color="${ink}" stop-opacity=".39"/>
      </linearGradient>
      <linearGradient id="${id}neck" x1=".5" y1="0" x2=".5" y2="1">
        <stop stop-color="${ink}"/><stop offset="1" stop-color="${fabric[0]}"/>
      </linearGradient>
      <linearGradient id="${id}print" x1="0" y1=".2" x2="1" y2=".85">
        <stop stop-color="#df187f"/><stop offset=".49" stop-color="#7830d9"/>
        <stop offset=".79" stop-color="#3745cc"/><stop offset="1" stop-color="#00cfe1"/>
      </linearGradient>
      <filter id="${id}blur" x="-20%" y="-20%" width="140%" height="150%">
        <feGaussianBlur stdDeviation="5"/>
      </filter>
      <clipPath id="${id}cut"><path d="${body}"/></clipPath>
    </defs>
    <path d="${body}" transform="translate(0 6)" fill="#121b38" opacity=".19" filter="${ref("blur")}"/>
    <path d="${body}" fill="${ref("fabric")}" stroke="${ink}" stroke-opacity=".58" stroke-width="1.5"/>
    <g clip-path="${ref("cut")}">
      <path d="M75 42 L136 19 H224 L285 42 C266 85 267 178 279 327 L180 344 L81 327 C93 178 94 85 75 42" fill="${ref("side")}"/>
      ${sleeve(false)}${sleeve(true)}
      <path d="M135 19 Q180 29 225 19 C222 68 138 68 135 19" fill="${ref("neck")}"/>
      <path d="M138 25 Q180 34 222 25" fill="none" stroke="${ink}" stroke-width="1.4" opacity=".5"/>
      <path d="M136 18 C139 68 221 68 224 18" fill="none" stroke="${ink}" stroke-width="13" opacity=".35"/>
      <path d="M136 17 C139 67 221 67 224 17" fill="none" stroke="${fabric[2]}" stroke-width="11"/>
      <path d="M136 17 C139 67 221 67 224 17" fill="none" stroke="${ink}" stroke-width="9" stroke-dasharray=".45 1.1" opacity=".23"/>
      <path d="M141 18 C144 61 216 61 219 18" fill="none" stroke="${light}" opacity=".59"/>
      <path d="M129 22 C136 76 224 76 231 22" fill="none" stroke="${ink}" opacity=".37" stroke-width=".8" stroke-dasharray="1.8 1.1"/>
      <path d="M139 51 Q171 83 223 48 Q182 92 139 51" fill="${ref("crease")}" opacity=".26"/>
      <path d="M87 284 C114 259 98 227 142 210 Q110 236 105 284 Q99 311 86 319Z" fill="${ref("crease")}" opacity=".52"/>
      <path d="M91 243 Q95 264 87 284 C100 274 112 229 109 192 Q104 225 91 243" fill="${light}" opacity=".18"/>
      <path d="M93 294 Q129 249 166 234 Q126 244 93 294" fill="${ink}" opacity=".08"/>
      <path d="M270 213 Q235 253 249 312 Q255 255 270 252Z" fill="${ref("crease")}" opacity=".44"/>
      <path d="M263 218 Q225 271 208 305 C215 272 239 240 263 218" fill="${light}" opacity=".22"/>
      <path d="M275 287 C239 273 232 264 201 259 Q251 266 275 287" fill="${ink}" opacity=".11"/>
      <path d="M273 321 Q253 314 218 282 Q251 305 271 309Z" fill="${ref("crease")}" opacity=".36"/>
      <path d="M82 316 Q125 326 180 325 Q235 326 278 316 L278 333 Q180 351 82 333Z" fill="${ink}" opacity=".06"/>
      <path d="M82 316 Q125 326 180 325 Q235 326 278 316 M82 318 Q125 328 180 327 Q235 328 278 318" fill="none" stroke="${ink}" stroke-opacity=".48" stroke-width=".8" stroke-dasharray="1.8 1.1"/>
      <path d="M82 320 Q125 330 180 329 Q235 330 278 320" fill="none" stroke="${light}" opacity=".32"/>
      ${art}
    </g>
    <path d="M274 289 L281 288 Q283 288 283 290 L284 302 Q284 304 282 304 L275 305Z" fill="#e8e4d9" stroke="#858998" stroke-width=".7"/>
    <path d="M277 290 L278 303" stroke="#999991" stroke-dasharray="1 1"/>
  </svg>`;
}
