// Draws every UI picture as SVG and saves the PNG sheets in assets/ui.
// Needs the "sharp" package:  npm i sharp  (anywhere), then  NODE_PATH=<that folder>/node_modules node tools/ui/art.cjs
const fs = require("fs");
const path = require("path");
const sharp = require("sharp");

const OUT = path.join(__dirname, "../../assets/ui");
fs.mkdirSync(OUT, { recursive: true });
const INK = "#24130D";

// Colour ramps, light at the top and dark at the bottom
const RAMPS = {
	bone: ["#FFFBEC", "#E3CFA2"], wood: ["#D98F4C", "#8E4B22"], darkwood: ["#A8622F", "#6B3518"],
	red: ["#FF6F61", "#D5202F"], cream: ["#FFF6DC", "#F1D9A6"], gold: ["#FFE766", "#FFA012"], deepgold: ["#FFC22E", "#E07A05"],
	green: ["#9BF04C", "#2FAE2B"], deepgreen: ["#4CCB46", "#177A2C"], blue: ["#6FD3FF", "#1C7FEA"], deepblue: ["#3C92F2", "#1650B8"],
	purple: ["#D08BFF", "#7A2BE0"], pink: ["#FF9AD0", "#EE3B93"], steel: ["#F3F7FF", "#9BA9C2"], darksteel: ["#A5B2CB", "#5F6C8A"],
	dirt: ["#B8733F", "#74401F"], amber: ["#FFD65A", "#F27A08"], orange: ["#FFB347", "#F2611C"], tar: ["#5B4A66", "#231A2C"],
	rock: ["#9A83B5", "#55416F"], stone: ["#CFC8BD", "#8F857A"], white: ["#FFFFFF", "#DCE6F5"], cyan: ["#A9FFF6", "#1FC3CF"],
	meat: ["#E8794A", "#A33A1D"], straw: ["#FFDD7A", "#C98A24"],
};
const defs = Object.entries(RAMPS).map(([id, [a, b]]) =>
	`<linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`).join("");
const fill = (f) => (RAMPS[f] ? `url(#${f})` : f);

let clip = 0;
// A shape with an ink line. `inner` is drawn clipped to it, below the line.
function p(d, f, inner = "", sw = 6) {
	const id = `c${++clip}`;
	const body = inner ? `<clipPath id="${id}"><path d="${d}"/></clipPath><g clip-path="url(#${id})">${inner}</g>` : "";
	return `<path d="${d}" fill="${fill(f)}"/>${body}<path d="${d}" fill="none" stroke="${INK}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round"/>`;
}
const circ = (x, y, r, ry = r) => `M${x - r} ${y}a${r} ${ry} 0 1 0 ${r * 2} 0a${r} ${ry} 0 1 0 ${-r * 2} 0Z`;
const rect = (x, y, w, h, r = 0) => {
	r = Math.min(r, w / 2, h / 2);
	return `M${x + r} ${y}h${w - 2 * r}q${r} 0 ${r} ${r}v${h - 2 * r}q0 ${r} ${-r} ${r}h${-(w - 2 * r)}q${-r} 0 ${-r} ${-r}v${-(h - 2 * r)}q0 ${-r} ${r} ${-r}Z`;
};
const poly = (pts) => "M" + pts.map((a) => a.join(" ")).join("L") + "Z";
const hi = (d, o = 0.55) => `<path d="${d}" fill="#fff" opacity="${o}"/>`;
const sh = (d, o = 0.18) => `<path d="${d}" fill="${INK}" opacity="${o}"/>`;
const flat = (d, f) => `<path d="${d}" fill="${fill(f)}"/>`;
const line = (d, c = INK, w = 6, o = 1) => `<path d="${d}" fill="none" stroke="${fill(c)}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" opacity="${o}"/>`;
const rot = (a, s, x = 128, y = 128) => `<g transform="rotate(${a} ${x} ${y})">${s}</g>`;
const at = (x, y, k, s) => `<g transform="translate(${x} ${y}) scale(${k})">${s}</g>`;
function star(x, y, n, R, r, a = -90) {
	const pts = [];
	for (let i = 0; i < n * 2; i++) {
		const q = ((a + (i * 180) / n) * Math.PI) / 180, k = i % 2 ? r : R;
		pts.push([(x + Math.cos(q) * k).toFixed(1), (y + Math.sin(q) * k).toFixed(1)]);
	}
	return poly(pts);
}
const spark = (x, y, k) => `M${x} ${y - k}Q${x + k * 0.16} ${y - k * 0.16} ${x + k} ${y}Q${x + k * 0.16} ${y + k * 0.16} ${x} ${y + k}Q${x - k * 0.16} ${y + k * 0.16} ${x - k} ${y}Q${x - k * 0.16} ${y - k * 0.16} ${x} ${y - k}Z`;
const dollar = (x, y, k, c = "#fff", w = 11) => at(x, y, k,
	line("M20 -22C10 -34 -22 -32 -21 -14C-20 4 21 -5 21 14C21 33 -14 33 -23 20M0 -42V42", INK, w + 9) + line("M20 -22C10 -34 -22 -32 -21 -14C-20 4 21 -5 21 14C21 33 -14 33 -23 20M0 -42V42", c, w));
