--!strict
-- Run the actual controller with a perspective camera and step its timer one tick at a time.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local r = require("@lune/roblox")
local v = r.Vector3.new
local camera = {
	CFrame = r.CFrame.new(),
	ViewportSize = r.Vector2.new(800, 600),
	FieldOfView = 90,
	WorldToViewportPoint = function(_, p)
		return v(400 - 300 * p.X / p.Z, 300 + 300 * p.Y / p.Z, -p.Z)
	end,
}
local zones = r.Instance.new("Folder")
local zone = r.Instance.new("Folder")
zone.Parent = zones
local board = r.Instance.new("Part")
board.Name = "BannerText"
board.Size = v(42, 7, 0.1)
board.CFrame = r.CFrame.new(0, 0, -50) * r.CFrame.Angles(0, math.pi, 0)
board.Position = v(0, 0, -50)
board.Parent = zone
local node = r.Instance.new("Model")
local rock = r.Instance.new("Part")
rock.Parent = node
rock.Position = v(0, -10, -30)
node.PrimaryPart = rock
local gui = r.Instance.new("BillboardGui")
gui.Name = "HealthBar"
gui.Enabled = true
gui.StudsOffsetWorldSpace = v(0, 10, 0)
gui.Size = r.UDim2.fromScale(10, 2.4)
gui.Parent = node
local tagged = { node }
local service = {
	GetTagged = function(_, tag)
		assert(tag == "DigNode")
		return tagged
	end,
}
local world = {
	WaitForChild = function()
		return zones
	end,
}
local env = {
	game = {
		GetService = function()
			return service
		end,
	},
	workspace = {
		CurrentCamera = camera,
		WaitForChild = function()
			return world
		end,
	},
	task = { wait = coroutine.yield },
	Vector3 = r.Vector3,
	Rect = r.Rect,
}
local controller =
	luau.load(fs.readFile("src/client/controllers/MeteorLabels.luau"), { environment = env, injectGlobals = true })()
local step = coroutine.wrap(controller.start)
local function expect(visible: boolean, reason: string)
	step()
	assert(gui.Enabled == visible, reason)
end
expect(false, "center overlap")
rock.Position = v(16, -10, -30)
expect(false, "only the left edge overlaps")
rock.Position = v(20, -10, -30)
expect(true, "moved clear")
rock.Position = v(0, -10, -30)
expect(false, "back in front")
board.CFrame = r.CFrame.new(0, 0, -50)
expect(true, "back of banner")
board.CFrame = r.CFrame.new(0, 0, -50) * r.CFrame.Angles(0, math.pi, 0)
expect(false, "front again")
table.clear(tagged)
expect(true, "tag removed")
table.insert(tagged, node)
rock.Position = v(0, -10, 30)
expect(true, "behind camera")
rock.Position = v(0, -10, -30)
expect(false, "new frame")
board.Parent = nil
expect(true, "banner streamed out")
board.Parent = zone
local content = r.Instance.new("Frame")
content.Name = "Content"
content.Parent = gui
local cap = r.Instance.new("UISizeConstraint")
cap.MaxSize = r.Vector2.new(180, 43.2)
cap.Parent = content
rock.Position = v(8, -10, -10)
expect(true, "uncapped label would hide early")
rock.Position = v(7, -10, -10)
expect(false, "capped label overlaps")
print("Meteor labels: 12 checks passed")
