--!strict
-- Incubator (egg, hatch odds, stash) and the Daily reward modal.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Types = require(Shared:WaitForChild("Types"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local ShopModal = require(script.Parent:WaitForChild("ShopModal"))
local ToolsModal = require(script.Parent:WaitForChild("ToolsModal"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

local Theme = UIKit.Theme
local colors = Theme.colors
local IncubatorModal = {}

local function oddsText(tier: number): string
	local pool = GameConfig.hatchPool(tier)
	local total = 0
	for _, entry in pool do
		total += entry.weight
	end
	table.sort(pool, function(a, b)
		return a.weight > b.weight
	end)
	local parts = {}
	for _, entry in pool do
		local percent = Format.number(math.round(entry.weight / total * 1000) / 10)
		table.insert(parts, `{GameConfig.DinoById[entry.id].name} {percent}%`)
	end
	return `Hatch odds: {table.concat(parts, ", ")}`
end

local function startEgg(content: ScrollingFrame): () -> ()
	local panel = UIKit.frame({ LayoutOrder = 1, Size = UDim2.new(1, 0, 0, 216), Parent = content })
	local preview =
		ToolsModal.preview({ Position = UDim2.fromOffset(12, 12), Size = UDim2.new(0, 130, 1, -24), Parent = panel })
	local name = ToolsModal.line(panel, 156, 8, 34, 28)
	local tierLabel = ToolsModal.line(panel, 156, 42, 24, 18)
	local track = UIKit.frame({
		BackgroundColor3 = colors.xpTrack,
		Position = UDim2.fromOffset(156, 72),
		Size = UDim2.new(1, -170, 0, 26),
		Parent = panel,
		corner = 10,
		stroke = 3,
	})
	local fill = UIKit.frame({
		BackgroundColor3 = colors.xpFill,
		Size = UDim2.fromScale(0, 1),
		Parent = track,
		corner = 10,
		stroke = 0,
	})
	local xpLabel = UIKit.label({ Size = UDim2.fromScale(1, 1), TextSize = 17, ZIndex = 2, Parent = track })
	local odds = ToolsModal.details(panel, 156, 104, 54)
	local setHatch = ToolsModal.actionButton({
		Position = UDim2.new(0.5, 71, 1, -32),
		Size = UDim2.new(1, -170, 0, 44),
		Parent = panel,
	}, function()
		UIKit.invoke("HatchEgg")
	end, "This resets your egg! Tap again")

	return function()
		local tier: number = math.clamp(ClientState.get("eggTier") or 1, 1, #GameConfig.Eggs)
		local xp: number = ClientState.get("eggXp") or 0
		local mutation: string = ClientState.get("eggMutation") or "Normal"
		local egg = GameConfig.Eggs[tier]
		local maxed = tier >= #GameConfig.Eggs
		name.Text = egg.name
		tierLabel.Text = `Tier {tier}/{#GameConfig.Eggs}   {mutation} mutation`
		tierLabel.TextColor3 = Theme.mutation[mutation] or colors.text
		xpLabel.Text = if maxed then "MAX TIER" else `{Format.number(xp)} / {Format.number(egg.xpRequired)} XP`
		local progress = if maxed then 1 else math.clamp(xp / egg.xpRequired, 0, 1)
		UIKit.tween(fill, 0.3, { Size = UDim2.fromScale(progress, 1) }, Enum.EasingStyle.Quad)
		odds.Text = oddsText(tier)
		preview.show(tostring(tier), function(library)
			return library.egg(tier)
		end)
		local penned = #(ClientState.get("dinos") or {})
		local slots: number = ClientState.get("penSlots") or GameConfig.Pen.startSlots
		if tier == 1 and xp <= 0 then
			setHatch("Feed the egg first", colors.dig, false)
		elseif penned >= slots then
			setHatch("Pen is full", colors.dig, false)
		else
			setHatch("Hatch", colors.dig, true)
		end
	end
end

local function startStash(content: ScrollingFrame): () -> ()
	local bar, summary = ToolsModal.bar(content, 2, 0.34)
	local function bulk(x: number, remote: string): ToolsModal.SetButton
		return ToolsModal.actionButton({
			Position = UDim2.fromScale(x, 0.5),
			Size = UDim2.new(0.32, -12, 0, 46),
			TextSize = 20,
			Parent = bar,
		}, function()
			UIKit.invoke(remote, "ALL")
		end)
	end
	local setFeedAll, setSellAll = bulk(0.5, "FeedEgg"), bulk(0.83, "SellItem")
	local grid = ToolsModal.grid(content, 3, 300, 112)
	local rows: { [string]: Frame } = {}
	local multiplier = ToolsModal.cashMultiplier()

	local function createRow(raw: any): Frame
		local item: Types.LootItem = raw
		local root = UIKit.frame({ Parent = grid })
		UIKit.label({
			BackgroundColor3 = Theme.mutation[item.mutation] or colors.slotEmpty,
			BackgroundTransparency = 0,
			Position = UDim2.fromOffset(10, 10),
			Size = UDim2.fromOffset(44, 44),
			Text = `Z{item.zone}`,
			TextColor3 = Theme.mutationText[item.mutation] or colors.textDark,
			Parent = root,
			corner = 12,
			textStroke = 0,
		})
		local words = {}
		for _, word in { item.size, item.mutation } do
			if word ~= "Normal" then
				table.insert(words, word)
			end
		end
		table.insert(words, item.kind)
		local title = ToolsModal.line(root, 64, 6, 26, 20)
		title.Text = table.concat(words, " ")
		local details = ToolsModal.details(root, 64, 32, 22)
		details.Text = `+{Format.number(item.xp)} XP or {Format.cash(item.value * multiplier)}`
		local function action(x: number, remote: string, text: string, color: Color3)
			local set = ToolsModal.actionButton({
				Position = UDim2.new(x, 0, 1, -29),
				Size = UDim2.new(0.5, -18, 0, 38),
				TextSize = 19,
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
		if multiplier ~= ToolsModal.cashMultiplier() then
			multiplier = ToolsModal.cashMultiplier()
			ToolsModal.syncRows(rows, {}, createRow)
		end
		summary.Text = `Stash {#stash}/{GameConfig.Stash.capacity}`
		setFeedAll("Feed All", colors.success, #stash > 0)
		setSellAll("Sell All", colors.dig, #stash > 0)
		ToolsModal.syncRows(rows, stash, createRow)
	end
end

local function startDaily()
	local _, content = UIKit.modal("Daily", "Daily Reward")
	ToolsModal.list(content)
	local grid = ToolsModal.grid(content, 1, 118, 112)
	local cards: { { border: UIStroke, state: TextLabel } } = {}
	for day, reward in GameConfig.Daily do
		local root = UIKit.frame({ LayoutOrder = day, Parent = grid })
		local function centred(y: number, height: number, textSize: number, text: string): TextLabel
			return UIKit.label({
				Position = UDim2.fromOffset(6, y),
				Size = UDim2.new(1, -12, 0, height),
				Text = text,
				TextSize = textSize,
				Parent = root,
			})
		end
		centred(8, 26, 20, `Day {day}`)
		local amount = centred(38, 34, 26, Format.cash(reward.cash))
		amount.TextColor3 = colors.cash
		cards[day] = { border = root:FindFirstChild("Border") :: UIStroke, state = centred(78, 24, 16, "") }
	end
	local bar, status = ToolsModal.bar(content, 2, 0.5)
	local setClaim = ToolsModal.actionButton({
		Position = UDim2.fromScale(0.76, 0.5),
		Size = UDim2.new(0.45, 0, 0, 46),
		Parent = bar,
	}, function()
		UIKit.invoke("ClaimDaily")
	end)
	ToolsModal.watch("Daily", { "dailyLastDay", "dailyStreak" }, function()
		local daily = ShopModal.daily()
		for day, card in cards do
			local done = day < daily.day or (day == daily.day and daily.claimed)
			card.state.Text = if done then "Claimed" elseif day == daily.day then "Today" else ""
			card.border.Color = if done
				then colors.success
				elseif day == daily.day then colors.warning
				else colors.outline
		end
		status.Text = if daily.claimed then `Next in {Format.time(daily.resetIn)}` else `Day {daily.day} is ready!`
		setClaim(
			if daily.claimed then "Claimed" else `Claim {Format.cash(daily.cash)}`,
			colors.success,
			not daily.claimed
		)
	end, true)
end

function IncubatorModal.start()
	local _, content = UIKit.modal("Incubator", "Incubator")
	ToolsModal.list(content)
	local renderEgg = startEgg(content)
	local renderStash = startStash(content)
	ToolsModal.watch("Incubator", { "eggTier", "eggXp", "eggMutation", "dinos", "penSlots" }, renderEgg)
	ToolsModal.watch("Incubator", { "stash", "rebirths" }, renderStash)
	startDaily()
end

return IncubatorModal
