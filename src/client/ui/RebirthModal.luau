--!strict
-- Rebirth: what it costs, what it resets and what it gives.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local ToolsModal = require(script.Parent:WaitForChild("ToolsModal"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

local colors = UIKit.Theme.colors
local RebirthModal = {}

local function boosts(rebirths: number): string
	local cash = 1 + rebirths * GameConfig.Rebirth.cashMultPer
	local strength = 1 + rebirths * GameConfig.Rebirth.strengthMultPer
	return `{Format.number(cash)}x cash\n{Format.number(strength)}x strength`
end

function RebirthModal.start()
	local _, content = UIKit.modal("Rebirth", "Rebirth")
	ToolsModal.list(content)
	local heading = ToolsModal.heading(content, 1, "")
	local grid = ToolsModal.grid(content, 2, 220, 124)

	local function info(order: number, title: string, text: string, color: Color3): TextLabel
		local card = UIKit.frame({ LayoutOrder = order, Parent = grid })
		local titleLabel = ToolsModal.line(card, 16, 8, 28, 22)
		titleLabel.Text = title
		titleLabel.TextColor3 = color
		local body = ToolsModal.details(card, 16, 40, 72)
		body.TextColor3 = colors.text
		body.TextYAlignment = Enum.TextYAlignment.Top
		body.Text = text
		return body
	end
	local current = info(1, "Now", "", colors.info)
	local upcoming = info(2, "After rebirth", "", colors.warning)
	info(3, "Resets", "Cash, strength, tools, training level, egg and stash", colors.danger)
	info(4, "You keep", "Dinos, pen slots, mounts, trails, index and used codes", colors.success)

	local bar, costLabel = ToolsModal.bar(content, 3, 0.45)
	local set = ToolsModal.actionButton({
		Position = UDim2.fromScale(0.72, 0.5),
		Size = UDim2.new(0.53, 0, 0, 46),
		Parent = bar,
	}, function()
		UIKit.invoke("Rebirth")
	end, "Reset progress? Tap again")

	ToolsModal.watch("Rebirth", { "cash", "rebirths" }, function()
		local rebirths: number = ClientState.get("rebirths") or 0
		local cash: number = ClientState.get("cash") or 0
		local cost = GameConfig.rebirthCost(rebirths)
		heading.Text = `Rebirths: {rebirths}`
		current.Text = boosts(rebirths)
		upcoming.Text = boosts(rebirths + 1)
		costLabel.Text = `Cost: {Format.cash(cost)}`
		if cash >= cost then
			set("Rebirth", colors.success, true)
		else
			set(`Need {Format.cash(math.ceil(cost - cash))} more`, colors.success, false)
		end
	end)
end

return RebirthModal
