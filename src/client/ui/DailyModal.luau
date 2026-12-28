--!strict
-- The seven daily rewards.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

local colors = Skin.colors
local CENTER = Vector2.new(0.5, 0.5)
local DAY = 86400
local GAP = 14
local ICONS = { "cash", "cash", "coins", "coins", "bag", "bag", "chest" }
local COLORS = { "Common", "Uncommon", "Uncommon", "Rare", "Rare", "Epic", "Legendary" }
local LAST = #GameConfig.Daily

local DailyModal = {}

export type Daily = { claimed: boolean, day: number, streak: number, cash: number, resetIn: number }

-- day is today's reward day (1 to 7), whether or not it is claimed yet. dailyStreak is the last claimed reward day.
function DailyModal.today(): Daily
	local now = workspace:GetServerTimeNow()
	local today = now // DAY
	local last: number = ClientState.get("dailyLastDay") or 0
	local streak: number = ClientState.get("dailyStreak") or 0
	local claimed = last >= today
	local position = if claimed then math.max(streak, 1) - 1 elseif last == today - 1 then streak else 0
	local day = position % LAST + 1
	return {
		claimed = claimed,
		day = day,
		streak = if claimed or last == today - 1 then streak else 0,
		cash = GameConfig.Daily[day].cash,
		resetIn = DAY - now % DAY,
	}
end

local claiming = false
function DailyModal.claim()
	if claiming then
		return
	end
	claiming = true
	if UIKit.invoke("ClaimDaily").ok then
		UIKit.sound("Fanfare")
		UIKit.confetti()
	end
	claiming = false
end

type DayCard = { root: Frame, border: UIStroke, check: ImageLabel, veil: Frame, tag: TextLabel, scale: UIScale }

local function buildDay(board: Frame, day: number, cash: number): DayCard
	local big = day == LAST
	local root = Widgets.tile({ Name = `Day{day}`, AnchorPoint = CENTER, Parent = board }, Skin.rarity[COLORS[day]])
	UIKit.label({
		Position = UDim2.fromOffset(6, 5),
		Size = UDim2.new(1, -12, if big then 0.13 else 0.2, 0),
		Text = `Day {day}`,
		TextSize = if big then 40 else 28,
		Parent = root,
		textStroke = 3,
	})
	UIKit.icon(ICONS[day], {
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.5, if big then 0.46 else 0.5),
		Size = UDim2.fromScale(if big then 1.08 else 0.8, if big then 0.62 else 0.66),
		Parent = root,
	})
	UIKit.label({
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -5),
		Size = UDim2.new(1, -12, if big then 0.17 else 0.26, 0),
		Text = Format.cash(cash),
		TextColor3 = colors.cash,
		TextSize = if big then 54 else 36,
		ZIndex = 2,
		Parent = root,
		textStroke = 4,
	})
	local veil = UIKit.frame({
		Name = "Claimed",
		BackgroundColor3 = colors.backdrop,
		BackgroundTransparency = 0.45,
		Size = UDim2.fromScale(1, 1),
		Visible = false,
		ZIndex = 3,
		Parent = root,
		corner = 16,
		stroke = 0,
	})
	local check = UIKit.icon("check", {
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.5, 0.5),
		Rotation = -8,
		Size = UDim2.fromScale(0.75, 0.75),
		ZIndex = 4,
		Parent = root,
		Visible = false,
	})
	local tag = Widgets.tag(root, "TODAY", colors.danger, { Position = UDim2.new(1, -36, 0, 4), Visible = false })
	local tap = Instance.new("TextButton")
	tap.Name = "Tap"
	tap.BackgroundTransparency = 1
	tap.Selectable = false
	tap.Size = UDim2.fromScale(1, 1)
	tap.Text = ""
	tap.ZIndex = 5
	tap.Activated:Connect(function()
		local daily = DailyModal.today()
		if day == daily.day and not daily.claimed then
			DailyModal.claim()
		elseif day > daily.day then
			UIKit.toast(`Come back on day {day}!`, "info")
		end
	end)
	tap.Parent = root
	local scale = Instance.new("UIScale")
	scale.Parent = root
	return {
		root = root,
		border = root:FindFirstChild("Border") :: UIStroke,
		check = check,
		veil = veil,
		tag = tag,
		scale = scale,
	}
