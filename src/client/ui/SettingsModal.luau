--!strict
-- Music, sound effects and low graphics switches.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = require(Shared:WaitForChild("Remotes"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

local colors = Skin.colors
local CENTER = Vector2.new(0.5, 0.5)
local CONFIRM_TIMEOUT = 2
local OPTIONS = {
	{ key = "music", name = "Music", icon = "music", hint = "The tune in the background" },
	{ key = "sfx", name = "Sound Effects", icon = "sound", hint = "Digging, clicking and roaring" },
	{ key = "lowGraphics", name = "Low Graphics", icon = "speed", hint = "Fewer effects, smoother on slow devices" },
}

local SettingsModal = {}

local function saved(key: string): boolean
	local settings = ClientState.get("settings")
	return settings ~= nil and settings[key] == true
end

function SettingsModal.start()
	local _, content = UIKit.modal("Settings", "Settings")
	Widgets.list(content)
	local setters: { [string]: (on: boolean) -> () } = {}
	local pending: { [string]: boolean } = {} -- shown until the server confirms

	local function render()
		for key, set in setters do
			local wanted = pending[key]
			set(if wanted ~= nil then wanted else saved(key))
		end
	end

	for order, option in OPTIONS do
		local key = option.key
		local row =
			Widgets.panel({ LayoutOrder = order, Size = UDim2.new(1, 0, 0, 96), Parent = content }, colors.panelLight)
		UIKit.icon(option.icon, {
			AnchorPoint = CENTER,
			Position = UDim2.new(0, 52, 0.5, 0),
			Rotation = -6,
			Size = UDim2.fromOffset(98, 98),
			Parent = row,
		})
		local title = Widgets.line(row, 108, 12, 40, 34)
		title.Size = UDim2.new(1, -270, 0, 40)
		title.Text = option.name
		Widgets.details({
			Position = UDim2.fromOffset(108, 54),
			Size = UDim2.new(1, -270, 0, 28),
			Text = option.hint,
			TextColor3 = colors.textMuted,
			TextSize = 20,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = row,
		})
		local switch = UIKit.button({
			Name = option.name,
			AnchorPoint = CENTER,
			Position = UDim2.new(1, -82, 0.5, 0),
			Size = UDim2.fromOffset(128, 62),
			Parent = row,
			corner = 31,
			stroke = 5,
		}, function()
			local wanted = not saved(key)
			pending[key] = wanted
			render()
			Remotes.event("SetSetting"):FireServer(key, wanted)
			local deadline = os.clock() + CONFIRM_TIMEOUT
			repeat
				task.wait(0.1)
			until saved(key) == wanted or os.clock() > deadline
			pending[key] = nil
			render()
		end)
		local face = switch:FindFirstChild("Face")
		local text = UIKit.label({
			AnchorPoint = CENTER,
			Size = UDim2.new(0.5, 0, 1, -16),
			TextSize = 28,
			Parent = face,
			textStroke = 3,
		})
		local knob = UIKit.frame({
			Name = "Knob",
			AnchorPoint = CENTER,
			BackgroundColor3 = colors.bone,
			Size = UDim2.fromOffset(46, 46),
			Parent = face,
			corner = 23,
		})
		local shown: boolean? = nil
		setters[key] = function(on)
			if shown == on then
				return
			end
			local seconds = if shown == nil then 0 else 0.2
			shown = on
			text.Text = if on then "ON" else "OFF"
			text.Position = UDim2.fromScale(if on then 0.33 else 0.66, 0.52)
			UIKit.tween(knob, seconds, { Position = UDim2.fromScale(if on then 0.77 else 0.23, 0.53) })
			switch.BackgroundColor3 = if on then colors.success else colors.danger
		end
	end
	Widgets.watch("Settings", { "settings" }, render)
end

return SettingsModal
