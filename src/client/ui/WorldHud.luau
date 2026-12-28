--!strict
-- Boss event bar and the countdown to the next meteor. Bottom right on desktop, right edge on touch.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

type BossState = { active: boolean, hp: number, maxHp: number, endsAt: number, nextAt: number }

local CENTER = Vector2.new(0.5, 0.5)
local WorldHud = {}
local colors = Skin.colors
local METEOR = Color3.fromHex("#E8452E")

function WorldHud.start()
	local root = UIKit.frame({
		Name = "Boss",
		Size = UDim2.fromOffset(330, 92),
		Visible = false,
		Parent = UIKit.screen("WorldHud", 1),
		corner = 18,
		stroke = 5,
	})
	local scale = Instance.new("UIScale")
	scale.Parent = root
	UIKit.shade(root, colors.panelLight, colors.panel)
	UIKit.icon("meteor", {
		AnchorPoint = CENTER,
		Position = UDim2.new(0, 36, 0.5, 0),
		Size = UDim2.fromOffset(112, 112),
		Parent = root,
	})
	local title = Widgets.line(root, 92, 8, 30, 24)
	title.Name = "Title"
	local track, setHealth = Widgets.bar({
		Name = "Health",
		Position = UDim2.fromOffset(92, 44),
		Size = UDim2.new(1, -108, 0, 34),
		Parent = root,
	}, colors.danger)
	local countdown = Widgets.line(root, 92, 38, 44, 42)
	countdown.Name = "Countdown"
	countdown.TextColor3 = colors.warning

	local state: BossState? = nil
	local wasActive = false
	local modalOpen, baseScale = false, 1

	local function render()
		local current = state
		-- Phones have no room for this next to a modal or the escape banner.
		local covered = modalOpen or Players.LocalPlayer:GetAttribute("Carrying") == true
		if not current or covered then
			root.Visible = false
			return
		end
		local now = workspace:GetServerTimeNow()
		root.Visible = current.active or current.nextAt > 0
		track.Visible = current.active
		countdown.Visible = not current.active
		if current.active then
			title.Text = `Meteor Fossil  {Format.time(current.endsAt - now)}`
		else
			title.Text = "Next meteor"
			countdown.Text = if current.nextAt > now then Format.time(current.nextAt - now) else "Incoming!"
		end
	end

	Remotes.event("BossState").OnClientEvent:Connect(function(new: BossState)
		state = new
		setHealth(new.hp / math.max(new.maxHp, 1), `{Format.number(math.ceil(new.hp))} / {Format.number(new.maxHp)}`)
		if new.active and not wasActive then
			scale.Scale = baseScale * 1.3
			UIKit.tween(scale, 0.5, { Scale = baseScale })
		end
		if new.active ~= wasActive then
			wasActive = new.active
			local color = if new.active then METEOR else colors.panelLight
			UIKit.shade(root, UIKit.lighter(color, 0.1), if new.active then UIKit.darker(color, 0.35) else colors.panel)
		end
		render()
	end)
	UIKit.onLayout(function(touch, viewport)
		baseScale = if touch then math.min(0.55, (viewport.X - 160) / 360) else UIKit.hudScale(viewport)
		scale.Scale = baseScale
		root.AnchorPoint = if touch then Vector2.new(1, 0) else Vector2.new(1, 1)
		root.Position = if touch
			then UDim2.new(1, -8, 0, if viewport.X < 540 then 112 else 60)
			else UDim2.new(1, -20 * baseScale, 1, -16)
		render()
	end)
	UIKit.onModalChanged(function(openId)
		modalOpen = openId ~= nil
		render()
	end)
	Players.LocalPlayer:GetAttributeChangedSignal("Carrying"):Connect(render)
	while true do
		task.wait(0.5)
		render()
	end
end

return WorldHud
