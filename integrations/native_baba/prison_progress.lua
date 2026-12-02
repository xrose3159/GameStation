-- Read-only Prison collector. Every displacement starts at native dopush;
-- rule properties are queried from the original engine after the turn.
local P={attempt=0,revision=0,attempts={{id=0,snapshots={}}},undo=setmetatable({},{__mode='k'})}
local names={'carrier_transported','carrier_overlap','control_transferred','walls_released','win_transported','wall_win_formed'}
local function active() return generaldata and generaldata.strings and generaldata.strings[CURRLEVEL]=='65level' end
local function clone(v) if type(v)~='table' then return v end local r={} for k,x in pairs(v) do r[k]=clone(x) end return r end
local function fresh() return {flags={},push={},transported={}} end
local function prop(u,p) return hasfeature(getname(u),'is',p,u.fixed,u.values[XPOS],u.values[YPOS])~=nil end
local function you(u) return prop(u,'you') or prop(u,'you2') end
P.current=fresh()
local function record()
 P.revision=P.revision+1
 local ids={};for _,name in ipairs(names) do if P.current.flags[name] then table.insert(ids,name) end end
 table.insert(P.attempts[#P.attempts].snapshots,{revision=P.revision,milestones=ids})
end
local function initialize()
 P.current=fresh();P.original={};P.walls={}
 for _,u in ipairs(units or {}) do
  local n,x,y=u.strings[UNITNAME],u.values[XPOS],u.values[YPOS]
  local id=u.values[ID]
  if (n=='keke' and x==17 and y==8) or (n=='text_win' and x==23 and y==6)
    or (n=='text_wall' and x==23 and y==10) or (n=='text_is' and x==23 and y==11)
    or (n=='text_stop' and x==23 and y==12) then P.original[n]=id end
  if n=='wall' then P.walls[id]=true end
 end
 record()
end
local old_push=GamebenchPush
function GamebenchPush(target,x,y,reason,pulling)
 old_push(target,x,y,reason,pulling)
 if not active() or reason~='you' or pulling or not target or target==2 then return end
 local u=mmf.newObject(target);local id=u.values[ID]
 for name,original in pairs(P.original) do
  if original==id and (name~='keke' or prop(u,'push')) then P.current.push[id]={x=x,y=y} end
 end
end
local function collect()
 if not active() or not featureindex then return end
 local current=P.current;local flags=current.flags;local all={}
 for _,u in ipairs(units or {}) do all[u.values[ID]]=u end
 local function moved(id)
  local p,u=current.push[id],all[id]
  return p and u and (u.values[XPOS]~=p.x or u.values[YPOS]~=p.y)
 end
 local function same(a,b) return a and b and a.values[XPOS]==b.values[XPOS] and a.values[YPOS]==b.values[YPOS] end
 local keke=all[P.original.keke];local stop=all[P.original.text_stop]
 if moved(P.original.keke) then flags.carrier_transported=true end
 if flags.carrier_transported and same(keke,stop) then flags.carrier_overlap=true end
 if flags.carrier_overlap and same(keke,stop) and you(keke) then flags.control_transferred=true end
 local displaced_rule=false
 for _,name in ipairs({'text_wall','text_is','text_stop'}) do if moved(P.original[name]) then displaced_rule=true end end
 local wall_count,stopped,winning=0,0,0
 for id in pairs(P.walls) do
  local u=all[id]
  if u then wall_count=wall_count+1;if prop(u,'stop') then stopped=stopped+1 end;if prop(u,'win') then winning=winning+1 end end
 end
 -- Require surviving original walls and physical movement of original rule
 -- words. Merely changing the controlled noun is not an escape milestone.
 if displaced_rule and wall_count>0 and stopped==0 then flags.walls_released=true end
 local win=all[P.original.text_win]
 -- Reward retrieval of the actual goal word, not a reference solution's
 -- destination column. Require a fresh native push after barrier release.
 if flags.walls_released and win and moved(P.original.text_win) then flags.win_transported=true end
 if flags.walls_released and winning>0 then flags.wall_win_formed=true end
 current.push={};record()
end
local original_json=GamebenchProgressJSON
function GamebenchProgressJSON(actions)
 if not active() then return original_json(actions) end
 local attempts={}
 for _,a in ipairs(P.attempts) do
  local snapshots={}
  for _,s in ipairs(a.snapshots) do
   local ids={};for _,id in ipairs(s.milestones) do table.insert(ids,'"'..id..'"') end
   table.insert(snapshots,'{"revision":'..s.revision..',"milestones":['..table.concat(ids,',')..']}')
  end
  table.insert(attempts,'{"id":'..a.id..',"snapshots":['..table.concat(snapshots,',')..']}')
 end
 return '"progress_collector":"baba-prison-causal-v2","native_puzzle_actions":'..actions..',"progress_attempts":['..table.concat(attempts,',')..']'
end
local started=false
table.insert(mod_hook_functions.level_start,function()
 if not active() then return end
 if started and generaldata.flags[RESTARTED] then
  P.attempt=P.attempt+1;table.insert(P.attempts,{id=P.attempt,snapshots={}})
  P.undo=setmetatable({},{__mode='k'});P.restore=nil
 end
 started=true;initialize()
end)
table.insert(mod_hook_functions.command_given,function()
 if active() and undobuffer and undobuffer[1] then P.undo[undobuffer[1]]=clone(P.current);P.current.push={} end
end)
table.insert(mod_hook_functions.turn_end,collect)
table.insert(mod_hook_functions.level_win,collect)
table.insert(mod_hook_functions.undoed,function() if active() then P.restore=undobuffer and clone(P.undo[undobuffer[2]]) end end)
-- Undo restores a previously observed causal snapshot. The engine restores
-- word positions here before its rule cache is refreshed; collecting again
-- can re-award a just-undone YOU transfer from stale hasfeature results.
table.insert(mod_hook_functions.undoed_after,function() if active() then P.current=P.restore or fresh();P.restore=nil;record() end end)
