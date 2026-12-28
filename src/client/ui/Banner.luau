--!strict
-- Carry alert with a drop button, trapped notice, and queued popups for offline earnings and hatches.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local Types = require(Shared:WaitForChild("Types"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

type Line = { text: string, color: Color3?, size: number?, badge: Color3? }
type Popup = {
	title: string,
	color: Color3,
	button: string,
	party: boolean?, -- confetti
	icon: string?, -- shown when there is no model
	seconds: number?, -- closes by itself after this long
	model: ((library: any) -> Model?)?,
	low: boolean?, -- sits at the bottom, clear of what is happening in the world
	lines: { Line },
}

local Banner = {}
local colors = Skin.colors
local player = Players.LocalPlayer
local CENTER = Vector2.new(0.5, 0.5)
local TOP = Vector2.new(0.5, 0)

local function addScale(parent: GuiObject): UIScale
	local scale = Instance.new("UIScale")
	scale.Parent = parent
	return scale
end

local function describe(item: Types.LootItem): string
	local words = {}
	if item.size ~= "Normal" then
		table.insert(words, item.size)
	end
	if item.mutation ~= "Normal" then
		table.insert(words, item.mutation)
	end
	table.insert(words, item.kind)
	return `{table.concat(words, " ")}  •  {Format.cash(item.value)}`
end

-- Carry alert ----------------------------------------------------------------
local function buildCarry(screen: ScreenGui)
	local root = UIKit.frame({
		Name = "StealBanner",
		AnchorPoint = TOP,
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(760, 240),
		Visible = false,
		Parent = screen,
		corner = 0,
	})
	local rootScale = addScale(root)
	local plate = UIKit.frame({
		Name = "Plate",
		AnchorPoint = CENTER,
		Size = UDim2.fromOffset(740, 92),
		Parent = root,
		corner = 30,
		stroke = 6,
	})
	UIKit.shade(plate, Color3.fromHex("#FF6A4D"), Color3.fromHex("#D9142B"))
	UIKit.gloss(plate, 30, 0.35)
	for _, side in { 0, 1 } do
		UIKit.icon("warning", {
			AnchorPoint = CENTER,
			Position = UDim2.new(side, 30 - 60 * side, 0.5, -4),
			Rotation = -10 + 20 * side,
			Size = UDim2.fromOffset(124, 124),
			ZIndex = 2,
			Parent = plate,
		})
	end
	local plateScale = addScale(plate)
	UIKit.label({
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.5, 0.5),
		FontFace = Skin.fonts.title,
		Size = UDim2.new(1, -190, 0, 64),
		Text = "RUN BACK TO BASE!",
		TextSize = 54,
		Parent = plate,
		textStroke = 5,
	})
	local info = UIKit.label({
		Name = "Info",
		AnchorPoint = TOP,
		BackgroundColor3 = colors.panelInner,
		BackgroundTransparency = 0,
		Position = UDim2.new(0.5, 0, 0, 104),
		Size = UDim2.fromOffset(690, 46),
		TextSize = 26,
		Parent = root,
		corner = 23,
		stroke = 5,
	})
	local infoBorder = info:FindFirstChild("Border") :: UIStroke
	local drop = UIKit.button({
		Name = "Drop",
		AnchorPoint = TOP,
		BackgroundColor3 = colors.dig,
		Position = UDim2.new(0.5, 0, 0, 162),
		Text = "Drop",
		TextSize = 36,
		Parent = root,
	}, function()
		Remotes.event("DropCarry"):FireServer()
	end)
	UIKit.onLayout(function(touch, viewport)
		rootScale.Scale = if touch then 0.5 else UIKit.hudScale(viewport)
		-- Touch: nudged right to clear the sidebar grid.
		root.Position = if touch then UDim2.new(0.5, 60, 0, 56) else UDim2.new(0.5, 0, 0, 100 * rootScale.Scale)
		drop.Size = if touch then UDim2.fromOffset(220, 90) else UDim2.fromOffset(180, 56)
	end)

	local token = 0
	local pulses: { Tween } = {}
	local pulseInfo = TweenInfo.new(0.35, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true)

	local function hide()
		token += 1
		root.Visible = false
		for _, tween in pulses do
			tween:Cancel()
		end
		table.clear(pulses)
	end

	local function show(item: Types.LootItem)
		hide()
		local mine = token
		local text = describe(item)
		infoBorder.Color = Skin.mutation[item.mutation] or colors.text
		root.Visible = true
		plateScale.Scale = 1
		plate.Rotation = -1
		plate.Position = UDim2.new(0.5, 0, 0, -120)
		UIKit.tween(plate, 0.35, { Position = UDim2.new(0.5, 0, 0, 48) })
		table.insert(pulses, TweenService:Create(plateScale, pulseInfo, { Scale = 1.04 }))
		table.insert(pulses, TweenService:Create(plate, pulseInfo, { Rotation = 1 }))
		for _, tween in pulses do
			tween:Play()
		end
		task.spawn(function()
			while token == mine do
				local character = player.Character
				if character then
					local distance = math.max(0, GameConfig.World.safeLineZ - character:GetPivot().Position.Z)
					info.Text = `{text}  •  {math.ceil(distance)} studs to Safe Line`
				end
				task.wait(0.2)
			end
		end)
	end

	Remotes.event("CarryChanged").OnClientEvent:Connect(function(userId: number, item: Types.LootItem?)
		if userId ~= player.UserId then
			return
		end
		if item then
			show(item)
		else
			hide()
		end
	end)
end

-- Trapped notice -------------------------------------------------------------
local function buildTrapped(screen: ScreenGui)
	local plate = UIKit.frame({
		Name = "Trapped",
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(440, 92),
		Visible = false,
		Parent = screen,
		corner = 20,
		stroke = 6,
		strokeColor = colors.danger,
	})
	local scale = addScale(plate)
	UIKit.shade(plate, colors.panelLight, colors.panel)
	local picture = UIKit.icon("beartrap", {
		AnchorPoint = CENTER,
		Position = UDim2.new(0, 28, 0.5, -4),
		Rotation = -10,
		Size = UDim2.fromOffset(128, 128),
		ZIndex = 2,
		Parent = plate,
	})
	local title = Widgets.line(plate, 92, 8, 42, 34)
	local track = UIKit.frame({
		BackgroundColor3 = colors.xpTrack,
		Position = UDim2.fromOffset(92, 56),
		Size = UDim2.new(1, -112, 0, 22),
		Parent = plate,
		corner = 11,
		stroke = 3,
	})
	local fill = UIKit.frame({
		BackgroundColor3 = colors.warning,
		Size = UDim2.fromScale(1, 1),
		Parent = track,
		corner = 11,
		stroke = 0,
	})
	local baseScale = 1
	UIKit.onLayout(function(touch, viewport)
		baseScale = if touch then 0.6 else UIKit.hudScale(viewport)
		scale.Scale = baseScale
	end)

	local token = 0
	Remotes.event("Trapped").OnClientEvent:Connect(function(seconds: number, kind: string)
		token += 1
		local mine = token
		title.Text = if kind == "Tar" then "Stuck in tar!" else "Caught in a trap!"
		UIKit.setIcon(picture, if kind == "Tar" then "tartrap" else "beartrap")
		plate.Visible = true
		scale.Scale = baseScale * 0.6
		UIKit.tween(scale, 0.25, { Scale = baseScale })
		fill.Size = UDim2.fromScale(1, 1)
		UIKit.tween(fill, seconds, { Size = UDim2.fromScale(0, 1) }, Enum.EasingStyle.Linear)
		task.wait(seconds)
		if token == mine then
			plate.Visible = false
		end
	end)
	player:GetAttributeChangedSignal("Trapped"):Connect(function()
		if not player:GetAttribute("Trapped") then
			token += 1
			plate.Visible = false
		end
	end)
end

-- Popups, shown one at a time ------------------------------------------------
local popupQueue: { Popup } = {}
local popupOpen = false

local ART = 190 -- height kept for the picture

local function showNext()
	if popupOpen then
		return
	end
	local popup = table.remove(popupQueue, 1)
	if not popup then
		return
	end
	popupOpen = true
	UIKit.holdPrompts("popup", true)
	local pictured = popup.model ~= nil or popup.icon ~= nil
	local top = if pictured then ART + 76 else 70
	local height = top + 96
	for _, line in popup.lines do
		height += (line.size or 24) + 14
	end
	local card = UIKit.frame({
		Name = "Popup",
		Active = true,
		AnchorPoint = if popup.low then Vector2.new(0.5, 1) else CENTER,
		Position = if popup.low then UDim2.new(0.5, 0, 1, -30) else UDim2.fromScale(0.5, 0.52),
		Size = UDim2.fromOffset(480, height),
		Parent = UIKit.screen("Popups", 15),
		corner = 28,
		stroke = 7,
	})
	UIKit.shade(card, UIKit.lighter(popup.color, 0.12), UIKit.darker(popup.color, 0.55))
	local light = UIKit.frame({
		BackgroundTransparency = 1,
		ClipsDescendants = true,
		Position = UDim2.fromOffset(6, 6),
		Size = UDim2.new(1, -12, 1, -12),
		Parent = card,
		corner = 0,
	})
	local rays = Widgets.rays(light, Color3.new(1, 1, 1), {
		ImageTransparency = 0.7,
		Position = UDim2.new(0.5, 0, 0, if pictured then 64 + ART / 2 else height / 2),
		Size = UDim2.fromScale(1.9, 1.9),
	})
	if not GuiService.ReducedMotionEnabled then
		-- Gone together with the card.
		local info = TweenInfo.new(14, Enum.EasingStyle.Linear, Enum.EasingDirection.Out, -1)
		TweenService:Create(rays, info, { Rotation = 360 }):Play()
	end
	local ribbon = UIKit.frame({
		Name = "Ribbon",
		AnchorPoint = CENTER,
		Position = UDim2.new(0.5, 0, 0, 14),
		Size = UDim2.new(1, 44, 0, 76),
		ZIndex = 3,
		Parent = card,
		corner = 22,
		stroke = 6,
	})
	UIKit.shade(ribbon, UIKit.lighter(popup.color, 0.25), UIKit.darker(popup.color, 0.2))
	UIKit.gloss(ribbon, 22, 0.35)
	UIKit.label({
		Name = "Title",
		AnchorPoint = CENTER,
		FontFace = Skin.fonts.title,
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.new(1, -32, 1, -14),
		Text = popup.title,
		TextSize = 50,
		Parent = ribbon,
		textStroke = 5,
	})
	local art: GuiObject? = nil
	if popup.model then
		local build = popup.model
		local preview = Widgets.preview({
			AnchorPoint = CENTER,
			Position = UDim2.new(0.5, 0, 0, 62 + ART / 2),
			Size = UDim2.fromOffset(400, ART + 14),
			ZIndex = 2,
			Parent = card,
		})
		preview.show("popup", build)
		art = preview.holder
	elseif popup.icon then
		art = UIKit.icon(popup.icon, {
			AnchorPoint = CENTER,
			Position = UDim2.new(0.5, 0, 0, 62 + ART / 2),
			Size = UDim2.fromOffset(ART, ART),
			ZIndex = 2,
			Parent = card,
		})
	end
	if art then
		local grow = addScale(art)
		grow.Scale = 0.2
		task.delay(0.12, UIKit.tween, grow, 0.7, { Scale = 1 }, Enum.EasingStyle.Elastic)
	end
	local y = top
	for _, line in popup.lines do
		local size = line.size or 24
		UIKit.label({
			AnchorPoint = TOP,
			BackgroundColor3 = line.badge or colors.panel,
			BackgroundTransparency = if line.badge then 0 else 1,
			Position = UDim2.new(0.5, 0, 0, y),
			Size = UDim2.new(if line.badge then 0.6 else 0.92, 0, 0, size + 10),
			Text = line.text,
			TextColor3 = line.color,
			TextSize = size,
			ZIndex = 2,
			Parent = card,
			corner = 12,
			stroke = if line.badge then 3.5 else 0,
			textStroke = if size > 30 then 4 else 3,
		})
		y += size + 14
	end

	local camera = workspace.CurrentCamera
	local room = if camera then camera.ViewportSize.Y - 130 else 720
	local fit = math.clamp(room * (if popup.low then 0.45 else 1) / height, 0.4, 1.15)
	local scale = addScale(card)
	scale.Scale = fit * 0.3
	UIKit.tween(scale, 0.35, { Scale = fit })
	UIKit.sound("Fanfare")
	if popup.party then
		UIKit.confetti()
	end

	local closed = false
	local function close()
		if closed then
			return
		end
		closed = true
		UIKit.tween(scale, 0.16, { Scale = fit * 0.3 }, Enum.EasingStyle.Back, Enum.EasingDirection.In)
		task.delay(0.16, function()
			card:Destroy()
			popupOpen = false
			UIKit.holdPrompts("popup", false)
			showNext()
		end)
	end
	UIKit.button({
		Name = "Ok",
		AnchorPoint = CENTER,
		Position = UDim2.new(0.5, 0, 1, -48),
		Size = UDim2.fromOffset(260, 68),
		Text = popup.button,
		TextSize = 36,
		ZIndex = 3,
		Parent = card,
		corner = 20,
		shine = true,
		stroke = 5,
	}, close)
	if popup.seconds then
		task.delay(popup.seconds, close)
	end
end

local function queuePopup(popup: Popup)
	table.insert(popupQueue, popup)
	showNext()
end

-- Called by HatchScene when the dino is revealed. onStage: the dino is already standing in the world, so the card
-- stays small and low.
function Banner.showHatch(record: Types.DinoRecord, onStage: boolean)
	local def = GameConfig.DinoById[record.id]
	if not def then
		return
	end
	local lines: { Line } = { { text = def.name, size = 40 } }
	local traits = {}
	if record.size ~= "Normal" then
		table.insert(traits, string.upper(record.size))
	end
	if record.mutation ~= "Normal" then
		table.insert(traits, string.upper(record.mutation))
	end
	if #traits > 0 then
		table.insert(lines, {
			text = table.concat(traits, " "),
			badge = Skin.mutation[record.mutation],
		})
	end
	table.insert(lines, {
		text = `+{Format.cash(GameConfig.dinoIncome(record) * Widgets.cashMultiplier())}/s`,
		color = colors.cash,
		size = 34,
	})
	queuePopup({
		title = `{string.upper(def.rarity)}!`,
		color = Skin.rarity[def.rarity] or colors.panelLight,
		button = "Awesome!",
		seconds = 6,
		low = onStage,
		model = if onStage
			then nil
			else function(library)
				return library.dino(def.archetype, def.color, def.accent, def.id)
			end,
		party = table.find(Skin.rarityOrder, def.rarity) :: number >= 3 or record.mutation ~= "Normal",
		lines = lines,
	})
end

local function onOfflineEarnings(amount: number, seconds: number)
	if amount <= 0 then
		return
	end
	queuePopup({
		title = "WELCOME BACK!",
		color = colors.base,
		button = "Nice!",
		icon = "bag",
		party = true,
		lines = {
			{ text = "Your dinos earned", size = 26 },
			{ text = Format.cash(amount), color = colors.cash, size = 56 },
			{ text = `while you were away for {Format.time(seconds)}`, color = colors.textMuted, size = 22 },
		},
	})
	UIKit.flyCoins()
end

function Banner.start()
	local screen = UIKit.screen("Banner", 5)
	buildCarry(screen)
	buildTrapped(screen)
	Remotes.event("OfflineEarnings").OnClientEvent:Connect(onOfflineEarnings)
end

return Banner
