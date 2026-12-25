--!strict
-- Personality for DinoAnimator: which special moves each species has, how often it does them, and the pose
-- offsets of each move. Moves write into one shared Offsets record, so posing allocates nothing.
-- SpeciesVfx listens with onCue to fire breath, roar and dust bursts in time with the moves.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("GameConfig"))

export type Cue = "roar" | "breath" | "land" | "flare"
-- Angles are radians; lift and forward are in leg lengths. pitch turns the trunk about the hips, positive is up.
export type Offsets = {
	lift: number,
	forward: number,
	pitch: number,
	yaw: number,
	roll: number,
	headPitch: number,
	headYaw: number,
	headRoll: number,
	jaw: number,
	tail: number,
	tailPitch: number,
	wing: number, -- raises both wings
	arm: number,
	lead: number, -- swings the right front (or right) leg forward
	tuck: number, -- folds every leg back
}
-- still: moves the whole body, so only while standing, and never under a rider.
export type Move = {
	seconds: number,
	still: boolean,
	cue: Cue?,
	cueAt: number,
	pose: (o: Offsets, p: number, t: number, power: number) -> (),
}
export type Style = {
	id: string,
	rank: number,
	tempo: number, -- how fast it breathes and sways
	sway: number, -- how far
	hover: number, -- leg lengths above the ground
	flutter: number, -- extra idle wing beat
	power: number, -- strength of the special moves
	pause: number, -- average seconds between them
	moves: { string },
}

local DinoMoves = {}

local sin, pi = math.sin, math.pi

-- 0 to 1 and back, holding the top between `rise` and `fall`.
local function hold(p: number, rise: number, fall: number): number
	local x = if p < rise then p / rise elseif p > fall then (1 - p) / (1 - fall) else 1
	return x * x * (3 - 2 * x)
end

