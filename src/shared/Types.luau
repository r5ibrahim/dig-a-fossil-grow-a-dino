--!strict
-- Shared data contract. Change only with the orchestrator's agreement.

export type Rarity = "Common" | "Uncommon" | "Rare" | "Epic" | "Legendary" | "Mythic" | "Secret" | "Celestial"
export type LootKind = "Fossil" | "Amber"

export type LootItem = {
	uid: string,
	kind: LootKind,
	zone: number,
	mutation: string,
	size: string,
	xp: number,
	value: number,
}

export type DinoRecord = {
	uid: string,
	id: string, -- key into GameConfig.DinoById
	mutation: string,
	size: string,
}

export type PlayerSettings = { music: boolean, sfx: boolean, lowGraphics: boolean }

export type PlayerData = {
	version: number,
	cash: number,
	strength: number,
	rebirths: number,
	equippedTool: string,
	ownedTools: { [string]: boolean },
	eggTier: number,
	eggXp: number, -- XP inside the current tier
	eggMutation: string,
	stash: { LootItem }, -- secured loot waiting to be fed or sold
	dinos: { DinoRecord },
	penSlots: number,
	ownedMounts: { [string]: boolean },
	equippedMount: string, -- "" for none
	ownedTrails: { [string]: boolean },
	equippedTrail: string, -- "" for none
	trainingLevel: number,
	codes: { [string]: boolean },
	dailyLastDay: number, -- UTC day number of the last claim, 0 for never
	dailyStreak: number,
	index: { [string]: { [string]: boolean } }, -- dinoId -> mutation -> discovered
	settings: PlayerSettings,
	lastSeen: number, -- os.time()
}

export type ActionResult = { ok: boolean, message: string? }

export type ZoneDef = {
	id: number,
	name: string,
	strengthReq: number,
	nodeHp: number,
	baseXp: number,
	baseValue: number,
	ground: Color3,
	accent: Color3,
}
export type MutationDef = { id: string, rank: number, mult: number, weight: number, color: Color3 }
export type SizeDef = {
	id: string,
	scale: number, -- dinos and loot
	meteorScale: number,
	hpMult: number,
	xpMult: number,
	valueMult: number,
	weight: number,
}
export type DinoDef = {
	id: string,
	name: string,
	archetype: string,
	rarity: Rarity,
	tier: number,
	cashPerSec: number,
	color: Color3,
	accent: Color3,
}
export type EggDef = { tier: number, name: string, xpRequired: number, color: Color3, accent: Color3 }
export type ToolDef = {
	id: string,
	name: string,
	order: number,
	cost: number,
	power: number,
	strengthGain: number,
	cooldown: number,
}
export type MountDef = {
	id: string,
	name: string,
	archetype: string,
	cost: number,
	rebirths: number,
	speedMult: number,
	strengthMult: number,
	color: Color3,
	accent: Color3,
}
export type TrailDef = {
	id: string,
	name: string,
	cost: number,
	rebirths: number,
	speedMult: number,
	strengthMult: number,
	colors: { Color3 },
}
export type CodeDef = { cash: number, strength: number }

return {}
