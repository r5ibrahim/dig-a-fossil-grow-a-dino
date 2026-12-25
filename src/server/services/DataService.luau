--!strict
-- Owns player saves: session-locked loading, autosave, final save and replication of the live data.
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared.Format)
local GameConfig = require(Shared.GameConfig)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)

type PlayerData = Types.PlayerData
type WriteResult = "saved" | "lost" | "failed"
type Session = {
	token: string, -- identifies this one load, so late writes from an older session are refused
	data: PlayerData,
	lastGood: PlayerData, -- last sanitised copy; replaces values that became NaN
	saving: boolean,
	closing: boolean,
	lost: boolean, -- another server owns the save now
	synced: boolean, -- the client holds a snapshot, so patches make sense
	offlineSettled: boolean, -- offline earnings are paid, so lastSeen may move
	nextSave: number,
}

local SCHEMA_VERSION = 1
local STORE_NAME = "PlayerData"
local AUTOSAVE_SECONDS = 120
local LOCK_STALE_SECONDS = 600
local LOCK_ATTEMPTS = 6
local LOCK_RETRY_SECONDS = 5
local REQUEST_ATTEMPTS = 5
local MAX_NUMBER = 1e300
local SERVER_ID = if game.JobId ~= "" then game.JobId else "Studio"

local MESSAGE_LOCKED = "Your dinos are still being saved on another server. Please rejoin in a few minutes!"
local MESSAGE_OUTAGE = "We couldn't load your save right now. Your progress is safe, please rejoin soon!"
local MESSAGE_OUTDATED = "This server is out of date. Please rejoin to get the newest version!"
local MESSAGE_LOST = "Your save was opened on another server. Please rejoin!"

-- MIGRATIONS[n] upgrades a save in place from version n to n + 1.
local MIGRATIONS: { [number]: (data: any) -> () } = {}
local STASH_FIELDS = {
	uid = "string",
	kind = "string",
	zone = "number",
	mutation = "string",
	size = "string",
	xp = "number",
	value = "number",
}
local DINO_FIELDS = { uid = "string", id = "string", mutation = "string", size = "string" }
local LEADERSTATS = { cash = "Cash", strength = "Strength", rebirths = "Rebirths" }

local DataService = {}
local sessions: { [Player]: Session } = {}
local releasing: { [number]: boolean } = {}
local pending: { [Player]: { [string]: boolean } } = {}
local observers: { [string]: { (player: Player) -> () } } = {}
local flushScheduled = false
local loadingCount = 0
local store: DataStore? = nil
local memory: { [string]: any }? = nil -- only set in Studio without API access

-- Copies a value, dropping NaN and infinite numbers.
local function clean(value: any): any
	if type(value) == "table" then
		local copy = {}
		for key, child in value do
			copy[key] = clean(child)
		end
		return copy
	elseif type(value) == "number" and (value ~= value or math.abs(value) == math.huge) then
		return nil
	end
	return value
end

local function validRecords(list: { any }, fields: { [string]: string }): { any }
	local kept, seen = {}, {}
	for _, record in list do
		local valid = type(record) == "table"
		if valid then
			for field, expected in fields do
				valid = valid and type(record[field]) == expected
			end
		end
		if valid and not seen[record.uid] then
			seen[record.uid] = true
			table.insert(kept, record)
		end
	end
	return kept
end

local function defaults(): PlayerData
	return {
		version = SCHEMA_VERSION,
		cash = 0,
		strength = 0,
		rebirths = 0,
		equippedTool = "WoodenShovel",
		ownedTools = { WoodenShovel = true },
		eggTier = 1,
		eggXp = 0,
		eggMutation = "Normal",
		stash = {},
		dinos = {},
		penSlots = GameConfig.Pen.startSlots,
		ownedMounts = {},
		equippedMount = "",
		ownedTrails = {},
		equippedTrail = "",
		trainingLevel = 1,
		codes = {},
		dailyLastDay = 0,
		dailyStreak = 0,
		index = {},
		settings = { music = true, sfx = true, lowGraphics = false },
		lastSeen = os.time(),
	}
end