local MOVES: { [string]: Move } = {
	tailSwish = {
		seconds = 1.6,
		still = false,
		cueAt = 1,
		pose = function(o, p, _, power)
			local env = sin(p * pi)
			o.tail += sin(p * pi * 5) * 0.5 * env * power
			o.tailPitch += 0.15 * env
			o.yaw -= sin(p * pi * 5) * 0.04 * env
		end,
	},
	headToss = {
		seconds = 1.3,
		still = false,
		cueAt = 1,
		pose = function(o, p, _, power)
			local env = sin(p * pi)
			o.headPitch += math.abs(sin(p * pi * 2)) * 0.38 * power
			o.headRoll += sin(p * pi * 4) * 0.22 * env * power
			o.jaw += 0.2 * env
		end,
	},
	stomp = {
		seconds = 1.5,
		still = true,
		cue = "land",
		cueAt = 0.6,
		pose = function(o, p, _, power)
			local up = if p < 0.5 then sin(p * pi) else math.max(1 - (p - 0.5) * 10, 0)
			local jolt = if p > 0.6 then sin((p - 0.6) * 40) * (1 - p) * 0.12 else 0
			o.lead += up * 0.9 * power
			o.roll += up * 0.1 * power
			o.pitch += up * 0.08 + jolt * power
			o.headPitch -= jolt * 1.5
		end,
	},
	roar = {
		seconds = 2.1,
		still = false,
		cue = "roar",
		cueAt = 0.32,
		pose = function(o, p, t, power)
			local env = hold(p, 0.3, 0.8)
			local shake = sin(t * 38) * 0.03 * env
			local windUp = if p < 0.25 then sin(p * 4 * pi) * 0.2 else 0
			o.headPitch += (0.34 * env - windUp) * power
			o.headYaw += shake + sin(p * pi * 3) * 0.16 * env
			o.jaw += 0.6 * env * math.min(power, 1.2)
			o.pitch += 0.09 * env * power
			o.arm += 0.5 * env
			o.tailPitch += 0.18 * env
			o.tail += shake * 2
			o.wing += 0.35 * env
		end,
	},
	breath = {
		seconds = 2.4,
		still = false,
		cue = "breath",
		cueAt = 0.3,
		pose = function(o, p, t, power)
			local env = hold(p, 0.35, 0.85)
			local inhale = if p < 0.3 then sin(p / 0.3 * pi) else 0
			o.headPitch += 0.4 * inhale - 0.06 * env
			o.headYaw += sin((p - 0.3) * pi * 2.4) * 0.35 * env -- sweeps the breath from side to side
			o.jaw += 0.55 * env
			o.pitch += (0.1 * inhale - 0.04 * env) * power
			o.tail += sin(t * 9) * 0.08 * env
		end,
	},
	wingFlare = {
		seconds = 1.8,
		still = false,
		cue = "flare",
		cueAt = 0.3,
		pose = function(o, p, t, power)
			local env = hold(p, 0.3, 0.75)
			o.wing += (0.6 * env + sin(t * 14) * 0.08 * env) * power
			o.headPitch += 0.25 * env
			o.jaw += 0.3 * env
			o.arm += 0.7 * env
			o.pitch += 0.1 * env
		end,
	},
	rearUp = {
		seconds = 2.8,
		still = true,
		cue = "roar",
		cueAt = 0.4,
		pose = function(o, p, t, power)
			local env = hold(p, 0.35, 0.7)
			local landing = if p > 0.88 then sin((p - 0.88) / 0.12 * pi) else 0
			o.pitch += (0.38 * env - 0.05 * landing) * power
			o.headPitch += 0.12 * env - 0.15 * landing
			o.headYaw += sin(t * 34) * 0.025 * env
			o.jaw += 0.55 * env
			o.arm += 0.6 * env + sin(t * 9) * 0.15 * env
			o.lead += sin(t * 9) * 0.3 * env
			o.wing += 0.6 * env
			o.tailPitch -= 0.2 * env
		end,
	},
	pounce = {
		seconds = 1.7,
		still = true,
		cue = "land",
		cueAt = 0.72,
		pose = function(o, p, t, power)
			if p < 0.38 then -- crouch and wiggle
				local env = sin(p / 0.38 * pi / 2)
				o.lift -= 0.16 * env
				o.pitch -= 0.14 * env
				o.tail += sin(t * 22) * 0.22 * env
				o.tailPitch += 0.25 * env
				o.arm += 0.3 * env
			elseif p < 0.72 then -- leap
				local q = (p - 0.38) / 0.34
				local arc = sin(q * pi)
				local launch = math.min(q * 4, 1)
				o.lift += arc * 0.75 * power - 0.16 * (1 - launch)
				o.forward += q * 0.9 * power
				o.pitch += 0.39 * launch - 0.14 - q * 0.5
				o.tailPitch += 0.25 * (1 - q)
				o.tuck += arc * 0.8
				o.arm += 0.3 + arc * 0.9
				o.jaw += arc * 0.5
			else -- land, then hop back to where the server says it stands
				local q = (p - 0.72) / 0.28
				o.forward += (1 - q * q * (3 - 2 * q)) * 0.9 * power
				o.lift += math.abs(sin(q * pi * 2)) * 0.1
				o.pitch -= 0.25 * (1 - q) + sin(q * pi) * 0.05
				o.arm += 0.3 * (1 - q)
				o.headPitch += sin(q * pi) * 0.2
			end
		end,
	},
	pawCharge = {
		seconds = 2.3,
		still = true,
		cue = "land",
		cueAt = 0.3,
		pose = function(o, p, _, power)
			local env = hold(p, 0.18, 0.7)
			o.headPitch -= 0.3 * env
			o.pitch -= 0.07 * env
			o.lead += sin(p * pi * 9) * 0.5 * env * power
			o.tail += sin(p * pi * 6) * 0.25 * env
			if p > 0.7 then -- a short bluff charge
				local q = sin((p - 0.7) / 0.3 * pi)
				o.forward += q * 0.55 * power
				o.headPitch += q * 0.45
			end
		end,
	},
	flapHover = {
		seconds = 3,
		still = true,
		cue = "flare",
		cueAt = 0.15,
		pose = function(o, p, t, power)
			local env = hold(p, 0.25, 0.75)
			o.lift += (1.1 + sin(t * 9) * 0.08) * env * power
			o.wing += sin(t * 13) * 0.6 * env
			o.pitch += 0.16 * env
			o.tuck += 0.7 * env
			o.tailPitch -= 0.2 * env
			o.jaw += 0.25 * env
		end,
	},
	majesty = { -- a titan's long, slow look around the sky
		seconds = 5,
		still = false,
		cue = "flare",
		cueAt = 0.45,
		pose = function(o, p, _, power)
			local env = hold(p, 0.3, 0.7)
			o.headPitch += 0.14 * env * power
			o.headYaw += sin(p * pi * 2) * 0.34 * env
			o.roll += sin(p * pi * 2) * 0.05 * env
			o.tail -= sin(p * pi * 2) * 0.4 * env
			o.tailPitch += 0.16 * env
			o.wing += 0.55 * env
		end,
	},
}
DinoMoves.Moves = MOVES

