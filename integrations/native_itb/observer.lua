-- Private observations only. Original mission logic always runs first.
GB = { mission=nil, ended=false, frame=0, command=0 }
local dir=assert(os.getenv("GAMEBENCH_ITB_DIR"))
local setup=assert(loadfile(dir.."/setup.lua"))()
local function quote(s)
 return '"'..tostring(s):gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n'):gsub('\r','\\r'):gsub('\t','\\t')..'"'
end
local function json(v)
 if type(v)=='nil' then return 'null' end
 if type(v)=='boolean' or type(v)=='number' then return tostring(v) end
 if type(v)=='string' then return quote(v) end
 assert(type(v)=='table','Unsupported evidence type')
 local parts={};local array=#v>0
 if array then for i,x in ipairs(v) do parts[#parts+1]=json(x) end
 else for k,x in pairs(v) do parts[#parts+1]=quote(k)..':'..json(x) end end
 return (array and '[' or '{')..table.concat(parts,',')..(array and ']' or '}')
end
local function write(name,value)
 local f=assert(io.open(dir..'/'..name..'.tmp','w'));f:write(json(value));f:close()
 assert(os.rename(dir..'/'..name..'.tmp',dir..'/'..name))
end
GB.json=json
local loadOriginal=LoadGame
function LoadGame(...)
 -- Re-seed at the native load callback, independent of menu animation time.
 -- The loader performs random terrain normalization even for an existing save.
 assert(_GB_seed_native,'Exact-build native seed bridge is not installed')
 _GB_seed_native(setup.seed)
 return loadOriginal(unpack(arg))
end
-- Select existing mission/map content before native region construction.
-- The strategic screen is only an entry fixture, not an evaluated campaign.
local createOriginal=createIncidents
function createIncidents(corporation,island)
 createOriginal(corporation,island)
 for i=1,7 do
  local m=CreateMission(setup.mission)
  m.MapList={setup.map}
  -- Native explicit-map mode (also used by Mission_Tutorial). A nonempty
  -- MapTags takes precedence over MapList in the C++ map selector.
  m.MapTags=""
  if setup.bonus then
   assert(list_contains(m.BonusPool,setup.bonus),'Bonus not in original mission pool')
   m.BonusObjs={setup.bonus}
  end
  GAME.Missions[i]=m
 end
end
local function numeric(v) return assert(tonumber(tostring(v))) end
local function watch(name)
 local original=assert(Mission[name])
 Mission[name]=function(self,...)
  if name=='BaseDeployment' then
   local f=io.open(dir..'/arm','r')
   if f then f:close();GB.invalid_restart=true end
  end
  GB.mission=self
  return original(self,unpack(arg))
 end
end
watch('BaseStart');watch('BaseDeployment');watch('BaseNextTurn');watch('BaseUpdate')

function GB.snapshot()
 local m=assert(GB.mission,'No active original mission')
 if Game:GetTeamTurn()==TEAM_PLAYER and not Board:IsBusy() then m.GB_completed_turns=math.max(0,Game:GetTurnCount()-1) end
 local result={mission=m.ID,turn=Game:GetTurnCount(),team=numeric(Game:GetTeamTurn()),
  difficulty=numeric(GetDifficulty()),sector=GetSector(),turn_limit=m.TurnLimit,
  power=Game:GetPower():GetValue(),power_start=m.PowerStart,busy=Board:IsBusy(),player_turn=Game:GetTeamTurn()==TEAM_PLAYER,
  ended=GB.ended,entry_identity=GB.entry_identity,invalid_restart=GB.invalid_restart or false,completed_turns=m.GB_completed_turns or 0,bonus=m.BonusObjs,mechs={},objectives={},tiles={},units={}}
 for i=0,2 do
  local p=Board:GetPawn(i)
  result.mechs[#result.mechs+1]={id=i,alive=p~=nil and not p:IsDead(),
   health=p and p:GetHealth() or 0,type=p and p:GetType() or ''}
 end
 for i,v in ipairs(m:BaseCompletedObjectives()) do
  result.objectives[#result.objectives+1]={earned=v.rep,possible=v.potential,category=numeric(v.category),text=v.text}
 end
 for x=0,7 do for y=0,7 do
  local p=Point(x,y)
  result.tiles[#result.tiles+1]={x=x,y=y,terrain=numeric(Board:GetTerrain(p)),building=Board:IsBuilding(p),
   fire=Board:IsFire(p),smoke=Board:IsSmoke(p),acid=Board:IsAcid(p),frozen=Board:IsFrozen(p)}
  local pawn=Board:GetPawn(p)
  if pawn then result.units[#result.units+1]={id=pawn:GetId(),type=pawn:GetType(),x=x,y=y,
   health=pawn:GetHealth(),team=numeric(pawn:GetTeam()),frozen=pawn:IsFrozen()} end
 end end
 if m.AcidKills then result.acid_kills=m.AcidKills end
 result.kills=m.KilledVek;result.kill_target=m:GetKillBonus();result.blocks=m.BlockedSpawns
 if m.ID=='Mission_Disposal' then result.mountains=m:CountMountains() end
 if m.BossID then
  local p=Board:GetPawn(m.BossID)
  result.boss={id=m.BossID,health=p and p:GetHealth() or 0,max_health=_G[m.BossPawn].Health,alive=Board:IsPawnAlive(m.BossID)}
 end
 if m.Dam then
  local p=Board:GetPawn(m.Dam)
  result.dam={health=p and p:GetHealth() or 0,alive=Board:IsPawnAlive(m.Dam)}
 end
 return result
end

local originalEnd=Mission.MissionEnd
function Mission:MissionEnd(...)
 GB.mission=self;GB.ended=true
 -- Before cleanup/rewards: no credit from retreat deaths or grid payouts.
 GB.final=GB.snapshot()
 -- The normal MissionEnd callback runs at TurnLimit, before the next
 -- player-turn increment. Early mission failure must not receive this credit.
 if Game:GetTurnCount()>=self.TurnLimit and GB.final.power>0 then
  GB.final.completed_turns=math.max(GB.final.completed_turns,self.TurnLimit)
 end
 return originalEnd(self,unpack(arg))
end

function GB.checkpoint(command,frames)
 local state=GB.final or GB.snapshot()
 state.command=command;state.frames=frames;state.paused=true
 state.setup=setup
 write('state.json',state)
end

local oldDraw=drawCall
local last=0
function drawCall()
 if oldDraw then oldDraw() end
 -- Bootstrap diagnostics/selection only, disabled once the episode is armed.
 local arm=io.open(dir..'/arm','r')
 if arm then arm:close();return end
 if os.clock()-last<0.2 then return end;last=os.clock()
 local f=io.open(dir..'/request.lua','r')
 if f then
  local code=f:read('*a');f:close();os.remove(dir..'/request.lua')
  local fn,err=loadstring(code);local ok,result=false,err
  if fn then ok,result=pcall(fn) end
  write('response.json',{ok=ok,result=result})
 end
 local ok,state=pcall(GB.snapshot)
 if ok then write('bootstrap-state.json',state) end
end
