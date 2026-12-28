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

type DayCard = {
	root: Frame,
	border: UIStroke,
	check: ImageLabel,
	veil: Frame,
	heading: TextLabel,
	art: ImageLabel,
	scale: UIScale,
}

local function buildDay(board: Frame, day: number, cash: number): DayCard
	local big = day == LAST
	local root = Widgets.tile({ Name = `Day{day}`, AnchorPoint = CENTER, Parent = board }, Skin.rarity[COLORS[day]])
	-- A stamp belongs inside its card, even when a phone fits only two columns.
	local heading = UIKit.label({
		Name = "Day",
		BackgroundColor3 = colors.bone,
		BackgroundTransparency = 0,
		Position = UDim2.fromOffset(6, 6),
		Size = UDim2.new(1, -12, 0, if big then 38 else 24),
		TextColor3 = colors.textDark,
		TextSize = if big then 30 else 20,
		Parent = root,
		corner = 10,
	})
	local art = UIKit.icon(ICONS[day], {
		Position = UDim2.fromOffset(0, if big then 44 else 30),
		Size = UDim2.new(1, 0, 1, if big then -95 else -65),
		Parent = root,
	})
	UIKit.label({
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -4),
		Size = UDim2.new(1, -12, 0, if big then 46 else 30),
		Text = Format.cash(cash),
		TextColor3 = colors.bone,
		TextSize = if big then 42 else 28,
		ZIndex = 2,
		Parent = root,
		textStroke = 3,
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
		heading = heading,
		art = art,
		scale = scale,
	}
end

function DailyModal.start()
	local _, content = UIKit.modal("Daily", "Daily Rewards")
	Widgets.list(content)
	-- Keep the action above the calendar so short screens can scroll the rewards.
	local board =
		UIKit.frame({ Name = "Days", BackgroundTransparency = 1, LayoutOrder = 1, Parent = content, corner = 0 })
	local cards: { DayCard } = {}
	for day, reward in GameConfig.Daily do
		cards[day] = buildDay(board, day, reward.cash)
	end
	local bar = Widgets.panel({ LayoutOrder = 0, Parent = content }, colors.panel)
	local clock = UIKit.icon("clock", {
		AnchorPoint = CENTER,
		Position = UDim2.new(0, 40, 0.5, 0),
		Size = UDim2.fromOffset(68, 68),
		Parent = bar,
	})
	local status = UIKit.label({
		TextSize = 29,
		TextColor3 = colors.warning,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = bar,
		textStroke = 3,
	})
	local streak = Widgets.details({
		TextColor3 = colors.bone,
		TextSize = 20,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = bar,
	})
	local action = UIKit.frame({ BackgroundTransparency = 1, Parent = bar, corner = 0 })
	local setClaim = Widgets.actionButton({
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(1, 1),
		TextSize = 34,
		Parent = action,
		shine = true,
	}, DailyModal.claim)

	UIKit.onLayout(function()
		local width = UIKit.contentWidth()
		local narrow = width < 390
		local barHeight = if narrow then 134 elseif UIKit.isSmall() then 74 else 94
		bar.Size = UDim2.new(1, 0, 0, barHeight)
		clock.Visible = width >= 520
		local inset = if clock.Visible then 80 else 12
		local textWidth = if narrow then 1 else 0.55
		local half = if narrow then 30 else barHeight / 2
		status.Position = UDim2.fromOffset(inset, 5)
		status.Size = UDim2.new(textWidth, -inset - 10, 0, half - 4)
		streak.Position = UDim2.fromOffset(inset, half)
		streak.Size = UDim2.new(textWidth, -inset - 10, 0, half - 4)
		action.Position = if narrow then UDim2.fromOffset(12, 66) else UDim2.new(0.55, 0, 0, 10)
		action.Size = if narrow then UDim2.new(1, -24, 0, 56) else UDim2.new(0.45, -12, 1, -20)

		local columns = if narrow then 2 else 4
		local rows = if narrow then 4 else 2
		local room = UIKit.contentHeight() - barHeight - rows * GAP
		local rowHeight = math.clamp(room // rows, if narrow then 124 else 66, 210)
		board.Size = UDim2.new(1, 0, 0, rows * rowHeight + (rows - 1) * GAP)
		for day, card in cards do
			-- Day seven spans the last column, or the bottom row on narrow screens.
			local big = day == LAST
			local perRow = if narrow then 2 else 3
			local column = if big and not narrow then 3 else (day - 1) % perRow
			local row = if big and not narrow then 0 else (day - 1) // perRow
			local fraction = if big and narrow then 1 else 1 / columns
			local center = (column + 0.5) * fraction
			local height = if big and not narrow then 2 * rowHeight + GAP else rowHeight
			card.art.Visible = big or rowHeight >= 104
			card.root.Size = UDim2.new(fraction, -GAP * (1 - fraction), 0, height)
			card.root.Position = UDim2.new(center, (center - 0.5) * GAP, 0, height / 2 + row * (rowHeight + GAP))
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
			card.heading.Text = if ready then "TODAY" else `Day {day}`
			card.heading.BackgroundColor3 = if ready then colors.warning else colors.bone
			card.border.Color = if ready then colors.warning else colors.outline
			card.border.Thickness = if ready then 6 else 4
		end
		status.Text = if daily.claimed then `Next in {Format.time(daily.resetIn)}` else "Reward ready!"
		streak.Text = if daily.claimed then `Day {daily.day} of {LAST} claimed` else `Day {daily.day} of {LAST}`
		setClaim(
			if daily.claimed then "Claimed" else `Claim {Format.cash(daily.cash)}`,
			colors.success,
			not daily.claimed
		)
	end, true)
end

return DailyModal