-- Returns a complete, serialisable copy of raw; anything missing or invalid comes from fallback.
local function normalize(raw: any, fallback: PlayerData): PlayerData
	local out = clean(raw)
	for key, default in fallback :: any do
		local value = raw[key]
		if type(default) == "number" then
			local usable = type(value) == "number" and value == value
			out[key] = math.clamp(if usable then value else default, 0, MAX_NUMBER)
		elseif type(value) ~= type(default) then
			out[key] = clean(default)
		end
	end
	for _, key in { "ownedTools", "ownedMounts", "ownedTrails", "codes" } do
		for id, owned in out[key] do
			if owned ~= true then
				out[key][id] = nil
			end
		end
	end
	for id, found in out.index do
		if type(found) ~= "table" then
			out.index[id] = nil
		end
	end
	for key, default in fallback.settings :: any do
		if type(out.settings[key]) ~= "boolean" then
			out.settings[key] = default
		end
	end
	out.version = SCHEMA_VERSION
	out.stash = validRecords(out.stash, STASH_FIELDS)
	out.dinos = validRecords(out.dinos, DINO_FIELDS)
	out.eggTier = math.clamp(math.floor(out.eggTier), 1, #GameConfig.Eggs)
	out.penSlots = math.clamp(math.floor(out.penSlots), GameConfig.Pen.startSlots, GameConfig.Pen.maxSlots)
	out.trainingLevel = math.clamp(math.floor(out.trainingLevel), 1, GameConfig.Training.maxLevel)
	out.lastSeen = math.min(out.lastSeen, os.time())
	out.ownedTools.WoodenShovel = true
	if not (out.ownedTools[out.equippedTool] and GameConfig.tool(out.equippedTool)) then
		out.equippedTool = "WoodenShovel"
	end
	if not (out.ownedMounts[out.equippedMount] and GameConfig.mount(out.equippedMount)) then
		out.equippedMount = ""
	end
	if not (out.ownedTrails[out.equippedTrail] and GameConfig.trail(out.equippedTrail)) then
		out.equippedTrail = ""
	end
	return out
end

local function useMemory(reason: string)
	if not memory then
		memory = {}
		warn(`[DataService] No data store access in Studio, progress will not be saved ({reason})`)
	end
end

-- Atomic read-modify-write. The transform must not yield; returning nil cancels the write.
local function update(userId: number, transform: (old: any) -> any)
	local key = `Player_{userId}`
	if RunService:IsStudio() and game.GameId == 0 then
		useMemory("place is not published")
	end
	if not memory then
		local ok, err = pcall(function()
			local dataStore = store or DataStoreService:GetDataStore(STORE_NAME)
			store = dataStore
			dataStore:UpdateAsync(key, function(old: any): (any, { number }?)
				local new = transform(old)
				if new == nil then
					return nil, nil
				end
				return new, { userId }
			end)
		end)
		if ok then
			return
		end
		local message = tostring(err)
		local denied = string.find(message, "StudioAccess") or string.find(message, "403")
		if not (RunService:IsStudio() and (denied or string.find(message, "publish"))) then
			error(message, 0)
		end
		useMemory(message)
	end
	local saves = memory :: { [string]: any }
	local new = transform(saves[key])
	if new ~= nil then
		saves[key] = new
	end
end

-- Retries with exponential backoff (1, 2, 4, 8 s) until it works or shouldStop returns true.
local function updateWithRetry(userId: number, transform: (old: any) -> any, shouldStop: (() -> boolean)?): boolean
	for attempt = 1, REQUEST_ATTEMPTS do
		local ok, err = pcall(update :: any, userId, transform)
		if ok then
			return true
		end
		warn(`[DataService] Request {attempt}/{REQUEST_ATTEMPTS} for {userId} failed: {err}`)
		if attempt < REQUEST_ATTEMPTS then
			task.wait(2 ^ (attempt - 1))
		end
		if shouldStop and shouldStop() then
			return false
		end
	end
	return false
end

local function newLock(token: string)
	return { server = SERVER_ID, token = token, time = os.time() }
end

-- Writes only while the stored lock is still ours. A nil data leaves the stored data untouched.
local function write(
	userId: number,
	token: string,
	data: PlayerData?,
	keepLock: boolean,
	shouldStop: (() -> boolean)?
): WriteResult
	local result: WriteResult = "failed"
	local ok = updateWithRetry(userId, function(old: any): any
		if type(old) ~= "table" or type(old.lock) ~= "table" or old.lock.token ~= token then
			result = "lost"
			return nil
		end
		result = "saved"
		return { data = data or old.data, lock = if keepLock then newLock(token) else nil }
	end, shouldStop)
	return if ok then result else "failed"
end

local function capture(player: Player, session: Session): PlayerData
	local live: any = session.data
	if session.offlineSettled then
		live.lastSeen = os.time()
	end
	local copy = normalize(live, session.lastGood)
	for key, value in copy :: any do
		if type(value) == "number" and live[key] ~= value then
			live[key] = value -- repair NaN or out-of-range numbers in the live table too
			DataService.changed(player, key)
		end
	end
	session.lastGood = copy
	return copy
end

local function autosave(player: Player, session: Session)
	session.saving = true
	local result = write(player.UserId, session.token, capture(player, session), true, function()
		return session.closing
	end)
	session.saving = false
	session.nextSave = os.clock() + (if result == "saved" then AUTOSAVE_SECONDS else AUTOSAVE_SECONDS / 4)
	if result == "lost" and not session.closing then
		session.lost = true
		player:Kick(MESSAGE_LOST)
	end
end

local function flush()
	flushScheduled = false
	local batch = pending
	pending = {}
	for player, keys in batch do
		local session = sessions[player]
		if not session then
			continue
		end
		local patch: { [string]: any } = {}
		local leaderstats = player:FindFirstChild("leaderstats")
		for key in keys do
			local value = (session.data :: any)[key]
			patch[key] = value
			local stat = leaderstats and LEADERSTATS[key] and leaderstats:FindFirstChild(LEADERSTATS[key])
			if stat and stat:IsA("StringValue") then
				stat.Value = Format.number(value)
			end
			local callbacks = observers[key]
			if callbacks then
				for _, callback in callbacks do
					task.spawn(callback, player)
				end
			end
		end
		if session.synced then
			Remotes.event("StateUpdate"):FireClient(player, patch)
		end
	end
end

local function createLeaderstats(player: Player, data: PlayerData)
	local folder = Instance.new("Folder")
	folder.Name = "leaderstats"
	for _, key in { "cash", "strength", "rebirths" } do
		local stat = Instance.new("StringValue")
		stat.Name = LEADERSTATS[key]
		stat.Value = Format.number((data :: any)[key])
		stat.Parent = folder
	end
	folder.Parent = player
end

-- Claims the lock. Returns a status and the stored data (nil for a new player).
local function claim(userId: number, token: string, isCancelled: () -> boolean): (string, any)
	local status, raw = "failed", nil
	for attempt = 1, LOCK_ATTEMPTS do
		local ok = updateWithRetry(userId, function(old: any): any
			if old ~= nil and type(old) ~= "table" then
				status = "failed" -- unreadable save: never overwrite it
				return nil
			end
			local lock = if old then old.lock else nil
			raw = if old then old.data else nil
			if type(raw) == "table" and type(raw.version) == "number" and raw.version > SCHEMA_VERSION then
				status = "outdated"
				return nil
			end
			if type(lock) == "table" and lock.server ~= SERVER_ID and os.time() - lock.time < LOCK_STALE_SECONDS then
				status = "locked"
				return nil
			end
			status = "claimed"
			return { data = raw, lock = newLock(token) }
		end, isCancelled)
		if not ok then
			return "failed", nil
		end
		if status ~= "locked" or isCancelled() then
			break
		end
		if attempt < LOCK_ATTEMPTS then
			task.wait(LOCK_RETRY_SECONDS)
		end
	end
	return status, raw
end

local function loadSession(player: Player, isCancelled: () -> boolean): boolean
	local userId = player.UserId
	local deadline = os.clock() + 30
	while releasing[userId] and os.clock() < deadline and not isCancelled() do
		task.wait(0.25) -- quick rejoin: the previous session's final save is still running
	end
	if isCancelled() then
		return false
	elseif releasing[userId] then
		player:Kick(MESSAGE_LOCKED)
		return false
	end

	local token = DataService.newUid()
	local status, raw = claim(userId, token, isCancelled)
	local ok, result = pcall(function(): PlayerData
		local data = if type(raw) == "table" then clean(raw) else {}
		for version = data.version or SCHEMA_VERSION, SCHEMA_VERSION - 1 do
			MIGRATIONS[version](data)
		end
		return normalize(data, defaults())
	end)
	if status == "claimed" and (isCancelled() or not ok) then
		releasing[userId] = true
		write(userId, token, nil, false)
		releasing[userId] = nil
	end
	if isCancelled() then
		return false
	elseif status ~= "claimed" or not ok then
		if not ok then
			warn(`[DataService] Could not read the save of {userId}: {result}`)
		end
		local message = if status == "locked"
			then MESSAGE_LOCKED
			elseif status == "outdated" then MESSAGE_OUTDATED
			else MESSAGE_OUTAGE
		player:Kick(message)
		return false
	end

	sessions[player] = {
		token = token,
		data = result,
		lastGood = clean(result),
		saving = false,
		closing = false,
		lost = false,
		synced = false,
		offlineSettled = false,
		nextSave = os.clock() + AUTOSAVE_SECONDS * (0.75 + math.random() * 0.25),
	}
	createLeaderstats(player, result)
	return true
end

-- Yields. False means the player was kicked or left; their stored data is untouched.
function DataService.load(player: Player, isCancelled: () -> boolean): boolean
	loadingCount += 1
	local ok, loaded = pcall(loadSession, player, isCancelled)
	loadingCount -= 1
	if not ok then
		warn(`[DataService] Loading {player.UserId} errored: {loaded}`)
		player:Kick(MESSAGE_OUTAGE)
		return false
	end
	return loaded
end

-- Yields. Final save, which also unlocks the save. Later calls do nothing.
function DataService.release(player: Player)
	local session = sessions[player]
	if not session then
		return
	end
	local userId = player.UserId
	releasing[userId] = true
	local data = capture(player, session)
	session.closing = true
	sessions[player] = nil
	pending[player] = nil
	local deadline = os.clock() + 10
	while session.saving and os.clock() < deadline do
		task.wait()
	end
	if not session.lost then
		local result = write(userId, session.token, data, false)
		if result ~= "saved" then
			warn(`[DataService] Final save of {userId} did not complete: {result}`)
		end
	end
	releasing[userId] = nil
end

-- True when no load or final save is running.
function DataService.isIdle(): boolean
	return loadingCount == 0 and next(releasing) == nil
end

function DataService.get(player: Player): PlayerData?
	local session = sessions[player]
	return if session then session.data else nil
end

-- Deep copy for the client. Patches start flowing to the player after the first one.
function DataService.snapshot(player: Player): PlayerData?
	local session = sessions[player]
	if not session then
		return nil
	end
	session.synced = true
	return clean(session.data)
end

function DataService.changed(player: Player, ...: string)
	if not sessions[player] then
		return
	end
	local keys = pending[player] or {}
	pending[player] = keys
	for _, key in { ... } do
		keys[key] = true
	end
	if not flushScheduled then
		flushScheduled = true
		task.delay(0, flush)
	end
end

-- Server-side listener, called at most once per frame after changed(player, key).
function DataService.observe(key: string, callback: (player: Player) -> ())
	local list = observers[key] or {}
	observers[key] = list
	table.insert(list, callback)
end

-- Called once PenService has read the old lastSeen; from now on saves may move it.
function DataService.markOfflineSettled(player: Player)
	local session = sessions[player]
	if session then
		session.offlineSettled = true
	end
end

function DataService.newUid(): string
	return HttpService:GenerateGUID(false)
end

function DataService.start()
	task.spawn(function()
		while true do
			task.wait(5)
			for player, session in sessions do
				if not session.saving and not session.lost and os.clock() >= session.nextSave then
					task.spawn(autosave, player, session)
				end
			end
		end
	end)
end

return DataService
