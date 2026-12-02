-- Private read-only Insulation receipts. Hooks observe original native actions;
-- no rule, movement, collision, conversion or win result is changed.
local P={attempt=0,revision=0,attempts={{id=0,snapshots={}}},undo=setmetatable({},{__mode='k'})}
local names={'carrier_transported','walls_insulated','mover_activated','wall_swapped','chamber_exited','goal_accessible'}
local function active() return generaldata and generaldata.strings and generaldata.strings[CURRLEVEL]=='268level' end
local function clone(v) if type(v)~='table' then return v end local r={} for k,x in pairs(v) do r[k]=clone(x) end return r end
local function fresh() return {flags={},push={},swaps={}} end
local function prop(u,p) return hasfeature(getname(u),'is',p,u.fixed,u.values[XPOS],u.values[YPOS])~=nil end
local function you(u) return prop(u,'you') or prop(u,'you2') end
local function tile(x,y) return x+y*roomsizex end
P.current=fresh()
local function record()
 P.revision=P.revision+1
 local ids={};for _,name in ipairs(names) do if P.current.flags[name] then table.insert(ids,name) end end
 table.insert(P.attempts[#P.attempts].snapshots,{revision=P.revision,milestones=ids})
end
local function initialize()
 P.current=fresh();P.original={};P.walls={};P.chamber={};P.boundary={};local barriers={};local words={};local start
 for _,u in ipairs(units or {}) do
  local n,x,y,id=u.strings[UNITNAME],u.values[XPOS],u.values[YPOS],u.values[ID]
  if n=='keke' and x==8 and y==9 then P.carrier=id end
  if n=='baba' and you(u) then start={x,y} end
  if n=='wall' then P.walls[id]=true;barriers[tile(x,y)]=true end
  if string.sub(n,1,5)=='text_' then words[tile(x,y)]=true end
  if n=='text_wall' or n=='text_hot' or n=='text_melt' then P.original[id]=true end
 end
 -- Initial enclosed space is derived from original wall geometry. Any exit
 -- edge is eligible; no reference-route position, timing or facing is used.
 if start then
  local queue={start};local i=1;P.chamber[tile(start[1],start[2])]=true
  while i<=#queue do
   local v=queue[i];i=i+1
   for _,d in ipairs({{1,0},{-1,0},{0,1},{0,-1}}) do
    local x,y=v[1]+d[1],v[2]+d[2];local t=tile(x,y)
    if x>=1 and y>=1 and x<roomsizex-1 and y<roomsizey-1 and not barriers[t] and not words[t] and not P.chamber[t] then
     P.chamber[t]=true;table.insert(queue,{x,y})
    end
   end
  end
 end
 -- Include original movable text tiles adjacent to the enclosed floor.
 -- They block the initial flood, including the wall-rule pocket, but are
 -- legitimate interior floor after transport. Do not recursively flood out.
 local adjacent={}
 for t in pairs(words) do
  local x,y=t%roomsizex,math.floor(t/roomsizex)
  for _,d in ipairs({{1,0},{-1,0},{0,1},{0,-1}}) do
   if P.chamber[tile(x+d[1],y+d[2])] then adjacent[t]=true end
  end
 end
 for t in pairs(adjacent) do P.chamber[t]=true end
 P.barriers=barriers
 for _,u in ipairs(units or {}) do
  if P.walls[u.values[ID]] then
   for _,d in ipairs({{1,0},{-1,0},{0,1},{0,-1}}) do
    if P.chamber[tile(u.values[XPOS]+d[1],u.values[YPOS]+d[2])] then P.boundary[u.values[ID]]=true end
   end
  end
 end
 record()
end
local old_push=GamebenchPush
function GamebenchPush(target,x,y,reason,pulling)
 old_push(target,x,y,reason,pulling)
 if not active() or reason~='you' or pulling or not target or target==2 then return end
 local u=mmf.newObject(target);local id=u.values[ID]
 if P.original[id] or (id==P.carrier and prop(u,'push')) then P.current.push[id]={x=x,y=y} end
end
-- Called exactly where the original engine queues a SWAP displacement.
function GamebenchSwap(mover,target,x,y,tx,ty,reason)
 if not active() or mover==2 or target==2 then return end
 local a,b=mmf.newObject(mover),mmf.newObject(target)
 if reason=='move' and prop(a,'move') and prop(a,'swap') and P.boundary[b.values[ID]] then
  table.insert(P.current.swaps,{mover=a.values[ID],wall=b.values[ID],x=x,y=y,tx=tx,ty=ty})
 end
end
local function collect()
 if not active() or not featureindex then return end
 local c=P.current;local flags=c.flags;local all={};local controlled={}
 for _,u in ipairs(units or {}) do all[u.values[ID]]=u;if you(u) then table.insert(controlled,u) end end
 local function moved(id)
  local p,u=c.push[id],all[id];return p and u and (u.values[XPOS]~=p.x or u.values[YPOS]~=p.y)
 end
 if moved(P.carrier) then flags.carrier_transported=true end
 local changed=false;for id in pairs(P.original) do if moved(id) then changed=true end end
 local wall_count,hot=0,0
 for id in pairs(P.walls) do local u=all[id];if u then wall_count=wall_count+1;if prop(u,'hot') then hot=hot+1 end end end
 local insulated=false
 if hot==0 then insulated=true else
  insulated=#controlled>0
  for _,u in ipairs(controlled) do if prop(u,'melt') then insulated=false end end
 end
 if changed and wall_count>0 and insulated then flags.walls_insulated=true end
 local carrier=all[P.carrier]
 if carrier and carrier.strings[UNITNAME]~='keke' and prop(carrier,'move') then flags.mover_activated=true end
 for _,s in ipairs(c.swaps) do
  local a,b=all[s.mover],all[s.wall]
  if a and b and (s.x~=s.tx or s.y~=s.ty) and b.values[XPOS]==s.x and b.values[YPOS]==s.y
   and (a.values[XPOS]~=s.x or a.values[YPOS]~=s.y) then flags.wall_swapped=true end
 end
 if flags.wall_swapped then
  for _,u in ipairs(controlled) do
   local t=tile(u.values[XPOS],u.values[YPOS])
   if not P.chamber[t] and not P.barriers[t] then flags.chamber_exited=true end
  end
 end
 if flags.chamber_exited then
  for _,u in ipairs(controlled) do
   for _,goal in ipairs(units or {}) do
    local x,y=goal.values[XPOS],goal.values[YPOS]
    if prop(goal,'win') and math.abs(u.values[XPOS]-x)+math.abs(u.values[YPOS]-y)<=1 and floating(goal.fixed,u.fixed,x,y) then
     local free=true
     for _,b in ipairs(units or {}) do
      if b.values[XPOS]==x and b.values[YPOS]==y and floating(b.fixed,u.fixed,x,y) then
       if prop(b,'stop') or prop(b,'push') or prop(b,'shut') or prop(b,'defeat') or prop(b,'sink')
        or (prop(b,'hot') and prop(u,'melt')) then free=false end
      end
     end
     if free then flags.goal_accessible=true end
    end
   end
  end
 end
 c.push={};c.swaps={};record()
end
local old_json=GamebenchProgressJSON
function GamebenchProgressJSON(actions)
 if not active() then return old_json(actions) end
 local attempts={}
 for _,a in ipairs(P.attempts) do
  local snapshots={}
  for _,s in ipairs(a.snapshots) do
   local ids={};for _,id in ipairs(s.milestones) do table.insert(ids,'"'..id..'"') end
   table.insert(snapshots,'{"revision":'..s.revision..',"milestones":['..table.concat(ids,',')..']}')
  end
  table.insert(attempts,'{"id":'..a.id..',"snapshots":['..table.concat(snapshots,',')..']}')
 end
 return '"progress_collector":"baba-insulation-causal-v1","native_puzzle_actions":'..actions..',"progress_attempts":['..table.concat(attempts,',')..']'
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
 if active() and undobuffer and undobuffer[1] then P.undo[undobuffer[1]]=clone(P.current);P.current.push={};P.current.swaps={} end
end)
table.insert(mod_hook_functions.turn_end,collect)
table.insert(mod_hook_functions.level_win,collect)
table.insert(mod_hook_functions.undoed,function() if active() then P.restore=undobuffer and clone(P.undo[undobuffer[2]]) end end)
table.insert(mod_hook_functions.undoed_after,function() if active() then P.current=P.restore or fresh();P.restore=nil;record() end end)