-- tempo, sway, hover, flutter, moves. Rarer dinos also move more often and more strongly, see style().
type Recipe = { tempo: number, sway: number, hover: number, flutter: number, moves: { string } }
local function recipe(tempo: number, sway: number, hover: number, flutter: number, moves: { string }): Recipe
	return { tempo = tempo, sway = sway, hover = hover, flutter = flutter, moves = moves }
end

local RECIPES: { [string]: Recipe } = {
	PebbleRaptor = recipe(1, 1, 0, 0, { "tailSwish", "headToss" }),
	MossTrike = recipe(0.7, 0.8, 0, 0, { "tailSwish", "headToss" }),
	AmberRaptor = recipe(1.1, 1, 0, 0, { "headToss", "tailSwish" }),
	FernStego = recipe(0.8, 1.3, 0, 0, { "tailSwish", "tailSwish", "headToss" }),
	SwiftRaptor = recipe(1.6, 1.2, 0, 0, { "pounce", "tailSwish", "headToss" }),
	ShieldTrike = recipe(0.9, 1, 0, 0, { "pawCharge", "headToss", "stomp" }),
	SunsetStego = recipe(0.8, 1.4, 0, 0, { "tailSwish", "stomp", "headToss" }),
	SkyPtero = recipe(1.1, 1, 0, 1, { "flapHover", "wingFlare", "headToss" }),
	RiverSpino = recipe(1, 1.5, 0, 0, { "tailSwish", "roar", "breath" }),
	TyrantRex = recipe(0.9, 1, 0, 0, { "roar", "stomp", "headToss", "rearUp" }),
	FrostRex = recipe(0.8, 1, 0, 0, { "breath", "roar", "rearUp", "tailSwish" }),
	MagmaRex = recipe(1.1, 1.1, 0, 0, { "breath", "stomp", "roar", "rearUp" }),
	CrystalSpino = recipe(0.8, 1.6, 0, 0, { "breath", "rearUp", "tailSwish", "roar" }),
	ObsidianTrike = recipe(0.9, 1.1, 0, 0, { "pawCharge", "rearUp", "roar", "stomp" }),
	VoidTitan = recipe(0.45, 1.5, 0.12, 0, { "majesty", "breath", "roar", "rearUp" }),
	AstralPtero = recipe(0.7, 1.2, 0.5, 1.6, { "wingFlare", "flapHover", "majesty", "breath" }),
	MeteorRex = recipe(1, 1.2, 0, 0, { "roar", "stomp", "rearUp", "breath" }),
	CelestialTitan = recipe(0.4, 1.6, 0.25, 1, { "majesty", "wingFlare", "rearUp", "breath" }),
	Mount_Raptor = recipe(1.2, 1, 0, 0, { "tailSwish", "headToss" }),
	Mount_Triceratops = recipe(0.9, 1, 0, 0, { "headToss", "tailSwish", "roar" }),
	Mount_Pterodactyl = recipe(1.1, 1, 0, 1.2, { "wingFlare", "headToss", "roar" }),
	Mount_InfernalRex = recipe(1, 1.2, 0, 0, { "breath", "roar", "tailSwish" }),
}
local PLAIN = recipe(1, 1, 0, 0, { "tailSwish", "headToss" })

