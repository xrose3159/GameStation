-- Read-only task milestones. Native movement/effect hooks supply causal evidence.
local P={attempt=0,revision=0,attempts={{id=0,snapshots={}}},undo=setmetatable({},{__mode='k'})}
local names={'open_transportable','open_belt_entry','open_belt_crossed','door_opened','hot_transportable','hot_belt_crossed','hot_lower_chamber','box_released_flag','flag_accessible'}
local function clone(v) if type(v)~='table' then return v end local r={} for k,x in pairs(v) do r[k]=clone(x) end return r end
local function fresh() return {flags={},open={},hot={},push={},shift={},melt={},flagids={}} end
P.current=fresh()
local function active() return generaldata and generaldata.strings and generaldata.strings[CURRLEVEL]=='142level' end
local function uid(fixed) if fixed==nil or fixed==2 then return nil end return mmf.newObject(fixed).values[ID] end
local function prop(u,p) return hasfeature(getname(u),'is',p,u.fixed,u.values[XPOS],u.values[YPOS])~=nil end
local function record()
 P.revision=P.revision+1
 local ids={};for _,name in ipairs(names) do if P.current.flags[name] then table.insert(ids,name) end end
 table.insert(P.attempts[#P.attempts].snapshots,{revision=P.revision,milestones=ids})
end
local function initialize()
 if not active() then return end
 P.current=fresh()
 for _,u in ipairs(units or {}) do
  if u.strings[UNITNAME]=='door' and u.values[XPOS]==20 and u.values[YPOS]==10 then P.door=u.values[ID] end
  if u.strings[UNITNAME]=='box' and u.values[XPOS]==21 and u.values[YPOS]==13 then P.box=u.values[ID] end
 end
 record()
end
function GamebenchCause(kind,target,other)
 if not active() then return end
 local id=uid(target);if not id then return end
 if kind=='lock' and id==P.door then P.current.door_cause=true end
 if kind=='melt' and id==P.box then P.current.melt[id]=true end
end
function GamebenchShift(target,belt,x,y)
 if active() and x==17 and y==9 then local id=uid(target);if id then P.current.shift[id]=true end end
end
function GamebenchPush(target,x,y,reason,pulling)
 if not active() or reason~='you' or pulling then return end
 local id=uid(target);if not id then return end
 local u=mmf.newObject(target)
 if prop(u,'push') then P.current.push[id]={x=x,y=y,open=prop(u,'open'),hot=prop(u,'hot')} end
end
function GamebenchHas(parent,object,created)
 if not active() or object~='flag' then return end
 local id=uid(parent)
 if id==P.box and P.current.melt[id] then
  P.current.flags.box_released_flag=true;P.current.flagids[uid(created)]=true
 end
end
local function collect()
 if not active() or not featureindex then return end
 local current=P.current;local all={};local you={};local flags=current.flags
 for _,u in ipairs(units or {}) do
  all[u.values[ID]]=u
  if prop(u,'you') or prop(u,'you2') then table.insert(you,u) end
 end
 local function unblocked(x,y,mover)
  for _,o in ipairs(units or {}) do
   if o.values[XPOS]==x and o.values[YPOS]==y and (not mover or floating(o.fixed,mover.fixed,x,y)) then
    if prop(o,'stop') or prop(o,'shut') or prop(o,'defeat') or prop(o,'sink') then return false end
   end
  end
  return true
 end
 if current.door_cause and not all[P.door] and unblocked(20,10,nil) then flags.door_opened=true end
 for id,u in pairs(all) do
  local x,y=u.values[XPOS],u.values[YPOS]
  -- Require an original YOU-caused push and surviving displacement; a rule
  -- alone does not establish that the object was actually transportable.
  local pushed=current.push[id]
  if pushed and (x~=pushed.x or y~=pushed.y) then
   if pushed.open and prop(u,'open') then current.open[id]=true;flags.open_transportable=true end
   if pushed.hot and prop(u,'hot') then current.hot[id]=true;flags.hot_transportable=true end
  end
  if current.open[id] and prop(u,'open') then
   if x==16 and y==9 then current.open_entry=id;flags.open_belt_entry=true end
   if current.open_entry==id and current.shift[id] and x>=18 then flags.open_belt_crossed=true end
  end
  if current.hot[id] and prop(u,'hot') then
   if current.shift[id] and x>=18 then flags.hot_belt_crossed=true end
   if flags.door_opened and x>=18 and y>=11 and x<=28 and y<=16 then flags.hot_lower_chamber=true end
  end
  if current.flagids[id] and prop(u,'win') and not prop(u,'push') then
   for _,v in ipairs(you) do
    if math.abs(v.values[XPOS]-x)+math.abs(v.values[YPOS]-y)<=1 and floating(u.fixed,v.fixed,x,y) and unblocked(x,y,v) then flags.flag_accessible=true end
   end
  end
 end
 current.shift={};current.push={};record()
end
local function quote(s) return '"'..tostring(s):gsub('\\','\\\\'):gsub('"','\\"')..'"' end
function GamebenchProgressJSON(actions)
 local attempts={}
 for _,a in ipairs(P.attempts) do
  local snapshots={}
  for _,s in ipairs(a.snapshots) do
   local ids={};for _,id in ipairs(s.milestones) do table.insert(ids,quote(id)) end
   table.insert(snapshots,'{"revision":'..s.revision..',"milestones":['..table.concat(ids,',')..']}')
  end
  table.insert(attempts,'{"id":'..a.id..',"snapshots":['..table.concat(snapshots,',')..']}')
 end
 return '"progress_collector":"baba-native-causal-v1","native_puzzle_actions":'..actions..',"progress_attempts":['..table.concat(attempts,',')..']'
end
-- level_restart is a request hook: it also fires when opening confirmation.
-- Only the native level_start boundary with RESTARTED commits a new attempt.
local started=false
table.insert(mod_hook_functions.level_start,function()
 if not active() then return end
 if started and generaldata.flags[RESTARTED] then
  P.attempt=P.attempt+1
  table.insert(P.attempts,{id=P.attempt,snapshots={}})
  P.undo=setmetatable({},{__mode='k'});P.restore=nil
 end
 started=true
 initialize()
end)
table.insert(mod_hook_functions.command_given,function()
 if active() and undobuffer and undobuffer[1] then P.undo[undobuffer[1]]=clone(P.current);P.current.shift={};P.current.push={} end
end)
table.insert(mod_hook_functions.turn_end,collect)
table.insert(mod_hook_functions.undoed,function() P.restore=undobuffer and clone(P.undo[undobuffer[2]]) end)
-- Restore the recorded branch exactly. Native undo has moved the words but
-- may not yet have refreshed rule properties; do not collect new milestones.
table.insert(mod_hook_functions.undoed_after,function() if active() then P.current=P.restore or fresh();P.restore=nil;record() end end)
