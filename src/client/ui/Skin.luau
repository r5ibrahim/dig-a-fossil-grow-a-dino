--!strict
-- The look of the UI in one place: pictures, fonts, colours and the list of menus. See docs/ui-redesign/STYLE.md.
-- The pictures are drawn by tools/ui/art.cjs; after a change, upload them again and put the new ids here.
local hex = Color3.fromHex

export type Menu = { title: string, label: string, icon: string, color: Color3, group: string? }

local Skin = {}

Skin.images = {
	icons = { "", "", "" }, -- assets/ui/icons1.png to icons3.png
	grass = "",
	pattern = "",
	rays = "",
	studs = "",
}

-- In the order of assets/ui/icons.json: 16 to a sheet, 4 by 4.
local ICON_NAMES = {
	"shop",
	"codes",
	"tools",
	"mounts",
	"index",
	"rebirth",
	"egg",
	"daily",
	"settings",
	"cash",
	"strength",
	"base",
	"digsite",
	"club",
	"beartrap",
	"tartrap",
	"meteor",
	"lock",
	"check",
	"gift",
	"fossil",
	"amber",
	"clock",
	"trail",
	"warning",
	"info",
	"sell",
	"feed",
	"coins",
	"bag",
	"chest",
	"skull",
	"music",
	"sound",
	"leaf",
	"drop",
	"star",
	"arrow",
	"plus",
	"cross",
	"pen",
	"speed",
	"power",
	"trophy",
	"sparkle",
	"bone",
	"footprint",
	"crown",
}
local CELL = 256
local iconIndex: { [string]: number } = {}
for index, name in ICON_NAMES do
	iconIndex[name] = index - 1
end

-- Shown in place of an icon whose sheet above has no id yet.
Skin.standIns = {
	shop = "🛒",
	codes = "🎟️",
	tools = "⛏️",
	mounts = "🦖",
	index = "📖",
	rebirth = "🔄",
	egg = "🥚",
	daily = "📅",
	settings = "⚙️",
	cash = "💵",
	strength = "💪",
	base = "🏠",
	digsite = "🌋",
	club = "🦴",
	beartrap = "⛓️",
	tartrap = "🛢️",
	meteor = "☄️",
	lock = "🔒",
	check = "✅",
	gift = "🎁",
	fossil = "🐚",
	amber = "🔶",
	clock = "⏰",
	trail = "🌈",
	warning = "⚠️",
	info = "ℹ️",
	sell = "💰",
	feed = "🍖",
	coins = "💸",
	bag = "💰",
	chest = "🧰",
	skull = "💀",
	music = "🎵",
	sound = "🔊",
	leaf = "🌿",
	drop = "💧",
	star = "⭐",
	arrow = "➡️",
	plus = "+",
	cross = "X",
	pen = "🦕",
	speed = "💨",
	power = "⚡",
	trophy = "🏆",
	sparkle = "✨",
	bone = "🦴",
	footprint = "🐾",
	crown = "👑",
} :: { [string]: string }

-- The sheet and the corner of an icon's cell in it.
function Skin.icon(name: string): (string, Vector2, Vector2)
	local index = iconIndex[name]
	if not index then
		warn(`[Skin] no icon named {name}`)
		index = iconIndex.info
	end
	local cell = index % 16
	return Skin.images.icons[index // 16 + 1], Vector2.new(cell % 4, cell // 4) * CELL, Vector2.new(CELL, CELL)
end

-- FredokaOne is the rounded face that most cartoon simulators use. Nunito stays readable in sentences.
Skin.fonts = {
	title = Font.new("rbxasset://fonts/families/LuckiestGuy.json"),
	heading = Font.new("rbxasset://fonts/families/FredokaOne.json"),
	body = Font.new("rbxasset://fonts/families/Nunito.json", Enum.FontWeight.Heavy),
}

Skin.colors = {
	outline = hex("#24130D"),
	text = hex("#FFFFFF"),
	textDark = hex("#3A1E10"),
	textMuted = hex("#F3DDB8"), -- sand
	bone = hex("#FFF4D6"),
	panel = hex("#6E4126"), -- dirt, from light to deep
	panelInner = hex("#432515"),
	panelLight = hex("#A3683A"),
	slotEmpty = hex("#83502E"),
	backdrop = hex("#120904"),
	cash = hex("#7CFF4F"),
	strength = hex("#FF9B45"),
	base = hex("#2EA6FF"),
	dig = hex("#FF9F1C"),
	success = hex("#4FD61F"),
	danger = hex("#FF3347"),
	warning = hex("#FFD02B"),
	info = hex("#2EA6FF"),
	magic = hex("#A64BFF"),
	disabled = hex("#A59383"),
	xpTrack = hex("#2B160C"),
	xpFill = hex("#28D9E8"),
}

Skin.rarity = {
	Common = hex("#B9B0A4"),
	Uncommon = hex("#46CF4B"),
	Rare = hex("#2D97FF"),
	Epic = hex("#A347FF"),
	Legendary = hex("#FFA60D"),
	Mythic = hex("#FF3B6B"),
	Secret = hex("#3A3350"),
	Celestial = hex("#35D6E8"),
} :: { [string]: Color3 }
Skin.rarityOrder = { "Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic", "Secret", "Celestial" }
Skin.mutation = {
	Normal = hex("#D9C6A8"),
	Gold = hex("#FFC916"),
	Diamond = hex("#5FDFFF"),
	Magma = hex("#FF5A1F"),
	Frozen = hex("#6FB9FF"),
	Void = hex("#7A2BD6"),
	Astral = hex("#FF6FE3"),
	Divine = hex("#FFE88A"),
	Galaxy = hex("#5647FF"),
} :: { [string]: Color3 }

-- Every menu. Menus of one group are shown as tabs beside the window.
Skin.menus = {
	Guide = { title = "Field Guide", label = "Guide", icon = "bag", color = hex("#0FA99F") },
	Shop = { title = "Fossil Shop", label = "Shop", icon = "shop", color = hex("#F0442E"), group = "shop" },
	Tools = { title = "Dig Tools", label = "Tools", icon = "tools", color = hex("#FF8F1A"), group = "shop" },
	Mounts = { title = "Mounts & Trails", label = "Mounts", icon = "mounts", color = hex("#17B890"), group = "shop" },
	Incubator = { title = "Incubator", label = "Egg", icon = "egg", color = hex("#FF7A2E"), group = "dino" },
	Index = { title = "Dino Index", label = "Index", icon = "index", color = hex("#2186F0"), group = "dino" },
	Rebirth = { title = "Rebirth", label = "Rebirth", icon = "rebirth", color = hex("#9238F0"), group = "dino" },
	Daily = { title = "Daily Rewards", label = "Daily", icon = "daily", color = hex("#F03A6E"), group = "gifts" },
	Codes = { title = "Codes", label = "Codes", icon = "codes", color = hex("#F2A20C"), group = "gifts" },
	Settings = { title = "Settings", label = "Settings", icon = "settings", color = hex("#64789C") },
} :: { [string]: Menu }
Skin.menuOrder = { "Shop", "Tools", "Incubator", "Index", "Mounts", "Rebirth", "Daily", "Codes", "Settings" }

return Skin
