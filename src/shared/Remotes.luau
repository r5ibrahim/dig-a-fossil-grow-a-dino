--!strict
-- Single registry of remotes. The server creates them on first require; clients wait for them.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local EVENTS = {
	-- client -> server
	"SwingTool", -- (nodeId: string)
	"SwingClub", -- ()
	"PlaceTrap", -- (kind: "Bear" | "Tar")
	"DropCarry", -- ()
	"EquipSlot", -- (slot: number) 1 tool, 2 club, 3 trap, 0 none
	"TrainHit", -- ()
	"SetSetting", -- (key: string, value: boolean)
	-- server -> client
	"StateUpdate", -- (patch: { [string]: any }) top-level PlayerData keys
	"Toast", -- (text: string, kind: "info" | "good" | "bad")
	"Popup", -- (kind: "Strength" | "Cash" | "Excavated" | "Xp", text: string, position: Vector3)
	"NodeHit", -- (nodeId: string, position: Vector3, damage: number, userId: number)
	"NodeBroken", -- (nodeId: string, position: Vector3, mutation: string)
	"CarryChanged", -- (userId: number, item: LootItem?)
	"ClubSwung", -- (userId: number)
	"Bonked", -- (victimUserId: number, attackerUserId: number, position: Vector3)
	"Trapped", -- (seconds: number, kind: string)
	"EggFed", -- ({ xp: number, tier: number, mutation: string, evolved: boolean })
	"Hatched", -- (dino: DinoRecord)
	"BossState", -- ({ active: boolean, hp: number, maxHp: number, endsAt: number, nextAt: number }) os.time() values
	"OfflineEarnings", -- (amount: number, seconds: number)
}

-- client -> server, every one returns ActionResult except GetSnapshot
local FUNCTIONS = {
	"GetSnapshot", -- () -> PlayerData?
	"Teleport", -- (destination: "Base" | "DigSite")
	"FeedEgg", -- (itemUid: string | "ALL")
	"HatchEgg", -- ()
	"SellItem", -- (itemUid: string | "ALL")
	"SellDino", -- (dinoUid: string)
	"BuyPenSlot", -- ()
	"UpgradeTraining", -- ()
	"BuyTool", -- (id: string)
	"EquipTool", -- (id: string)
	"BuyMount", -- (id: string)
	"EquipMount", -- (id: string) "" to unequip
	"BuyTrail", -- (id: string)
	"EquipTrail", -- (id: string) "" to unequip
	"RedeemCode", -- (code: string)
	"ClaimDaily", -- ()
	"Rebirth", -- ()
}

local folder: Folder
if RunService:IsServer() then
	local existing = ReplicatedStorage:FindFirstChild("RemoteInstances")
	if existing and existing:IsA("Folder") then
		folder = existing
	else
		folder = Instance.new("Folder")
		folder.Name = "RemoteInstances"
		for _, name in EVENTS do
			local remote = Instance.new("RemoteEvent")
			remote.Name = name
			remote.Parent = folder
		end
		for _, name in FUNCTIONS do
			local remote = Instance.new("RemoteFunction")
			remote.Name = name
			remote.Parent = folder
		end
		folder.Parent = ReplicatedStorage
	end
else
	folder = ReplicatedStorage:WaitForChild("RemoteInstances") :: Folder
end

local Remotes = {}

function Remotes.event(name: string): RemoteEvent
	local remote = if RunService:IsServer() then folder:FindFirstChild(name) else folder:WaitForChild(name, 10)
	assert(remote and remote:IsA("RemoteEvent"), `Unknown RemoteEvent {name}`)
	return remote
end

function Remotes.func(name: string): RemoteFunction
	local remote = if RunService:IsServer() then folder:FindFirstChild(name) else folder:WaitForChild(name, 10)
	assert(remote and remote:IsA("RemoteFunction"), `Unknown RemoteFunction {name}`)
	return remote
end

return Remotes
