--!strict
-- Shop overview (tools, mounts, trails, daily reward) and the Codes modal.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local MountsModal = require(script.Parent:WaitForChild("MountsModal"))
local ToolsModal = require(script.Parent:WaitForChild("ToolsModal"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

local colors = UIKit.Theme.colors
local DAY = 86400

local ShopModal = {}

export type Daily = { claimed: boolean, day: number, cash: number, resetIn: number }

-- day is today's reward day (1 to 7), whether or not it is claimed yet. dailyStreak is the last claimed reward day.
function ShopModal.daily(): Daily
	local now = workspace:GetServerTimeNow()
	local today = now // DAY
	local last: number = ClientState.get("dailyLastDay") or 0
	local streak: number = ClientState.get("dailyStreak") or 0
	local claimed = last >= today
	local position = if claimed then math.max(streak, 1) - 1 elseif last == today - 1 then streak else 0
	local day = position % #GameConfig.Daily + 1
	return { claimed = claimed, day = day, cash = GameConfig.Daily[day].cash, resetIn = DAY - now % DAY }
end

local function startShop()
	local _, content = UIKit.modal("Shop", "Shop")
	ToolsModal.list(content)
	local grid = ToolsModal.grid(content, 1, 300, 132)

	local function opener(id: string): () -> ()
		return function()
			UIKit.openModal(id)
		end
	end
	local tools = ToolsModal.itemCard(grid, 1, opener("Tools"))
	local mounts = ToolsModal.itemCard(grid, 2, opener("Mounts"))
	local trails = ToolsModal.itemCard(grid, 3, opener("Mounts"))
	local daily = ToolsModal.itemCard(grid, 4, function()
		UIKit.invoke("ClaimDaily")
	end)
	local codes = ToolsModal.itemCard(grid, 5, opener("Codes"))

	for _, card in { tools, mounts, trails, codes } do
		card.set("Open", colors.base, true)
	end
	local function glyph(card: ToolsModal.Card, text: string, color: Color3)
		card.preview.holder.BackgroundColor3 = color
		UIKit.label({ Size = UDim2.fromScale(1, 1), Text = text, TextSize = 60, Parent = card.preview.holder })
	end
	glyph(trails, "~", colors.dig)
	glyph(daily, "$", colors.cash)
	glyph(codes, "#", colors.info)
	daily.title.Text = "Daily Reward"
	codes.title.Text = "Codes"
	codes.details.Text = "Got a code? Swap it for free rewards."

	ToolsModal.watch("Shop", {
		"ownedTools",
		"equippedTool",
		"ownedMounts",
		"equippedMount",
		"ownedTrails",
		"equippedTrail",
		"dailyLastDay",
		"dailyStreak",
	}, function()
		local tool = GameConfig.tool(ClientState.get("equippedTool") or "") or GameConfig.Tools[1]
		tools.title.Text = tool.name
		tools.details.Text = MountsModal.summary(GameConfig.Tools, ClientState.get("ownedTools") or {})
		tools.preview.show(tool.id, function(library)
			return library.tool(tool.id)
		end)

		local mount = GameConfig.mount(ClientState.get("equippedMount") or "")
		local shownMount = mount or GameConfig.Mounts[1]
		mounts.title.Text = if mount then mount.name else "Mounts"
		mounts.details.Text = MountsModal.summary(GameConfig.Mounts, ClientState.get("ownedMounts") or {})
		mounts.preview.show(shownMount.id, function(library)
			return library.dino(shownMount.archetype, shownMount.color, shownMount.accent, "Mount_" .. shownMount.id)
		end)

		local trail = GameConfig.trail(ClientState.get("equippedTrail") or "")
		trails.title.Text = if trail then trail.name else "Trails"
		trails.details.Text = MountsModal.summary(GameConfig.Trails, ClientState.get("ownedTrails") or {})
		trails.preview.holder.BackgroundColor3 = if trail then trail.colors[1] else colors.dig

		local reward = ShopModal.daily()
		daily.details.Text = if reward.claimed
			then `Day {reward.day} claimed\nNext in {Format.time(reward.resetIn)}`
			else `Day {reward.day} of {#GameConfig.Daily}\n{Format.cash(reward.cash)}`
		daily.set(if reward.claimed then "Claimed" else "Claim", colors.success, not reward.claimed)
	end, true)
end

local function startCodes()
	local _, content = UIKit.modal("Codes", "Codes")
	ToolsModal.list(content)
	ToolsModal.heading(content, 1, "Enter a code")

	local row = UIKit.frame({ LayoutOrder = 2, Size = UDim2.new(1, 0, 0, 84), Parent = content })
	local box = Instance.new("TextBox")
	box.Name = "CodeBox"
	box.BackgroundColor3 = colors.xpTrack
	box.BorderSizePixel = 0
	box.ClearTextOnFocus = false
	box.Font = UIKit.Theme.fonts.heading
	box.PlaceholderColor3 = colors.textMuted
	box.PlaceholderText = "Type here..."
	box.Position = UDim2.fromOffset(14, 14)
	box.Size = UDim2.new(0.65, -24, 1, -28)
	box.Text = ""
	box.TextColor3 = colors.text
	box.TextSize = 26
	box.TextTruncate = Enum.TextTruncate.AtEnd
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 14)
	corner.Parent = box
	box.Parent = row

	local redeeming = false
	local function redeem()
		if redeeming then
			return
		end
		local code = string.sub(string.upper(string.match(box.Text, "^%s*(.-)%s*$") or ""), 1, 32)
		if code == "" then
			UIKit.toast("Type a code first!", "bad")
			return
		end
		redeeming = true
		if UIKit.invoke("RedeemCode", code).ok then
			box.Text = ""
		end
		redeeming = false
	end
	box.FocusLost:Connect(function(enterPressed)
		if enterPressed then
			redeem()
		end
	end)
	local set = ToolsModal.actionButton({
		Position = UDim2.fromScale(0.825, 0.5),
		Size = UDim2.new(0.35, -28, 1, -28),
		Parent = row,
	}, redeem)
	set("Redeem", colors.success, true)
end

function ShopModal.start()
	startShop()
	startCodes()
end

return ShopModal