// Three clawed toes and a heel
const footprint = (x, y, k, f, sw = 6) => at(x, y, k,
	p("M0 54C-16 54 -22 40 -17 26C-14 16 -20 8 -32 0C-46 -8 -54 -22 -58 -42C-42 -38 -26 -28 -14 -10C-16 -30 -12 -50 0 -70C12 -50 16 -30 14 -10C26 -28 42 -38 58 -42C54 -22 46 -8 32 0C20 8 14 16 17 26C22 40 16 54 0 54Z", f, "", sw / k));
const boneShape = "M70 -14C82 -34 112 -22 106 -2C126 6 118 36 98 34C86 34 78 24 70 14L-70 14C-78 24 -86 34 -98 34C-118 36 -126 6 -106 -2C-112 -22 -82 -34 -70 -14Z";
const bone = (x, y, k, a, f = "bone") => `<g transform="translate(${x} ${y}) rotate(${a}) scale(${k})">${p(boneShape, f, sh("M-130 8H130V50H-130Z", 0.13) + hi("M-66 -9H60V-3H-66Z", 0.8), 6 / k)}</g>`;
const eggShape = "M128 26C178 26 208 100 208 150C208 200 172 232 128 232C84 232 48 200 48 150C48 100 78 26 128 26Z";
const dinoHead = (f, dark) =>
	p("M40 236C30 170 40 104 72 74C92 54 122 48 146 56C158 44 182 48 188 64C216 68 238 86 238 112C238 128 228 136 212 138L156 142C174 152 198 152 216 148C222 172 198 190 168 190C150 190 142 194 138 206L142 236Z", f,
		sh("M30 190Q100 170 140 196V250H20Z", 0.16) + flat("M52 236C50 190 66 160 96 150C120 160 128 190 128 236Z", dark) + hi("M78 82C96 64 122 60 138 66C116 70 96 80 84 98Z", 0.45)) +
	line("M212 138L138 143", INK, 6) + flat("M166 141l7 13l8 -14ZM190 139l7 13l8 -14Z", "#fff") +
	p(circ(150, 92, 17, 19), "#fff", "", 5) + flat(circ(155, 94, 10, 12), INK) + flat(circ(158, 88, 4), "#fff") + flat(circ(217, 94, 5), INK);
const gear = () => {
	let t = "";
	for (let i = 0; i < 8; i++) t += rot(i * 45, p(rect(106, 18, 44, 46, 10), "steel"));
	return t + p(circ(128, 128, 80), "steel", sh("M40 140H220V220H40Z", 0.14) + hi("M66 104Q90 62 140 60Q96 78 82 112Z", 0.7)) + p(circ(128, 128, 34), "darksteel", sh("M90 90H170V120H90Z", 0.3));
};
const bill = (x, y, k) => at(x, y, k,
	p("M-92 -30L0 -62L92 -30L0 6Z", "green", hi("M-70 -30L0 -54L20 -47L-48 -23Z", 0.35)) + p("M-92 -30L0 6V50L-92 12Z", "deepgreen", line("M-92 -14L0 21M-92 0L0 36", INK, 3, 0.4)) + p("M92 -30L0 6V50L92 12Z", "deepgreen", sh("M0 0H100V60H0Z", 0.14) + line("M92 -14L0 21M92 0L0 36", INK, 3, 0.4)) +
	p("M-34 -50L58 -17V27L26 39V-5L-66 -39Z", "gold", hi("M-30 -48L56 -17L48 -14L-40 -46Z", 0.7), 5));
const shovel = () => p(rect(114, 20, 28, 130, 10), "wood", hi(rect(119, 24, 7, 120, 3), 0.4)) + p(rect(88, 8, 80, 26, 12), "red", hi(rect(96, 12, 60, 6, 3), 0.5)) + p("M82 132H174V178C174 214 148 240 128 248C108 240 82 214 82 178Z", "steel", sh("M128 120H190V260H128Z", 0.16) + hi("M92 140H104V190Q96 186 92 176Z", 0.8));
const pick = () => p(rect(113, 56, 30, 186, 12), "wood", hi(rect(119, 60, 7, 176, 3), 0.4) + line("M113 200H143M113 216H143", INK, 5, 0.5)) +
	p("M14 104C44 44 90 26 128 26C166 26 212 44 242 104C204 82 168 74 128 74C88 74 52 82 14 104Z", "steel", sh("M0 90Q128 40 256 90V120H0Z", 0.2) + hi("M52 66C80 44 104 38 128 38C140 38 150 39 160 41C120 44 88 52 58 74Z", 0.9)) + p(rect(100, 28, 56, 54, 12), "gold", hi(rect(108, 34, 40, 9, 4), 0.7));
const coin = (x, y, r) => p(circ(x, y, r), "deepgold") + p(circ(x, y, r * 0.74), "gold", hi(`M${x - r} ${y + r * 0.2}L${x + r * 0.3} ${y - r}H${x - r}Z`, 0.3), 4) + dollar(x, y, r / 62, "#FFF6C8", 10);
const bolt = "M150 12L52 146H112L92 244L206 98H142Z";
const tick = "M34 132L66 98L108 138L192 46L226 78L110 208Z";