local styles: { [string]: Style } = {}
local listeners: { (model: Model, cue: Cue) -> () } = {}

-- "FrostRex" for a pen dino, "Mount_InfernalRex" for a mount (which only carries its colours), or "".
function DinoMoves.speciesOf(model: Instance): string
	local id = model:GetAttribute("DinoId")
	if type(id) == "string" then
		return id
	end
	local color, accent = model:GetAttribute("VfxColor"), model:GetAttribute("VfxAccent")
	if typeof(color) == "Color3" and typeof(accent) == "Color3" then
		for _, def in GameConfig.Mounts do -- RarityLook.mount marks them accent first
			if def.accent:ToHex() == color:ToHex() and def.color:ToHex() == accent:ToHex() then
				return "Mount_" .. def.id
			end
		end
	end
	return ""
end

function DinoMoves.style(id: string, vfxRank: number?): Style
	local style = styles[id]
	if style then
		return style
	end
	local def = GameConfig.DinoById[id]
	local rank = vfxRank or (def and table.find(GameConfig.RarityOrder, def.rarity)) or 1
	local chosen = RECIPES[id] or PLAIN
	local created: Style = {
		id = id,
		rank = rank,
		tempo = chosen.tempo,
		sway = chosen.sway,
		hover = chosen.hover,
		flutter = chosen.flutter,
		power = 0.7 + rank * 0.07,
		pause = 14 - rank * 1.1,
		moves = chosen.moves,
	}
	if id ~= "" then
		styles[id] = created
	end
	return created
end

function DinoMoves.newOffsets(): Offsets
	return {
		lift = 0,
		forward = 0,
		pitch = 0,
		yaw = 0,
		roll = 0,
		headPitch = 0,
		headYaw = 0,
		headRoll = 0,
		jaw = 0,
		tail = 0,
		tailPitch = 0,
		wing = 0,
		arm = 0,
		lead = 0,
		tuck = 0,
	}
end

function DinoMoves.reset(o: Offsets)
	o.lift, o.forward, o.pitch, o.yaw, o.roll = 0, 0, 0, 0, 0
	o.headPitch, o.headYaw, o.headRoll, o.jaw = 0, 0, 0, 0
	o.tail, o.tailPitch, o.wing, o.arm, o.lead, o.tuck = 0, 0, 0, 0, 0, 0
end

-- Fades a whole pose, used when a dino walks off in the middle of a standing move.
function DinoMoves.fade(o: Offsets, amount: number)
	o.lift, o.forward = o.lift * amount, o.forward * amount
	o.pitch, o.yaw, o.roll = o.pitch * amount, o.yaw * amount, o.roll * amount
	o.headPitch, o.headYaw, o.headRoll = o.headPitch * amount, o.headYaw * amount, o.headRoll * amount
	o.jaw, o.wing, o.arm = o.jaw * amount, o.wing * amount, o.arm * amount
	o.tail, o.tailPitch = o.tail * amount, o.tailPitch * amount
	o.lead, o.tuck = o.lead * amount, o.tuck * amount
end

function DinoMoves.onCue(listener: (model: Model, cue: Cue) -> ())
	table.insert(listeners, listener)
end

function DinoMoves.fire(model: Model, cue: Cue)
	for _, listener in listeners do
		task.spawn(listener, model, cue)
	end
end

return DinoMoves
