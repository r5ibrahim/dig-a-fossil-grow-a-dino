// Makes the menu sounds from plain tones, so they are ours to use. Run: node tools/ui/sounds.cjs  (saves assets/ui/*.wav)
const fs = require("fs");
const path = require("path");
const OUT = path.join(__dirname, "../../assets/ui");
const RATE = 44100;

function render(seconds, voices) {
	const n = Math.floor(seconds * RATE), out = new Float64Array(n);
	for (const v of voices) {
		let phase = 0;
		const start = Math.floor((v.at || 0) * RATE), len = Math.floor(v.len * RATE);
		for (let i = 0; i < len && start + i < n; i++) {
			const t = i / len, freq = v.from * Math.pow((v.to || v.from) / v.from, Math.pow(t, v.curve || 1));
			phase += (2 * Math.PI * freq) / RATE;
			const attack = Math.min(1, i / (RATE * (v.attack || 0.003)));
			const tail = Math.min(1, (len - i) / (RATE * 0.004));
			let s = Math.sin(phase);
			for (const [k, a] of v.overtones || []) s += Math.sin(phase * k) * a * Math.exp(-t * 6);
			if (v.noise) s = s * (1 - v.noise) + (Math.random() * 2 - 1) * v.noise;
			out[start + i] += s * v.gain * attack * tail * Math.exp(-t * (v.decay ?? 4));
		}
	}
	return out;
}

function save(name, samples) {
	let peak = 0;
	for (const s of samples) peak = Math.max(peak, Math.abs(s));
	const data = Buffer.alloc(44 + samples.length * 2);
	data.write("RIFF", 0); data.writeUInt32LE(36 + samples.length * 2, 4); data.write("WAVEfmt ", 8);
	data.writeUInt32LE(16, 16); data.writeUInt16LE(1, 20); data.writeUInt16LE(1, 22);
	data.writeUInt32LE(RATE, 24); data.writeUInt32LE(RATE * 2, 28); data.writeUInt16LE(2, 32); data.writeUInt16LE(16, 34);
	data.write("data", 36); data.writeUInt32LE(samples.length * 2, 40);
	samples.forEach((s, i) => data.writeInt16LE(Math.round((s / peak) * 0.85 * 32767), 44 + i * 2));
	fs.writeFileSync(path.join(OUT, name + ".wav"), data);
}

const WOOD = [[4, 0.35], [9.2, 0.12]]; // a marimba-like knock
const BELL = [[2, 0.4], [3.01, 0.25], [5.4, 0.12]];
const note = (at, from, len, gain, overtones = WOOD, decay = 5) => ({ at, from, len, gain, overtones, decay });

save("Hover", render(0.05, [{ from: 1500, to: 1900, len: 0.04, gain: 0.5, decay: 6 }]));
save("Click", render(0.12, [
	{ from: 380, to: 1050, len: 0.07, gain: 1, decay: 3, curve: 0.6, overtones: [[2, 0.25]] },
	{ from: 2400, len: 0.012, gain: 0.35, noise: 0.7, decay: 4 },
]));
save("Open", render(0.26, [
	{ from: 340, to: 820, len: 0.14, gain: 0.8, decay: 2.5, overtones: WOOD },
	{ at: 0.07, from: 680, to: 1240, len: 0.17, gain: 0.7, decay: 4, overtones: WOOD },
]));
save("Close", render(0.18, [{ from: 780, to: 300, len: 0.15, gain: 0.8, decay: 3.5, overtones: WOOD }]));
save("Error", render(0.26, [
	{ from: 230, to: 170, len: 0.11, gain: 1, decay: 2, overtones: [[2, 0.5], [3, 0.35]] },
	{ at: 0.12, from: 190, to: 135, len: 0.13, gain: 1, decay: 2.5, overtones: [[2, 0.5], [3, 0.35]] },
]));
save("Cash", render(0.5, [note(0, 1318.5, 0.12, 0.7, BELL, 3), note(0.075, 1975.5, 0.42, 1, BELL, 5)]));
save("Success", render(0.7, [523.3, 659.3, 784, 1046.5].map((f, i) => note(i * 0.07, f, 0.45, 0.8, WOOD, 5))));
save("Fanfare", render(1.6, [
	...[392, 523.3, 659.3, 784].map((f, i) => note(i * 0.09, f, 0.5, 0.7, WOOD, 4)),
	...[523.3, 659.3, 784, 1046.5, 1568].map((f) => note(0.4, f, 1.15, 0.5, BELL, 4)),
	...[2093, 2637, 3136, 4186].map((f, i) => note(0.55 + i * 0.08, f, 0.4, 0.16, [], 5)),
]));
console.log("sounds saved");
