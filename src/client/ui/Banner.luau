--!strict
-- Carry alert with a drop button, trapped notice, and queued popups for offline earnings and hatches.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local Types = require(Shared:WaitForChild("Types"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

type Line = { text: string, color: Color3?, size: number?, badge: Color3?, stroke: number? }
type Popup = {
	title: string,
	color: Color3,
	titleColor: Color3?,
	button: string,
	seconds: number?, -- closes by itself after this long
	model: (() -> Model?)?,
	low: boolean?, -- sits at the bottom, clear of what is happening in the world
	lines: { Line },
}

local Banner = {}
local Theme = UIKit.Theme
local colors = Theme.colors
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
		BackgroundColor3 = colors.danger,
		Size = UDim2.fromOffset(760, 96),
		Parent = root,
		corner = 24,
		stroke = 6,
	})
	local plateScale = addScale(plate)
	UIKit.label({
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.new(1, -32, 0, 60),
		Text = "RUN BACK TO BASE!",
		TextSize = 48,
		Parent = plate,
		textStroke = 4,
	})
	local info = UIKit.label({
		Name = "Info",
		AnchorPoint = TOP,
		BackgroundColor3 = colors.outline,
		BackgroundTransparency = 0,
		Font = Theme.fonts.body,
		Position = UDim2.new(0.5, 0, 0, 106),
		Size = UDim2.fromOffset(660, 44),
		TextSize = 24,
		Parent = root,
		corner = 22,
		stroke = 5,
		textStroke = 0,
	})
	local infoBorder = info:FindFirstChild("Border") :: UIStroke
	local drop = UIKit.button({
		Name = "Drop",
		AnchorPoint = TOP,
		BackgroundColor3 = colors.dig,
		Position = UDim2.new(0.5, 0, 0, 162),
		Text = "DROP",
		TextSize = 34,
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
		infoBorder.Color = Theme.mutation[item.mutation] or colors.text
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
		Position = UDim2.fromScale(0.5, 0.64),
		Size = UDim2.fromOffset(420, 92),
		Visible = false,
		Parent = screen,
		corner = 20,
		stroke = 6,
		strokeColor = colors.danger,
	})
	local scale = addScale(plate)
	local title = UIKit.label({
		Position = UDim2.fromOffset(12, 8),
		Size = UDim2.new(1, -24, 0, 42),
		TextSize = 34,
		Parent = plate,
		textStroke = 3,
	})
	local track = UIKit.frame({
		BackgroundColor3 = colors.xpTrack,
		Position = UDim2.fromOffset(20, 58),
		Size = UDim2.new(1, -40, 0, 20),
		Parent = plate,
		corner = 10,
		stroke = 3,
	})
	local fill = UIKit.frame({
		BackgroundColor3 = colors.warning,
		Size = UDim2.fromScale(1, 1),
		Parent = track,
		corner = 10,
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
		title.Text = if kind == "Tar" then "STUCK IN TAR!" else "CAUGHT IN A TRAP!"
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

local function addViewport(parent: Frame, build: () -> Model?)
	local ok, model = pcall(build)
	if not ok or not model then
		return
	end
	local view = Instance.new("ViewportFrame")
	view.Name = "Portrait"
	view.AnchorPoint = TOP
	view.BackgroundTransparency = 1
	view.Position = UDim2.new(0.5, 0, 0, 72)
	view.Size = UDim2.fromOffset(300, 170)
	view.Ambient = Color3.fromRGB(190, 190, 200)
	view.LightColor = Color3.new(1, 1, 1)
	local bounds, size = model:GetBoundingBox()
	local camera = Instance.new("Camera")
	camera.FieldOfView = 35
	-- Models face -Z, so the camera sits in front of them and a little to the side.
	local eye = bounds.Position + Vector3.new(0.7, 0.35, -1).Unit * (size.Magnitude * 1.5)
	camera.CFrame = CFrame.lookAt(eye, bounds.Position)
	camera.Parent = view
	view.CurrentCamera = camera
	model.Parent = view
	view.Parent = parent
end

local function showNext()
	if popupOpen then
		return
	end
	local popup = table.remove(popupQueue, 1)
	if not popup then
		return
	end
	popupOpen = true
	local top = if popup.model then 246 else 88
	local height = top + 96
	for _, line in popup.lines do
		height += (line.size or 24) + 16
	end
	local card = UIKit.frame({
		Name = "Popup",
		Active = true,
		AnchorPoint = if popup.low then Vector2.new(0.5, 1) else CENTER,
		Position = if popup.low then UDim2.new(0.5, 0, 1, -24) else UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(460, height),
		Parent = UIKit.screen("Popups", 15),
		corner = 24,
		stroke = 6,
		strokeColor = popup.color,
	})
	UIKit.label({
		Name = "Title",
		BackgroundColor3 = popup.color,
		BackgroundTransparency = 0,
		Size = UDim2.new(1, 0, 0, 64),
		Text = popup.title,
		TextColor3 = popup.titleColor,
		TextSize = 36,
		Parent = card,
		corner = 20,
		textStroke = if popup.titleColor == colors.textDark then 0 else 4,
	})
	if popup.model then
		addViewport(card, popup.model)
	end
	local y = top
	for _, line in popup.lines do
		local size = line.size or 24
		UIKit.label({
			AnchorPoint = TOP,
			BackgroundColor3 = line.badge or colors.panel,
			BackgroundTransparency = if line.badge then 0 else 1,
			Position = UDim2.new(0.5, 0, 0, y),
			Size = UDim2.new(if line.badge then 0.5 else 0.92, 0, 0, size + 10),
			Text = line.text,
			TextColor3 = line.color,
			TextSize = size,
			Parent = card,
			corner = 10,
			textStroke = line.stroke,
		})
		y += size + 16
	end

	local camera = workspace.CurrentCamera
	local room = if camera then camera.ViewportSize.Y - 80 else 720
	local fit = math.clamp(room * (if popup.low then 0.45 else 1) / height, 0.4, 1)
	local scale = addScale(card)
	scale.Scale = fit * 0.5
	UIKit.tween(scale, 0.3, { Scale = fit })

	local closed = false
	local function close()
		if closed then
			return
		end
		closed = true
		UIKit.tween(scale, 0.15, { Scale = fit * 0.5 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		task.delay(0.15, function()
			card:Destroy()
			popupOpen = false
			showNext()
		end)
	end
	UIKit.button({
		Name = "Ok",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -18),
		Size = UDim2.fromOffset(240, 64),
		Text = popup.button,
		TextSize = 30,
		Parent = card,
	}, close)
	if popup.seconds then
		task.delay(popup.seconds, close)
	end
end

local function queuePopup(popup: Popup)
	table.insert(popupQueue, popup)
	showNext()
end

local function dinoModel(def: Types.DinoDef): Model?
	local assets = Shared:FindFirstChild("assets")
	local module = assets and assets:FindFirstChild("AssetLibrary")
	if not module then
		return nil
	end
	return (require :: any)(module).dino(def.archetype, def.color, def.accent, def.id)
end

-- Called by HatchScene when the dino is revealed. onStage: the dino is already standing in the world, so the card
-- stays small and low.
function Banner.showHatch(record: Types.DinoRecord, onStage: boolean)
	local def = GameConfig.DinoById[record.id]
	if not def then
		return
	end
	local rarityColor = Theme.rarity[def.rarity] or colors.panelLight
	local rarityText = Theme.rarityText[def.rarity] or colors.text
	local lines: { Line } = { { text = def.name, size = 36, stroke = 3 } }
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
			badge = Theme.mutation[record.mutation],
			color = Theme.mutationText[record.mutation] or colors.textDark,
			stroke = 0,
		})
	end
	table.insert(lines, { text = `${Format.number(GameConfig.dinoIncome(record))}/s`, color = colors.cash, size = 30 })
	queuePopup({
		title = `{string.upper(def.rarity)}!`,
		color = rarityColor,
		titleColor = rarityText,
		button = "AWESOME!",
		seconds = 6,
		low = onStage,
		model = if onStage
			then nil
			else function()
				return dinoModel(def)
			end,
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
		titleColor = colors.text,
		button = "NICE!",
		lines = {
			{ text = "Your dinos earned", size = 26 },
			{ text = Format.cash(amount), color = colors.cash, size = 48, stroke = 4 },
			{ text = `while you were away for {Format.time(seconds)}`, color = colors.textMuted, size = 20 },
		},
	})
end

function Banner.start()
	local screen = UIKit.screen("Banner", 5)
	buildCarry(screen)
	buildTrapped(screen)
	Remotes.event("OfflineEarnings").OnClientEvent:Connect(onOfflineEarnings)
end

return Banner
