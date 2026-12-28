--!strict
-- Incubator: the egg, its hatch chances and the stash that feeds it.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local RarityLook = require(Shared:WaitForChild("RarityLook"))
local Types = require(Shared:WaitForChild("Types"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

local colors = Skin.colors
local CENTER = Vector2.new(0.5, 0.5)
local MAX_POOL = 4 -- dinos that one egg can hatch into
local IncubatorModal = {}

type Odds = { root: Frame, paint: (Color3) -> (), name: TextLabel, chance: TextLabel }

local function startEgg(content: ScrollingFrame): () -> ()
	local panel, paint = Widgets.tile({ LayoutOrder = 1, Parent = content, corner = 20 }, colors.slotEmpty)
	local preview = Widgets.preview({
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.16, 0.5),
		Size = UDim2.fromScale(0.3, 0.98),
		ZIndex = 2,
		Parent = panel,
	})
	local name = UIKit.label({
		FontFace = Skin.fonts.title,
		Position = UDim2.fromScale(0.33, 0.06),
		Size = UDim2.fromScale(0.42, 0.2),
		TextSize = 46,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = panel,
		textStroke = 4.5,
	})
	local tierLabel = Widgets.tag(panel, "", colors.panelInner, {
		Position = UDim2.fromScale(0.86, 0.16),
		Rotation = 0,
		Size = UDim2.fromScale(0.22, 0.17),
		TextSize = 24,
	})
	local mutationTag = Widgets.tag(panel, "", colors.magic, {
		Position = UDim2.fromScale(0.16, 0.9),
		Rotation = -4,
		Size = UDim2.fromScale(0.2, 0.16),
		TextSize = 24,
	})
	local _, setXp = Widgets.bar({
		Position = UDim2.fromScale(0.33, 0.32),
		Size = UDim2.fromScale(0.645, 0.2),
		TextSize = 28,
		Parent = panel,
		corner = 16,
	}, colors.xpFill)
	local setHatch = Widgets.actionButton({
		Position = UDim2.fromScale(0.652, 0.77),
		Size = UDim2.fromScale(0.645, 0.33),
		TextSize = 44,
		Parent = panel,
		corner = 18,
		shine = true,
		stroke = 5,
	}, function()
		UIKit.invoke("HatchEgg")
	end, "This resets your egg! Tap again")

	local chances = UIKit.frame({ BackgroundTransparency = 1, LayoutOrder = 3, Parent = content, corner = 0 })
	local odds: { Odds } = {}
	for index = 1, MAX_POOL do
		local root, paintOdds = Widgets.tile({
			Position = UDim2.new((index - 1) / MAX_POOL, (index - 1) * 14 / MAX_POOL, 0, 0),
			Size = UDim2.new(1 / MAX_POOL, -14 * (MAX_POOL - 1) / MAX_POOL, 1, 0),
			Parent = chances,
		}, colors.slotEmpty)
		odds[index] = {
			root = root,
			paint = paintOdds,
			chance = UIKit.label({
				Position = UDim2.fromScale(0.04, 0.06),
				Size = UDim2.fromScale(0.92, 0.5),
				TextSize = 38,
				Parent = root,
				textStroke = 4,
			}),
			name = UIKit.label({
				Position = UDim2.fromScale(0.04, 0.56),
				Size = UDim2.fromScale(0.92, 0.36),
				TextSize = 21,
				Parent = root,
			}),
		}
	end
	UIKit.onLayout(function()
		local small = UIKit.isSmall()
		panel.Size = UDim2.new(1, 0, 0, if small then 158 else 226)
		chances.Size = UDim2.new(1, 0, 0, if small then 68 else 86)
	end)

	return function()
		local tier: number = math.clamp(ClientState.get("eggTier") or 1, 1, #GameConfig.Eggs)
		local xp: number = ClientState.get("eggXp") or 0
		local mutation: string = ClientState.get("eggMutation") or "Normal"
		local egg = GameConfig.Eggs[tier]
		local maxed = tier >= #GameConfig.Eggs
		local look = RarityLook.egg(tier)
		paint(Widgets.rarityOfRank(if look then look.rank else 1))
		name.Text = egg.name
		tierLabel.Text = `Tier {tier}/{#GameConfig.Eggs}`
		mutationTag.Visible = mutation ~= "Normal"
		mutationTag.Text = mutation
		mutationTag.BackgroundColor3 = Skin.mutation[mutation] or colors.magic
		setXp(
			if maxed then 1 else xp / egg.xpRequired,
			if maxed then "MAX TIER" else `{Format.number(xp)} / {Format.number(egg.xpRequired)} XP to grow`
		)
		preview.show(tostring(tier), function(library)
			return library.egg(tier)
		end)

		local pool = GameConfig.hatchPool(tier)
		local total = 0
		for _, entry in pool do
			total += entry.weight
		end
		table.sort(pool, function(a, b)
			return a.weight > b.weight
		end)
		for index, tile in odds do
			local entry = pool[index]
			tile.root.Visible = entry ~= nil
			if entry then
				local def = GameConfig.DinoById[entry.id]
				tile.name.Text = def.name
				tile.chance.Text = `{Format.number(math.round(entry.weight / total * 1000) / 10)}%`
				tile.paint(Skin.rarity[def.rarity])
			end
		end

		local penned = #(ClientState.get("dinos") or {})
		local slots: number = ClientState.get("penSlots") or GameConfig.Pen.startSlots
		if tier == 1 and xp <= 0 then
			setHatch("Feed me first!", colors.disabled, true, "Dig up fossils and feed them to your egg!")
		elseif penned >= slots then
			setHatch("Pen is full", colors.disabled, true, "Your pen is full! Sell a dino or buy a slot in the Index.")
		else
			setHatch("Hatch!", colors.dig, true)
		end
	end
end

local function startStash(content: ScrollingFrame): () -> ()
	local bar = Widgets.panel({ LayoutOrder = 4, Size = UDim2.new(1, 0, 0, 74), Parent = content }, colors.panelLight)
	UIKit.icon("bag", {
		AnchorPoint = CENTER,
		Position = UDim2.new(0, 40, 0.5, 0),
		Rotation = -6,
		Size = UDim2.fromOffset(88, 88),
		Parent = bar,
	})
	local summary = UIKit.label({
		Position = UDim2.fromOffset(86, 14),
		Size = UDim2.new(0.38, -96, 1, -28),
		TextSize = 32,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = bar,
		textStroke = 3,
	})
	local function bulk(x: number, remote: string, icon: string): Widgets.SetButton
		return Widgets.actionButton({
			Position = UDim2.fromScale(x, 0.5),
			Size = UDim2.new(0.3, -8, 1, -18),
			TextSize = 28,
			Parent = bar,
			icon = icon,
			iconSize = 46,
		}, function()
			UIKit.invoke(remote, "ALL")
		end)
	end
	local setFeedAll, setSellAll = bulk(0.535, "FeedEgg", "feed"), bulk(0.84, "SellItem", "sell")
	local empty = Widgets.details({
		LayoutOrder = 5,
		Size = UDim2.new(1, 0, 0, 54),
		Text = "Your stash is empty. Dig up fossils and carry them back to your base!",
		TextColor3 = colors.textMuted,
		TextSize = 24,
		Parent = content,
	})
	local grid = Widgets.grid(content, 6, 205, 194)
	local rows: { [string]: Frame } = {}
	local multiplier = Widgets.cashMultiplier()

	local function createRow(raw: any): Frame
		local item: Types.LootItem = raw
		local root = Widgets.tile({ Parent = grid }, Skin.mutation[item.mutation] or colors.slotEmpty)
		UIKit.icon(if item.kind == "Amber" then "amber" else "fossil", {
			Position = UDim2.fromOffset(4, 26),
			Size = UDim2.fromOffset(94, 94),
			Parent = root,
		})
		local words = {}
		for _, word in { item.size, item.mutation } do
			if word ~= "Normal" then
				table.insert(words, word)
			end
		end
		table.insert(words, item.kind)
		UIKit.label({
			Position = UDim2.fromOffset(8, 6),
			Size = UDim2.new(1, -16, 0, 28),
			Text = table.concat(words, " "),
			TextSize = 23,
			ZIndex = 2,
			Parent = root,
			textStroke = 3,
		})
		local function value(y: number, text: string, color: Color3)
			UIKit.label({
				Position = UDim2.fromOffset(96, y),
				Size = UDim2.new(1, -104, 0, 30),
				Text = text,
				TextColor3 = color,
				TextSize = 24,
				Parent = root,
				textStroke = 3,
			})
		end
		value(42, `+{Format.number(item.xp)} XP`, Color3.fromHex("#8DF3FF"))
		value(76, Format.cash(item.value * multiplier), colors.cash)
		local function action(x: number, remote: string, text: string, color: Color3)
			local set = Widgets.actionButton({
				Position = UDim2.new(x, 0, 1, -36),
				Size = UDim2.new(0.5, -14, 0, 50),
				TextSize = 26,
				Parent = root,
			}, function()
				UIKit.invoke(remote, item.uid)
			end)
			set(text, color, true)
		end
		action(0.26, "FeedEgg", "Feed", colors.success)
		action(0.74, "SellItem", "Sell", colors.dig)
		return root
	end

	return function()
		local stash: { Types.LootItem } = ClientState.get("stash") or {}
		if multiplier ~= Widgets.cashMultiplier() then
			multiplier = Widgets.cashMultiplier()
			Widgets.syncRows(rows, {}, createRow)
		end
		summary.Text = `Stash {#stash}/{GameConfig.Stash.capacity}`
		setFeedAll("Feed All", colors.success, #stash > 0)
		setSellAll("Sell All", colors.dig, #stash > 0)
		empty.Visible = #stash == 0
		grid.Visible = #stash > 0
		Widgets.syncRows(rows, stash, createRow)
	end
end

function IncubatorModal.start()
	local _, content = UIKit.modal("Incubator", "Incubator")
	Widgets.list(content)
	local renderEgg = startEgg(content)
	Widgets.heading(content, 2, "What can hatch", "egg")
	local renderStash = startStash(content)
	Widgets.watch("Incubator", { "eggTier", "eggXp", "eggMutation", "dinos", "penSlots" }, renderEgg)
	Widgets.watch("Incubator", { "stash", "rebirths" }, renderStash)
end

return IncubatorModal