const ICONS = {
	// Sheet A
	shop: () => p(rect(40, 104, 176, 122, 8), "cream", sh("M40 104H216V136H40Z", 0.2)) + p(rect(58, 134, 60, 92, 6), "purple", hi(rect(64, 140, 12, 80, 4), 0.35)) + p(rect(130, 134, 70, 48, 6), "blue", hi("M136 140H160L140 176H136Z", 0.5)) +
		p(rect(28, 212, 200, 28, 10), "wood") + bone(166, 200, 0.34, -10) +
		[0, 1, 2, 3, 4].map((i) => p(`M${24 + i * 41.6} 40H${65.6 + i * 41.6}V104A20.8 22 0 0 1 ${24 + i * 41.6} 104Z`, i % 2 ? "cream" : "red", sh(`M20 40H240V52H20Z`, 0.1) + hi(`M${28 + i * 41.6} 46h8v60h-8Z`, 0.35))).join("") + p(rect(16, 24, 224, 26, 12), "darkwood", hi(rect(26, 28, 200, 6, 3), 0.35)),
	codes: () => rot(-14, p("M22 72H234V108A22 22 0 0 0 234 152V188H22V152A22 22 0 0 0 22 108Z", "gold", hi("M22 72H234V90H22Z", 0.5) + sh("M22 168H234V188H22Z", 0.18)) + line("M176 84V176", INK, 6, 0.55) .replace("/>", ' stroke-dasharray="1 16"/>') + p(star(104, 130, 5, 46, 21), "red", hi("M60 120L104 84V120Z", 0.35))) ,
	tools: () => rot(38, pick()),
	mounts: () => dinoHead("green", "#D9F7A0") + p("M172 56L190 60L184 142L164 144Z", "red") + line("M176 116C140 128 96 150 60 176", INK, 18) + line("M176 116C140 128 96 150 60 176", "#E8323E", 8) + p(circ(175, 114, 11), "gold", "", 5),
	index: () => rot(-9, p("M196 60h34v26h-34Z", "gold") + p("M196 96h34v26h-34Z", "green") + p("M196 132h34v26h-34Z", "pink") + p("M46 214H200V238H62C44 238 38 222 46 214Z", "bone", line("M56 224H200", INK, 3, 0.4)) + p("M66 20H206V214H60Q40 214 38 232V46Q38 20 66 20Z", "blue", sh("M38 20H66V240H38Z", 0.25) + hi("M78 28H198V38H78Z", 0.45)) + footprint(136, 118, 0.98, "bone", 6)),
	rebirth: () => {
		const arrow = p("M44 146C34 88 74 42 128 40C152 40 172 48 188 62L206 42L216 112L146 104L164 86C152 76 140 74 128 74C94 76 72 104 78 140Z", "purple", hi("M56 120C56 80 88 52 126 50C96 58 70 84 68 124Z", 0.45));
		return arrow + rot(180, arrow.replace(/url\(#purple\)/g, "url(#pink)")) + at(82, 76, 0.36, p(eggShape, "cream", flat(circ(100, 90, 20), "#8CD867") + flat(circ(160, 150, 24), "#8CD867") + hi("M80 100Q96 50 122 44Q100 80 96 120Z", 0.8), 15));
	},
	egg: () => at(26, 0, 0.8, p(eggShape, "cream", flat(circ(92, 98, 20), "orange") + flat(circ(168, 82, 15), "orange") + flat(circ(140, 146, 24), "orange") + flat(circ(192, 150, 16), "orange") + flat(circ(70, 158, 14), "orange") + sh("M150 20C230 90 230 200 128 240H230V20Z", 0.13) + hi("M74 118C80 76 96 50 118 42C102 70 94 96 92 124Z", 0.85), 7)) +
		p("M14 176C40 160 60 168 84 164C112 172 150 158 176 166C200 160 224 166 242 176C240 216 200 240 128 240C56 240 16 216 14 176Z", "straw", line("M30 184L90 204M60 176L50 226M100 176L160 210M150 172L110 230M190 172L170 232M224 180L180 208M20 206L80 230M206 190L226 214", INK, 5, 0.45) + hi("M30 180C80 170 180 170 226 180V186C180 178 80 178 30 186Z", 0.5)),
	daily: () => p(rect(26, 42, 204, 194, 26), "white", sh("M26 214H230V240H26Z", 0.16)) + p("M52 42H204Q230 42 230 68V104H26V68Q26 42 52 42Z", "red", hi("M46 50H206V60H46Z", 0.45)) + [78, 178].map((x) => p(rect(x - 11, 18, 22, 50, 11), "darksteel", hi(rect(x - 6, 22, 5, 38, 2), 0.6))).join("") + footprint(128, 168, 0.92, "green", 6),
	settings: () => gear(),
	cash: () => bill(128, 184, 1.12) + bill(128, 140, 1.12) + bill(128, 94, 1.12),
	strength: () => rot(-32, p(rect(56, 112, 144, 32, 10), "darksteel", hi(rect(60, 117, 136, 7, 3), 0.6)) + [[30, 0], [178, 1]].map(([x]) => p(rect(x, 66, 48, 124, 18), "orange", hi(rect(x + 8, 74, 10, 104, 5), 0.55) + sh(`M${x} 156h48v40h-48Z`, 0.16))).join("") + [8, 222].map((x) => p(rect(x, 90, 28, 76, 12), "red", hi(rect(x + 5, 97, 6, 60, 3), 0.55))).join("")),
	base: () => p("M48 116H208V232H48Z", "cream", sh("M48 116H208V138H48Z", 0.2)) + p("M104 156Q104 144 116 144H140Q152 144 152 156V232H104Z", "wood", hi(rect(110, 152, 8, 76, 3), 0.35)) + flat(circ(142, 192, 5), INK) + p(rect(164, 150, 30, 32, 6), "blue") + p(rect(62, 150, 30, 32, 6), "blue") + p("M128 18L246 118Q236 138 218 128L128 56L38 128Q20 138 10 118Z", "red", hi("M128 26L40 100L128 40L210 104Z", 0.35)) + bone(128, 106, 0.32, 0) + p("M30 232C44 216 56 226 66 218C82 232 92 220 104 232ZM152 232C164 218 176 228 190 218C204 224 214 218 228 232Z", "green", "", 5),
	digsite: () => at(68, -14, 0.88, rot(18, shovel())) + p("M10 236C16 190 60 166 100 164C150 156 226 180 246 236Z", "dirt", sh("M10 214H246V240H10Z", 0.2) + flat(circ(70, 212, 9), "#D79A62") + flat(circ(196, 214, 11), "#D79A62") + flat(circ(140, 196, 7), "#D79A62")) + bone(98, 180, 0.52, -24) ,
	club: () => rot(-45, `<g transform="translate(128 128) scale(1.14)">${p("M100 -20C122 -38 134 0 112 6C126 20 104 44 88 26C70 30 40 18 -60 13C-68 26 -92 28 -96 12C-114 8 -112 -14 -96 -14C-90 -30 -66 -28 -60 -13C40 -18 66 -40 84 -34C92 -44 104 -34 100 -20Z", "bone", sh("M-130 6H130V60H-130Z", 0.13) + hi("M-50 -9L70 -24V-14L-50 -3Z", 0.9))}</g>`) + flat(spark(56, 62, 26), "#FFD84A") + flat(spark(92, 30, 14), "#FFD84A"),
	beartrap: () => p("M18 172C18 108 66 62 128 62C190 62 238 108 238 172L210 172C208 126 172 92 128 92C84 92 48 126 46 172Z", "steel", hi("M34 150C42 104 80 74 128 72V80C86 82 52 110 44 152Z", 0.8)) + [[58, 130, -62], [84, 104, -34], [128, 90, 0], [172, 104, 34], [198, 130, 62]].map(([x, y, a]) => `<g transform="translate(${x} ${y}) rotate(${a})">${p("M-15 0H15L0 44Z", "white", "", 5)}</g>`).join("") + p(rect(8, 164, 240, 40, 18), "darksteel", hi(rect(20, 170, 214, 8, 4), 0.5)) + [58, 104, 152, 198].map((x) => p(`M${x - 14} 166H${x + 14}L${x} 126Z`, "white", "", 5)).join("") + p(circ(128, 190, 24, 18), "red", hi(circ(122, 184, 9, 5), 0.6)),
	tartrap: () => p("M50 48H206C222 90 222 176 206 220H50C34 176 34 90 50 48Z", "wood", sh("M150 40H230V230H150Z", 0.16) + line("M92 48V220M164 48V220", INK, 5, 0.45)) + p("M42 78H214L217 100H39Z", "darksteel") + p("M39 172H217L213 194H43Z", "darksteel") + p("M128 26C178 26 210 36 210 50C210 62 206 66 200 72V104C200 122 178 122 178 104V92C178 80 160 80 160 94V140C160 160 134 160 134 140V100C134 86 114 86 114 100V114C114 130 92 130 92 114V84C88 76 78 78 76 86C74 98 56 96 56 84V72C48 66 46 60 46 50C46 36 78 26 128 26Z", "tar", hi("M70 44C90 34 140 32 176 38C140 38 100 42 76 52Z", 0.4) + hi(circ(147, 132, 5, 9), 0.4)) + p("M20 236C20 220 48 212 72 218C100 208 150 210 170 218C200 210 236 220 236 236Z", "tar", hi("M44 226H110V230H44Z", 0.35)),
	// Sheet B
	meteor: () => p("M244 12C206 20 150 40 112 78L52 128L128 204L178 144C216 106 236 50 244 12Z", "orange", flat("M226 30C186 46 150 70 120 100L80 140L116 176L156 136C186 106 210 70 226 30Z", "gold") + flat("M206 50C176 70 150 90 130 116L104 144L112 152L140 126C166 106 186 80 206 50Z", "#FFF7C2")) + p("M22 150C26 112 62 96 94 104C130 108 158 138 152 174C152 212 116 240 82 234C44 234 14 192 22 150Z", "rock", flat(circ(66, 142, 14, 11), "#43305A") + flat(circ(112, 160, 18, 15), "#43305A") + flat(circ(72, 196, 17, 13), "#43305A") + flat(circ(122, 204, 8), "#43305A") + hi("M34 150C40 126 60 112 84 112C62 120 48 136 44 162Z", 0.4)),
	lock: () => line("M82 122V84C82 24 174 24 174 84V122", INK, 40) + line("M82 122V84C82 24 174 24 174 84V122", "steel", 26) + p(rect(42, 108, 172, 128, 28), "gold", hi(rect(58, 118, 140, 12, 6), 0.6) + sh("M42 208H214V240H42Z", 0.2)) + p("M128 146A20 20 0 0 1 139 182L146 210H110L117 182A20 20 0 0 1 128 146Z", INK, "", 2),
	check: () => p(tick, "green", hi("M40 130L66 104L108 144L192 54L200 62L108 160Z", 0.5), 7),
	gift: () => p(rect(38, 108, 180, 126, 14), "gold", sh("M38 108H218V130H38Z", 0.2)) + p("M104 108H152V234H104Z", "red", hi("M110 108H120V234H110Z", 0.3)) + p(rect(22, 80, 212, 46, 14), "gold", hi(rect(32, 86, 192, 9, 4), 0.6)) + p("M102 80H154V126H102Z", "red", hi("M108 82H118V126H108Z", 0.3)) + p("M126 80C96 84 44 78 46 46C50 12 106 18 126 66Z", "red", sh("M118 74C96 66 72 60 70 48C74 38 98 46 118 74Z", 0.4)) + p("M130 80C160 84 212 78 210 46C206 12 150 18 130 66Z", "red", sh("M138 74C160 66 184 60 186 48C182 38 158 46 138 74Z", 0.4)) + p(rect(108, 52, 40, 36, 12), "red", hi(rect(114, 57, 26, 7, 3), 0.5)),
	fossil: () => p("M40 60C60 26 104 30 134 26C176 22 214 42 222 78C240 112 240 168 214 198C186 236 142 232 104 230C62 232 26 206 24 166C14 126 22 88 40 60Z", "stone", sh("M20 190H240V240H20Z", 0.16) + hi("M46 74C66 44 106 44 134 40C104 52 70 60 54 96Z", 0.5)) + p("M196 134C196 178 164 202 128 202C88 202 60 172 60 136C60 100 88 74 122 74C152 74 174 96 174 126C174 152 154 170 132 170C110 170 94 154 94 134C94 118 106 106 120 106C134 106 142 116 142 128C142 136 136 142 128 142L196 134Z", "bone", line("M128 190V204M94 176L82 188M74 148L60 154M76 114L62 106M98 88L90 76M130 88L134 74M156 104L168 92M164 134H178M160 160L172 172", INK, 5, 0.55)),
	amber: () => p("M80 26H176L236 96L128 238L20 96Z", "amber", flat("M80 26L98 96H20Z", "#FFE58A") + flat("M176 26L158 96H98L80 26Z", "#FFD054") + flat("M98 96H158L128 238Z", "#FFA521") + flat("M158 96H236L128 238Z", "#E56A05") + line("M20 96H236M98 96L80 26M158 96L176 26M98 96L128 238L158 96", INK, 3, 0.35) + hi("M84 34H128L108 60Z", 0.8)) + flat(circ(128, 120, 9, 14), INK) + flat(circ(128, 101, 7), INK) + line("M120 112L100 104M136 112L156 104M120 122L98 128M136 122L158 128M122 132L108 146M134 132L148 146", INK, 5) + `<g opacity=".75">${flat("M124 112L92 86L110 118ZM132 112L164 86L146 118Z", "#FFF3C9")}</g>`,
	clock: () => p(rect(108, 10, 40, 34, 10), "red") + rot(42, p(rect(114, 22, 28, 30, 8), "red"), 128, 140) + p(circ(128, 142, 98), "steel", sh("M20 170H240V250H20Z", 0.16)) + p(circ(128, 142, 74), "white", sh("M50 60H210V100H50Z", 0.1), 5) + line("M128 80V90M128 194V204M66 142H76M180 142H190", INK, 8) + line("M128 142V98M128 142L160 162", INK, 12) + p(circ(128, 142, 10), "red", "", 4),
	trail: () => [["#FF4B55", 0], ["#FF9D2E", 1], ["#FFE14A", 2], ["#54DB5C", 3], ["#3FA5FF", 4], ["#A45BFF", 5]].map(([c, i]) => `<path d="M14 ${226 - i * 5}C70 ${212 - i * 14} 100 ${160 - i * 12} 140 ${110 - i * 6}C166 ${80 - i * 2} 196 ${62 + i * 2} 232 ${54 + i * 13}" fill="none" stroke="${c}" stroke-width="16"/>`).join("") + p(spark(190, 168, 42), "gold", "", 5) + p(spark(66, 78, 34), "cyan", "", 5) + p(spark(128, 214, 24), "pink", "", 5),
	warning: () => p("M128 18Q142 18 150 32L240 196Q250 228 220 232H36Q6 228 16 196L106 32Q114 18 128 18Z", "gold", hi("M128 28L34 200L60 200L136 46Z", 0.45) + sh("M10 210H250V236H10Z", 0.18)) + p(rect(113, 82, 30, 78, 14), INK, "", 1) + flat(circ(128, 190, 16), INK),
	info: () => p(circ(128, 128, 104), "blue", hi("M46 120C50 74 86 44 128 44C94 58 72 86 66 124Z", 0.45) + sh("M20 180H240V240H20Z", 0.16)) + p(rect(110, 112, 36, 82, 14), "white", "", 5) + p(circ(128, 76, 21), "white", "", 5),
	sell: () => rot(12, p("M34 34H130Q142 34 150 42L236 130Q246 142 236 154L154 236Q142 246 130 236L42 150Q34 142 34 130Z", "green", hi("M44 44H128L146 58H56V130L44 118Z", 0.45) + sh("M130 240L240 130V240Z", 0.14)) + p(circ(76, 76, 17), "white", sh(circ(76, 84, 14), 0.3)) + rot(-12, dollar(148, 148, 1.25), 148, 148)),
	feed: () => rot(-40, p("M196 112C214 92 240 102 236 120C254 126 248 152 230 148C218 152 204 146 196 142H150V112Z", "bone", hi("M160 117H216V122H160Z", 0.8)) + p("M168 128C172 168 140 196 98 194C50 194 12 166 14 126C14 86 56 62 98 62C140 62 166 90 168 128Z", "meat", sh("M10 150H180V200H10Z", 0.18) + hi("M36 112C44 88 70 76 98 76C74 86 56 100 48 124Z", 0.45) + line("M110 100C122 108 126 120 126 134", "#FFC08A", 8, 0.7))),
	coins: () => coin(88, 168, 60) + coin(172, 176, 56) + coin(130, 92, 66),
	bag: () => p("M92 78C40 116 18 160 24 196C30 236 74 240 128 240C182 240 226 236 232 196C238 160 216 116 164 78Z", "straw", sh("M20 200H240V244H20Z", 0.18) + hi("M54 176C54 146 74 116 98 98C84 124 76 150 76 182Z", 0.5)) + p("M74 26C92 38 104 22 128 30C152 22 164 38 182 26C186 46 176 62 164 78H92C80 62 70 46 74 26Z", "straw", hi("M86 40Q100 46 110 40L104 70H96Z", 0.5)) + p(rect(82, 68, 92, 22, 11), "red") + dollar(128, 166, 1.2, "#5FE04B"),
	chest: () => p("M22 118H234V222Q234 236 220 236H36Q22 236 22 222Z", "wood", sh("M22 118H234V140H22Z", 0.3) + line("M22 178H234", INK, 5, 0.4)) + p("M30 118C40 92 60 96 74 84C92 100 104 72 126 78C148 68 160 96 180 84C200 88 220 98 226 118Z", "gold", hi("M50 108C70 90 100 90 120 86V96Z", 0.6)) + p(star(86, 90, 4, 24, 13, -45), "cyan", "", 5) + p("M150 66L170 56L190 66L170 96Z", "pink", "", 5) + p("M22 76Q22 20 78 20H178Q234 20 234 76L218 86Q214 54 178 54H78Q42 54 38 86Z", "wood", hi("M44 40Q60 30 80 30H176V36H80Q56 38 44 52Z", 0.45)) + [40, 194].map((x) => p(rect(x, 118, 24, 118, 3), "gold", hi(rect(x + 4, 120, 5, 112, 2), 0.5))).join("") + p(rect(104, 120, 48, 52, 12), "gold", hi(rect(110, 125, 34, 7, 3), 0.6)) + flat(circ(128, 142, 8), INK) + flat("M124 144H132V160H124Z", INK),
	skull: () => p("M70 164L82 160L214 166C232 168 236 184 222 194C190 216 120 218 84 204C66 196 60 176 70 164Z", "bone", sh("M50 190H240V230H50Z", 0.14)) + [98, 122, 146, 170, 194].map((x) => p(`M${x - 9} 170H${x + 9}L${x} 146Z`, "white", "", 4)).join("") +
		p("M22 118C18 66 56 34 100 34C124 34 138 46 154 56C184 58 222 70 240 98C248 114 244 134 230 140L92 146C86 166 72 182 50 184C32 180 34 160 38 150C28 144 23 132 22 118Z", "bone", sh("M10 124H250V200H10Z", 0.13) + hi("M44 86C58 56 84 46 108 48C82 58 66 74 58 100Z", 0.8)) +
		flat("M92 72C112 66 128 80 126 98C122 114 98 116 88 102C80 90 82 76 92 72Z", INK) + flat("M46 104C56 98 68 106 66 122C62 138 48 138 44 126C40 116 40 108 46 104Z", INK) + flat("M148 92C160 84 178 92 180 104C176 114 156 116 148 108C144 102 144 96 148 92Z", INK) + flat(circ(216, 102, 9, 7), INK) +
		[116, 140, 164, 188, 212].map((x) => p(`M${x - 11} 142H${x + 11}L${x} 168Z`, "white", "", 4)).join(""),
	// Sheet C
	music: () => p("M92 52L214 22V166H186V92L120 108V196H92Z", "pink", hi("M98 58L208 30V42L98 70Z", 0.5)) + p(circ(86, 200, 38, 30), "pink", hi(circ(74, 190, 13, 8), 0.6)) + p(circ(180, 172, 38, 30), "pink", hi(circ(168, 162, 13, 8), 0.6)),
	sound: () => p("M20 92H70L134 38V218L70 164H20Z", "blue", hi("M28 98H72L126 54V68L76 110H28Z", 0.5) + sh("M20 146H134V220H20Z", 0.15)) + line("M164 96C182 114 182 142 164 160M194 66C230 100 230 156 194 190", INK, 28) + line("M164 96C182 114 182 142 164 160M194 66C230 100 230 156 194 190", "#FFD84A", 15),
	leaf: () => p("M224 24C120 14 32 62 34 142C34 186 66 212 108 210C190 208 236 126 224 24Z", "green", sh("M224 24C200 130 140 180 60 200L110 230L250 120Z", 0.16) + hi("M60 128C70 80 120 50 180 42C130 60 90 92 74 144Z", 0.4)) + line("M30 236C60 186 110 122 172 78M90 158L88 118M124 122L122 88M112 136L152 142M144 104L180 108", INK, 9),
	drop: () => p("M94 18H162V104H214L128 196L42 104H94Z", "orange", hi("M102 26H114V112H60Z", 0.5)) + p(rect(34, 206, 188, 34, 14), "darksteel", hi(rect(46, 211, 164, 7, 3), 0.5)),
	star: () => p("M128 14L162 86L240 96L182 150L198 230L128 190L58 230L74 150L16 96L94 86Z", "gold", hi("M128 28L98 94L34 102L84 146L104 100L136 92Z", 0.5) + sh("M58 230L128 190L198 230L186 170H70Z", 0.14), 7),
	arrow: () => p("M20 92H124V34L240 128L124 222V164H20Z", "green", hi("M28 100H132V52L150 66V112H28Z", 0.45), 7),
	plus: () => p("M92 26H164V92H230V164H164V230H92V164H26V92H92Z", "green", hi("M100 34H114V106H34V100H100Z", 0.5), 7),
	cross: () => p("M66 22L128 84L190 22L234 66L172 128L234 190L190 234L128 172L66 234L22 190L84 128L22 66Z", "white", sh("M22 190L84 128L172 128L234 190L190 234H66Z", 0.08), 7),
	pen: () => [34, 100, 166].map((x) => p(`M${x} 62L${x + 28} 30L${x + 56} 62V232H${x}Z`, "wood", hi(`M${x + 8} 66L${x + 20} 50V226H${x + 8}Z`, 0.35))).join("") + [88, 160].map((y) => p(rect(12, y, 232, 34, 10), "wood", hi(rect(20, y + 5, 216, 7, 3), 0.35))).join("") + [62, 128, 194].map((x) => flat(circ(x, 105, 5), INK) + flat(circ(x, 177, 5), INK)).join(""),
	speed: () => p(bolt, "gold", hi("M140 34L70 134H120L134 90L104 124Z", 0.6), 7),
	power: () => p(star(128, 128, 11, 118, 76), "red") + p(star(128, 128, 11, 84, 52, -74), "gold", hi(circ(112, 108, 34), 0.35), 5) + flat(star(128, 128, 8, 46, 26), "#fff"),
	trophy: () => line("M60 56H26C26 108 50 130 82 134M196 56H230C230 108 206 130 174 134", INK, 28) + line("M60 56H26C26 108 50 130 82 134M196 56H230C230 108 206 130 174 134", "#FFB21F", 15) + p("M112 150H144V198H112Z", "deepgold") + p("M52 26H204C204 110 184 166 128 166C72 166 52 110 52 26Z", "gold", hi("M66 38H86C86 92 96 126 112 146C78 130 66 90 66 38Z", 0.6)) + p(rect(68, 194, 120, 44, 10), "darkwood", hi(rect(76, 199, 104, 7, 3), 0.35)) + footprint(128, 92, 0.62, "red", 5),
	sparkle: () => p(spark(110, 140, 104), "gold", hi("M110 60Q104 120 40 138Q90 130 110 110Z", 0.7), 7) + p(spark(200, 58, 48), "gold", "", 6),
	bone: () => bone(128, 128, 1.06, -38),
	footprint: () => footprint(128, 132, 1.86, "bone", 7),
	crown: () => p("M20 78L74 128L128 34L182 128L236 78L212 206H44Z", "gold", hi("M34 98L74 136L128 54L134 64L80 158L48 170Z", 0.5) + sh("M44 180H212V210H44Z", 0.14), 7) + p(rect(38, 196, 180, 36, 12), "deepgold", hi(rect(48, 201, 160, 8, 4), 0.5)) + p(circ(128, 212, 13), "red", "", 5) + p(circ(80, 213, 9), "cyan", "", 5) + p(circ(176, 213, 9), "cyan", "", 5) + [[20, 74], [128, 30], [236, 74]].map(([x, y]) => p(circ(x < 40 ? 24 : x > 220 ? 232 : x, y, 15), "red", hi(circ((x < 40 ? 24 : x > 220 ? 232 : x) - 4, y - 5, 5), 0.7), 6)).join(""),
};

// One icon in a 256 cell: a thick soft-cornered outline all the way round, so it reads on any colour.
function cell(name) {
	return `<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 256 256"><defs>${defs}
	<filter id="o" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB">
	<feMorphology in="SourceAlpha" operator="dilate" radius="5" result="d"/><feGaussianBlur in="d" stdDeviation="1.6" result="b"/>
	<feComponentTransfer in="b" result="s"><feFuncA type="linear" slope="6" intercept="-2"/></feComponentTransfer>
	<feFlood flood-color="${INK}"/><feComposite in2="s" operator="in" result="ink"/><feMerge><feMergeNode in="ink"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
	<g transform="translate(128 128) scale(.86) translate(-128 -128)" filter="url(#o)">${ICONS[name]()}</g></svg>`;
}

const names = Object.keys(ICONS);

async function sheets() {
	for (let s = 0; s * 16 < names.length; s++) {
		const parts = [];
		for (let i = 0; i < 16 && s * 16 + i < names.length; i++) {
			const input = await sharp(Buffer.from(cell(names[s * 16 + i]))).resize(256, 256).png().toBuffer();
			parts.push({ input, left: (i % 4) * 256, top: Math.floor(i / 4) * 256 });
		}
		await sharp({ create: { width: 1024, height: 1024, channels: 4, background: { r: 0, g: 0, b: 0, alpha: 0 } } })
			.composite(parts).png({ compressionLevel: 9 }).toFile(path.join(OUT, `icons${s + 1}.png`));
	}
}

const save = (name, svg) => sharp(Buffer.from(svg)).png({ compressionLevel: 9 }).toFile(path.join(OUT, name + ".png"));
const svg = (w, h, body) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><defs>${defs}</defs>${body}</svg>`;

// Blocky grass that hangs over an edge, like the cliffs on the map. Repeats sideways every 512.
async function grass() {
	const bottom = [[0, 44], [36, 66], [70, 50], [102, 78], [150, 56], [184, 72], [214, 48], [262, 80], [300, 58], [332, 74], [372, 48], [410, 68], [452, 54], [484, 44]];
	const top = [[0, 18], [60, 9], [128, 19], [190, 7], [250, 16], [318, 5], [384, 17], [440, 10], [492, 18]];
	// Drawn three times as wide and cropped, so that no line shows where it repeats.
	const run = (steps) => {
		let d = `M-512 ${steps[0][1]}`;
		for (const shift of [-512, 0, 512]) for (const [x, y] of steps) d += `H${x + shift}V${y}`;
		return d + "H1024";
	};
	const back = [];
	for (const shift of [-512, 0, 512]) for (const [x, y] of bottom) back.push([x + shift, y]);
	let area = run(top) + `V${bottom[bottom.length - 1][1]}`;
	for (let i = back.length - 1; i > 0; i--) area += `H${back[i][0]}V${back[i - 1][1]}`;
	area += "H-512Z";
	let studs = "";
	for (let x = 0; x < 512; x += 32) for (let y = 0; y < 96; y += 32) studs += `<rect x="${x + 7}" y="${y + 7}" width="18" height="17" rx="4" fill="#fff" opacity=".2"/><rect x="${x + 7}" y="${y + 22}" width="18" height="4" rx="2" fill="#0B4A12" opacity=".3"/>`;
	await save("grass", svg(512, 88, `<defs><linearGradient id="gg" gradientUnits="userSpaceOnUse" x1="0" y1="4" x2="0" y2="80"><stop offset="0" stop-color="#C6FF4A"/><stop offset=".45" stop-color="#7BE82E"/><stop offset="1" stop-color="#38AD1E"/></linearGradient><clipPath id="gc"><path d="${area}"/></clipPath></defs>
	<path d="${area}" fill="url(#gg)"/><g clip-path="url(#gc)">${studs}<path d="${run(bottom)}" fill="none" stroke="#1F7A17" stroke-width="16" opacity=".45"/><path d="${run(top)}" fill="none" stroke="#E9FF9A" stroke-width="13" opacity=".7"/></g>` + line(run(top), INK, 6) + line(run(bottom), INK, 6)));
}

// White shapes on nothing: laid over panels at low opacity. Repeats both ways.
async function pattern() {
	const w = (s) => s.replace(/url\(#\w+\)/g, "#fff").replace(/stroke="#24130D"/g, 'stroke="none"').replace(new RegExp(INK, "g"), "none");
	const boneW = (x, y, k, a) => `<g transform="translate(${x} ${y}) rotate(${a}) scale(${k})"><path d="${boneShape}" fill="#fff"/></g>`;
	const spiral = (x, y, k) => at(x, y, k, `<path d="M40 4C40 30 20 44 0 44C-24 44 -42 26 -42 2C-42 -20 -24 -36 -4 -36C14 -36 28 -22 28 -4C28 12 16 22 2 22C-10 22 -20 14 -20 2C-20 -8 -12 -14 -4 -14C4 -14 8 -8 8 -2" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round"/>`);
	await save("pattern", svg(256, 256, boneW(64, 62, 0.42, -35) + w(footprint(190, 62, 0.72, "bone")) + spiral(66, 190, 0.78) + boneW(192, 194, 0.42, 40)));
}

async function rays() {
	let s = "";
	for (let i = 0; i < 12; i++) {
		const a = (i * 30 * Math.PI) / 180, b = ((i * 30 + 15) * Math.PI) / 180;
		s += `<path d="M256 256L${256 + Math.cos(a) * 380} ${256 + Math.sin(a) * 380}L${256 + Math.cos(b) * 380} ${256 + Math.sin(b) * 380}Z" fill="#fff"/>`;
	}
	await save("rays", svg(512, 512, `<defs><radialGradient id="r"><stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset=".55" stop-color="#fff" stop-opacity=".7"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient><mask id="m"><rect width="512" height="512" fill="url(#r)"/></mask></defs><g mask="url(#m)">${s}</g>`));
}

// The raised squares of the map's blocks, as light and shadow only.
async function studs() {
	await save("studs", svg(64, 64, `<rect x="13" y="13" width="38" height="38" rx="9" fill="#fff" opacity=".5"/><path d="M13 42V42Q13 51 22 51H42Q51 51 51 42V46Q51 55 42 55H22Q13 55 13 46Z" fill="#000" opacity=".55"/>`));
}

(async () => {
	await sheets();
	await grass();
	await pattern();
	await rays();
	await studs();
	fs.writeFileSync(path.join(OUT, "icons.json"), JSON.stringify(names, null, "\t") + "\n");
	console.log(names.length + " icons");
})();
