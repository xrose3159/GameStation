local directory=assert(os.getenv('GAMEBENCH_KRF_DIR'))
local json=require('json')
local real_time=love.timer.getTime
local virtual_time=0
local frame=0
local remaining=0
local boot=true
local active_id='bootstrap'
local last_id=nil
local last_command_number=0
local pending_ack=false
local notification_ack_frame=-120
local queued={}
local original_update=love.update
local original_present=love.graphics.present
local original_seed=love.math.setRandomSeed
love.math.setRandomSeed=function(...) return original_seed(20261019) end
math.randomseed(20261019)
love.timer.getTime=function() return virtual_time end
love.timer.getDelta=function() return 1/60 end
local names={'keypressed','keyreleased','mousepressed','mousereleased','wheelmoved','touchpressed','touchreleased','touchmoved','textinput','focus'}
local callbacks={}
for _,name in ipairs(names) do
 local f=love[name]
 if f then
  callbacks[name]=f
  love[name]=function(...) queued[#queued+1]={name=name,args={...}} end
 end
end
local function clean(v,depth)
 local t=type(v)
 if t=='number' then return v==v and math.abs(v)<math.huge and v or tostring(v) end
 if t=='string' or t=='boolean' then return v end
 if t~='table' or depth==0 then return nil end
 local out={}
 for k,x in pairs(v) do if type(k)=='string' or type(k)=='number' then out[tostring(k)]=clean(x,depth-1) end end
 return out
end
local event_seq=0
local terminal=nil
local episode=0
local reset_wave_order=function() end
local wave_context=setmetatable({}, {__mode='k'})
local queued_origin=setmetatable({}, {__mode='k'})
local insertion_generation={}
local enemy_identity=setmetatable({}, {__mode='k'})
local tick_before=nil
local tunnel_transfers=setmetatable({}, {__mode='k'})
local event_stream=assert(io.open(directory..'/native-events.jsonl','a'))
local function record(kind,data)
 event_seq=event_seq+1
 local g=package.loaded.game;local store=g and g.store or {}
 assert(event_stream:write(json.encode({seq=event_seq,episode=episode,frame=frame,tick=store.tick,kind=kind,data=data})..'\n'))
end
local function compact_entity(e)
 if not e then return nil end
 return {id=e.id,template_name=e.template_name,enemy=clean(e.enemy,2),health=clean(e.health,2),pos=clean(e.pos,1),tower=clean(e.tower,1),hero=clean(e.hero,1),nav_path=clean(e.nav_path,1),spawn_data=clean(e.spawn_data,3)}
end
local function install_observers()
local signal=require('hump.signal')
local emit=signal.emit
local wanted={['entity-killed']=true,['boss-killed']=true,['enemy-reached-goal']=true,['next-wave-ready']=true,['next-wave-sent']=true,['early-wave-called']=true,['game-victory']=true,['game-defeat']=true,['got-enemy-gold']=true}
signal.emit=function(name,...)
 if wanted[name] then
  local values={}
  for i=1,select('#',...) do
   local v=select(i,...)
   values[tostring(i)]=type(v)=='table' and v.id and compact_entity(v) or clean(v,2)
  end
  record(name,values)
  if name=='game-victory' or name=='game-defeat' then terminal=name end
 end
 return emit(name,...)
end
local simulation=require('simulation')
local init=simulation.init
simulation.init=function(...)
 episode=episode+1;terminal=nil;reset_wave_order()
 queued_origin=setmetatable({}, {__mode='k'});insertion_generation={}
 enemy_identity=setmetatable({}, {__mode='k'});tunnel_transfers=setmetatable({}, {__mode='k'})
 math.randomseed(20261019);original_seed(20261019)
 record('episode-seed',{seed=20261019})
 return init(...)
end
local insert=simulation.insert_entity
local function native_spawn_lineage(self,e)
 if os.getenv('GAMEBENCH_KRF_GRADIENT')~='1' then return nil end
 local U=package.loaded.script_utils
 for depth=2,12 do
  local info=debug.getinfo(depth,'f');if not info then break end
 if U and info.func==U.do_death_spawns then
   for index=1,16 do
    local name,value=debug.getlocal(depth,index);if not name then break end
    if name=='this' and type(value)=='table' and value.death_spawns and value.death_spawns.name==e.template_name then
     return {kind='native-death-continuation',parent_id=value.id,parent_template=value.template_name,quantity=value.death_spawns.quantity}
    end
   end
  end
 end
 for _,candidate in pairs(self.store and self.store.entities or {}) do
  if candidate.template_name=='mod_lycanthropy' and candidate.main_script and candidate.main_script.co==coroutine.running() then
   return {kind='native-lycan-transform',parent_id=candidate.modifier.target_id,spawn_hp=candidate.spawn_hp,spawn_hp_max=candidate.spawn_hp_max}
  end
 end
end
local function native_tunnel_context(self,e)
 local running=coroutine.running()
 for _,candidate in pairs(self.store and self.store.entities or {}) do
  if (candidate.template_name=='tunnel' or candidate.template_name=='twister') and candidate.main_script and candidate.main_script.co==running then
   return {kind=candidate.template_name=='tunnel' and 'native-tunnel-transfer' or 'native-twister-transfer',tunnel_id=candidate.id,tunnel=clean(candidate.tunnel,2),displacement_template=candidate.template_name}
  end
 end
end
local queue_remove=simulation.queue_remove_entity
simulation.queue_remove_entity=function(self,e,...)
 if e.enemy then
  local context=native_tunnel_context(self,e)
  if context then tunnel_transfers[e]=context;record(context.kind=='native-tunnel-transfer' and 'native-tunnel-picked' or 'native-twister-picked',{entity=compact_entity(e),transfer=context}) end
 end
 return queue_remove(self,e,...)
end
local queue_insert=simulation.queue_insert_entity
simulation.queue_insert_entity=function(self,e,...)
 if e.enemy then
  local context=wave_context[coroutine.running()]
  queued_origin[e]=native_tunnel_context(self,e) or context or native_spawn_lineage(self,e) or {kind='native-script'}
 end
 return queue_insert(self,e,...)
end
simulation.insert_entity=function(self,e,...)
 local result=insert(self,e,...)
 if self.store and self.store.entities[e.id]==e then
  local data=compact_entity(e)
  if e.enemy then
   insertion_generation[e.id]=(insertion_generation[e.id] or 0)+1
   data.pool_id=episode..':'..e.id..':'..insertion_generation[e.id]
   data.previous_pool_id=enemy_identity[e]
   if data.previous_pool_id then data.transfer=tunnel_transfers[e] end
   enemy_identity[e]=data.pool_id
   data.origin=queued_origin[e] or wave_context[coroutine.running()] or native_spawn_lineage(self,e) or {kind='native-script'}
   queued_origin[e]=nil;tunnel_transfers[e]=nil
  end
  record('entity-inserted',data)
  if tick_before and e.enemy and e.health and not tick_before[tostring(e.id)] then
   tick_before[tostring(e.id)]={hp=e.health.hp,hp_max=e.health.hp_max,dead=e.health.dead,template_name=e.template_name}
  end
 end
 return result
end
local function health_state(e)
 return {hp=e.health.hp,hp_max=e.health.hp_max,dead=e.health.dead,template_name=e.template_name}
end
local remove=simulation.remove_entity
simulation.remove_entity=function(self,e,...)
 if e.enemy then
  local id=tostring(e.id);local b=tick_before and tick_before[id]
  if b and (e.health.hp~=b.hp or e.health.hp_max~=b.hp_max) then
   record('enemy-health-tick',{entities={[id]={before=b,after=health_state(e)}}})
  end
  if tick_before then tick_before[id]=nil end
  local data=compact_entity(e);data.pool_id=enemy_identity[e];data.transfer=tunnel_transfers[e]
  record('enemy-removal-requested',data)
 end
 return remove(self,e,...)
end
local systems=require('systems')

-- Lock native same-tick wave-coroutine tie order by original creation order.
-- The native coroutine bodies, delays, wave data and combat systems are unchanged.
local native_create=coroutine.create
local next_thread_order=0
local thread_order=setmetatable({}, {__mode='k'})
local coroutine_proxy={}
for k,v in pairs(coroutine) do coroutine_proxy[k]=v end
coroutine_proxy.create=function(fn)
 local thread=native_create(fn)
 next_thread_order=next_thread_order+1;thread_order[thread]=next_thread_order
 for i=1,20 do
  local name,value=debug.getupvalue(fn,i)
  if not name then break end
  if name=='wave' and type(value)=='table' and value.path_index then
   wave_context[thread]={kind='native-wave-spawner',group=value.group_idx,path_index=value.path_index,delay=value.delay,creation_order=next_thread_order}
  end
 end
 record('native-wave-thread-created',{creation_order=next_thread_order})
 return thread
end
local wave_init=systems.wave_spawn.init
setfenv(wave_init,setmetatable({coroutine=coroutine_proxy},{__index=getfenv(wave_init)}))
local original_pairs=pairs
local wave_update=systems.wave_spawn.on_update
local active_store=nil
local last_order_signature=nil
reset_wave_order=function()
 next_thread_order=0
 thread_order=setmetatable({}, {__mode='k'})
 wave_context=setmetatable({}, {__mode='k'})
 active_store=nil;last_order_signature=nil
end
local function wave_pairs(t)
 if not active_store or t~=active_store.waves_active then return original_pairs(t) end
 local ordered={}
 for k,v in original_pairs(t) do
  assert(thread_order[v],'Native wave coroutine has no locked creation order')
  ordered[#ordered+1]={key=k,value=v,order=thread_order[v]}
 end
 table.sort(ordered,function(a,b) return a.order<b.order end)
 local ids={};for _,v in ipairs(ordered) do ids[#ids+1]=v.order end
 local signature=table.concat(ids,',')
 if signature~=last_order_signature then last_order_signature=signature;record('native-wave-order',{creation_order=ids}) end
 local i=0
 return function() i=i+1;local entry=ordered[i];if entry then return entry.key,entry.value end end,t,nil
end
setfenv(wave_update,setmetatable({pairs=wave_pairs},{__index=getfenv(wave_update)}))
systems.wave_spawn.on_update=function(self,dt,ts,store)
 active_store=store
 return wave_update(self,dt,ts,store)
end

local health_update=systems.health.on_update
systems.health.on_update=function(self,dt,ts,store)
 local before={}
 local pending_damage={}
 for _,damage in ipairs(store.damage_queue or {}) do
  pending_damage[#pending_damage+1]={damage=damage,applied_before=damage.damage_applied,result_before=damage.damage_result}
  local e=store.entities[damage.target_id]
  if e and e.enemy then before[tostring(e.id)]=compact_entity(e) end
 end
 local result=health_update(self,dt,ts,store)
 local damage={}
 for _,pending in ipairs(pending_damage) do
  local d=pending.damage
  if before[tostring(d.target_id)] and (d.damage_applied~=pending.applied_before or d.damage_result~=pending.result_before) then damage[#damage+1]=clean(d,2) end
 end
 if #damage>0 then
  local after={}
  for id,_ in pairs(before) do after[id]=compact_entity(store.entities[tonumber(id)]) end
  record('enemy-health-step',{before=before,after=after,damage=damage})
 end
 return result
end
local original_tick=simulation.do_tick
simulation.do_tick=function(self,...)
 local before={}
 for id,e in pairs(self.store.entities or {}) do
  if e.enemy and e.health then before[tostring(id)]={hp=e.health.hp,hp_max=e.health.hp_max,dead=e.health.dead,template_name=e.template_name} end
 end
 tick_before=before
 local result=original_tick(self,...)
 local changed={}
 for id,b in pairs(before) do
  local e=self.store.entities[tonumber(id)]
  if e and e.health and (e.health.hp~=b.hp or e.health.hp_max~=b.hp_max or e.health.dead~=b.dead) then
   changed[id]={before=b,after={hp=e.health.hp,hp_max=e.health.hp_max,dead=e.health.dead,template_name=e.template_name}}
  end
 end
 if next(changed) then record('enemy-health-tick',{entities=changed}) end
 tick_before=nil
 return result
end
end
local original_load=love.load
love.load=function(...)
 local result=original_load(...)
 install_observers()
 return result
end
local function progression()
 local storage=package.loaded.storage
 if not storage or not storage.active_slot_idx then return nil end
 local slot=storage:load_slot()
 if not slot then return nil end
 return {native_progress=clean(storage:get_slot_progress(slot),3),upgrades=clean(slot.upgrades,2),heroes=clean(slot.heroes,3)}
end
local function snapshot()
 local g=package.loaded.game
 local s=g and g.store or {}
 local d=package.loaded.director
 local result={progression=progression(),event_seq=event_seq,terminal=terminal,frame=frame,virtual_time=virtual_time,boot=boot,remaining=remaining,id=last_id,queued_inputs=#queued,screen=d and d.active_item and d.active_item.item_name,state={},entities={}}
 local gui=g and g.game_gui
 if gui then
  result.gui={mode=gui.mode,notification_visible=gui.notiview and not gui.notiview.hidden or false,
   pause_visible=gui.pauseview and not gui.pauseview.hidden or false}
 end
 result.episode=episode
 local api,version,vendor,device=love.graphics.getRendererInfo()
 result.renderer={api=api,version=version,vendor=vendor,device=device}
 for _,k in ipairs({'tick','tick_ts','ts','dt','tick_length','paused','level_idx','level_mode','level_difficulty','lives','player_gold','player_score','wave_group_number','wave_group_total','waves_finished','entity_count','entity_max','last_wave_ts','send_next_wave','force_next_wave','next_wave_group_ready','selected_hero','selected_hero_status','level','game_outcome'}) do result.state[k]=clean(s[k],k=='level' and 1 or 3) end
 for id,e in pairs(s.entities or {}) do
  local ent={}
  for _,k in ipairs({'id','template_name','pos','health','enemy','tower','hero','nav_path','nav_rally','soldier','count_group'}) do ent[k]=clean(e[k],k=='hero' and 5 or 3) end
  result.entities[tostring(id)]=ent
 end
 if os.getenv('GAMEBENCH_KRF_GRADIENT')=='1' then
  result.bosses={}
  for id,e in pairs(s.entities or {}) do
   if e.template_name and e.template_name:match('^eb_') and e.enemy and e.health then
    local b={id=id,template_name=e.template_name,health=clean(e.health,3),phase=e.phase,pieces={}}
    local co=e.main_script and e.main_script.co
    if co and coroutine.status(co)=='suspended' then
     for depth=1,12 do
      if not debug.getinfo(co,depth,'f') then break end
      for index=1,100 do
       local name,value=debug.getlocal(co,depth,index);if not name then break end
       if name=='death_cycles' or name=='pieces_alive' or name=='is_in_pieces' or name=='hp_per_piece' then b[name]=value end
       if name=='pieces' or name=='pieces_returned' then
        local rows={};for _,p in ipairs(value or {}) do rows[#rows+1]={id=p.id,hp=p.health.hp,hp_max=p.health.hp_max,dead=p.health.dead,recovered=p.recovered,call_back=p.call_back} end
        b[name]=rows
       end
      end
     end
    end
    result.bosses[#result.bosses+1]=b
   end
  end
 end
 return result
end
local function write(name,data)
 local f=assert(io.open(directory..'/'..name..'.tmp','w'));f:write(json.encode(data));f:close();assert(os.rename(directory..'/'..name..'.tmp',directory..'/'..name..'.json'))
end
local function write_native_contract()
 local W=require('wave_db');local E=require('entity_db');local game=require('game')
 local templates={}
 local groups=W:groups()
 for _,group in pairs(groups) do
  for _,wave in pairs(group.waves) do
   for _,spawn in ipairs(wave.spawns) do
    for _,name in ipairs({spawn.creep,spawn.creep_aux}) do
     if name and not templates[name] then
      local e=E:get_template(name)
      assert(e and e.enemy and e.health,'Native wave enemy template unavailable: '..tostring(name))
      templates[name]={template_name=name,enemy=clean(e.enemy,3),health=clean(e.health,3),death_spawns=clean(e.death_spawns,3)}
     end
    end
   end
  end
 end
 if os.getenv('GAMEBENCH_KRF_GRADIENT')=='1' then
  for name,e in pairs(E.entities) do
   if e.enemy and e.health then
    templates[name]={template_name=name,enemy=clean(e.enemy,3),health=clean(e.health,3),
     death_spawns=clean(e.death_spawns,3),cannibalize=clean(e.cannibalize,3),
     transform=clean(e.transform,3),moon=clean(e.moon,3)}
   end
  end
 end
 write('native-task-contract',{level=game.store.level_idx,mode=game.store.level_mode,difficulty=game.store.level_difficulty,groups=clean(groups,8),templates=templates,scope='Original loaded waves and difficulty-patched templates; scripted spawns and revivals require separate ledger treatment'})
end
local baseline_episode=0
local last_heartbeat=-1
love.update=function(dt)
 if not boot and remaining==0 then
  local f=io.open(directory..'/clock-command.json','r')
  if f then
   local raw=f:read('*a');f:close();os.remove(directory..'/clock-command.json')
   local ok,c=pcall(json.decode,raw)
   if not ok or type(c)~='table' or type(c.id)~='string' or type(c.frames)~='number' or c.frames<1 or c.frames>600 or c.frames~=math.floor(c.frames) or not c.id:match('^command%-%d+$') or tonumber(c.id:match('%d+$'))~=last_command_number+1 then
    write('clock-error',{message='invalid or duplicate command',raw=raw})
   else last_command_number=last_command_number+1;active_id=c.id;remaining=c.frames;return end
  end
 end
 if boot or remaining>0 then
  local bd=package.loaded.director
  if boot and bd and bd.active_item and bd.active_item.item_name=='comics' and not bd.active_item.playing and not bd.active_item.skipping then
   callbacks.keypressed('space','space',false)
   if callbacks.keyreleased then callbacks.keyreleased('space','space') end
   record('bootstrap-input',{key='space',screen='comics'})
  end
  local bg=package.loaded.game
  local gg=bg and bg.game_gui
  if boot and os.getenv('GAMEBENCH_KRF_GRADIENT')=='1' and gg and gg.notiview and not gg.notiview.hidden and frame-notification_ack_frame>=60 then
   -- Setup only: invoke the original notification's sole OK callback.
   -- This performs its normal hide/seen-history logic without gameplay input.
   local buttons={}
   for _,child in ipairs(gg.notiview.children or {}) do
    if type(child.on_click)=='function' and not child.hidden then buttons[#buttons+1]=child end
   end
   assert(#buttons==1,'Original notification OK button is ambiguous')
   buttons[1]:on_click()
   notification_ack_frame=frame
   record('bootstrap-input',{button_id=buttons[1].id,text=buttons[1].text,screen='original-notification'})
  end
  local inputs=queued;queued={}
  for _,e in ipairs(inputs) do callbacks[e.name](unpack(e.args)) end
  virtual_time=virtual_time+1/60;frame=frame+1
  original_update(1/60)
  local d=package.loaded.director;local g=package.loaded.game
  if not boot and episode>baseline_episode and d and d.active_item==g and g.store and g.store.tick and g.store.tick>=120 and g.store.wave_group_number==0 then
   baseline_episode=episode
   write('episode-bootstrap-'..episode,snapshot())
  end
  local gui=g and g.game_gui
  local modal=gui and ((gui.notiview and not gui.notiview.hidden) or (gui.pauseview and not gui.pauseview.hidden))
  if boot and d and d.active_item==g and g.store and g.store.tick and g.store.tick>=120 and g.store.next_wave_group_ready and not modal then write_native_contract();baseline_episode=episode;boot=false;remaining=0;pending_ack=true
  elseif not boot then remaining=remaining-1;if terminal then remaining=0 end;if remaining==0 then pending_ack=true end end
 end
 local now=real_time()
 if now-last_heartbeat>=1 then last_heartbeat=now;assert(event_stream:flush());write('clock-heartbeat',snapshot()) end
end
love.graphics.present=function(...)
 local result=original_present(...)
 if pending_ack then
  pending_ack=false;last_id=active_id
  assert(event_stream:flush())
  local state=snapshot();write('clock-ack',state)
  write('checkpoint-'..last_id,state)
 end
 return result
end
local original_error_handler=love.errhand
love.errhand=function(message)
 pcall(function() event_stream:flush() end)
 local f=io.open(directory..'/native-error.tmp','w')
 if f then f:write(json.encode({message=tostring(message),traceback=debug.traceback(),frame=frame}));f:close();os.rename(directory..'/native-error.tmp',directory..'/native-error.json') end
 return original_error_handler(message)
end