end

function DailyModal.start()
	local _, content = UIKit.modal("Daily", "Daily Rewards")
	Widgets.list(content)
	-- Three columns of two, and the last day as tall as both rows.
	local board =
		UIKit.frame({ Name = "Days", BackgroundTransparency = 1, LayoutOrder = 1, Parent = content, corner = 0 })
	local cards: { DayCard } = {}
	for day, reward in GameConfig.Daily do
		cards[day] = buildDay(board, day, reward.cash)
	end
	local bar = Widgets.panel({ LayoutOrder = 2, Parent = content }, colors.panelLight)
	UIKit.icon("clock", {
		AnchorPoint = CENTER,
		Position = UDim2.new(0, 44, 0.5, 0),
		Size = UDim2.fromScale(1.15, 1.15),
		SizeConstraint = Enum.SizeConstraint.RelativeYY,
		Parent = bar,
	})
	local status = UIKit.label({
		Position = UDim2.fromOffset(94, 6),
		Size = UDim2.new(0.55, -100, 0.5, -4),
		TextSize = 28,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = bar,
		textStroke = 3,
	})
	local streak = Widgets.details({
		Position = UDim2.fromScale(0, 0.5) + UDim2.fromOffset(94, 0),
		Size = UDim2.new(0.55, -100, 0.5, -6),
		TextColor3 = colors.textMuted,
		TextSize = 20,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = bar,
	})
	local setClaim = Widgets.actionButton({
		Position = UDim2.fromScale(0.775, 0.5),
		Size = UDim2.new(0.45, -24, 1, -18),
		TextSize = 34,
		Parent = bar,
		shine = true,
	}, DailyModal.claim)

	UIKit.onLayout(function()
		local barHeight = if UIKit.isSmall() then 62 else 86
		-- The claim button stays in view on every screen.
		local rowHeight = math.clamp((UIKit.contentHeight() - barHeight - 2 * GAP) // 2, 78, 196)
		board.Size = UDim2.new(1, 0, 0, 2 * rowHeight + GAP)
		bar.Size = UDim2.new(1, 0, 0, barHeight)
		for day, card in cards do
			local column = if day == LAST then 3 else (day - 1) % 3
			local row = (day - 1) // 3
			local tall = day == LAST
			card.root.Size = UDim2.new(0.25, -GAP * 0.75, 0, if tall then 2 * rowHeight + GAP else rowHeight)
			card.root.Position = UDim2.new(
				(column + 0.5) / 4,
				(column - 1.5) * GAP * 0.25,
				0,
				if tall then rowHeight + GAP / 2 else rowHeight / 2 + row * (rowHeight + GAP)
			)
		end
	end)

	Widgets.watch("Daily", { "dailyLastDay", "dailyStreak" }, function()
		local daily = DailyModal.today()
		for day, card in cards do
			local done = day < daily.day or (day == daily.day and daily.claimed)
			local ready = day == daily.day and not daily.claimed
			if done and not card.check.Visible and day == daily.day then
				card.scale.Scale = 1.15 -- stamped
				UIKit.tween(card.scale, 0.35, { Scale = 1 })
			end
			card.check.Visible, card.veil.Visible = done, done
			card.tag.Visible = ready
			card.border.Color = if ready then colors.warning else colors.outline
			card.border.Thickness = if ready then 6 else 4
		end
		status.Text = if daily.claimed then `Next in {Format.time(daily.resetIn)}` else `Day {daily.day} is ready!`
		streak.Text = if daily.streak > 0
			then `Day {daily.streak} of {LAST} claimed`
			else "Come back every day for more cash"
		setClaim(
			if daily.claimed then "Claimed" else `Claim {Format.cash(daily.cash)}`,
			colors.success,
			not daily.claimed
		)
	end, true)
end

return DailyModal
