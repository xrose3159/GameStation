GameData = {["save_version"] = 1, ["language"] = 1, ["network"] = 5, ["networkMax"] = 7, ["overflow"] = 0, ["seed"] = 20261029, ["new_enemies"] = 0, ["new_missions"] = 0, ["new_equip"] = 0, ["difficulty"] = 1, ["new_abilities"] = 0, ["ach_info"] = {["squad"] = "Archive_A", ["trackers"] = {["Detritus_B_2"] = 0, ["Global_Challenge_Power"] = 0, ["Archive_A_1"] = 0, ["Archive_B_2"] = 0, ["Rust_A_2"] = 0, ["Rust_A_3"] = 0, ["Pinnacle_A_3"] = 0, ["Archive_B_1"] = 0, ["Pinnacle_B_3"] = 0, ["Detritus_B_1"] = 0, ["Pinnacle_B_1"] = 0, ["Global_Island_Mechs"] = 0, ["Global_Island_Building"] = 0, ["Squad_Mist_1"] = 0, ["Squad_Spiders_1"] = 0, ["Squad_Mist_2"] = 0, ["Squad_Heat_1"] = 0, ["Squad_Cataclysm_1"] = 0, ["Squad_Cataclysm_2"] = 0, ["Squad_Cataclysm_3"] = 0, },
},


["current"] = {["score"] = 0, ["time"] = 9386.101562, ["kills"] = 0, ["damage"] = 0, ["failures"] = 0, ["difficulty"] = 1, ["victory"] = false, ["squad"] = 0, 
["mechs"] = {"PunchMech", "TankMech", "ArtiMech", },
["colors"] = {0, 0, 0, },
["weapons"] = {"Prime_Punchmech", "", "Brute_Tankmech", "", "Ranged_Artillerymech", "", },
["pilot0"] = {["id"] = "Pilot_Original", ["name"] = "Ralph Karlsson", ["name_id"] = "Pilot_Original_Name", ["renamed"] = false, ["skill1"] = 2, ["skill2"] = 3, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["pilot1"] = {["id"] = "Pilot_Detritus", ["name"] = "Jill Ferry", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 0, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["pilot2"] = {["id"] = "Pilot_Archive", ["name"] = "Elijah Tigani", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 0, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
},
["current_squad"] = 0, }
 

RegionData = {
["sector"] = 0, ["island"] = 2, ["secret"] = false, 
["island0"] = {["corporation"] = "Corp_Grass", ["id"] = 0, ["secured"] = false, },
["island1"] = {["corporation"] = "Corp_Desert", ["id"] = 1, ["secured"] = false, },
["island2"] = {["corporation"] = "Corp_Snow", ["id"] = 2, ["secured"] = false, },
["island3"] = {["corporation"] = "Corp_Factory", ["id"] = 3, ["secured"] = false, },

["turn"] = 0, ["iTower"] = 5, ["quest_tracker"] = 0, ["quest_id"] = 0, ["podRewards"] = {CreateEffect({pilot = "random",cores = 1,}), },


["region0"] = {["mission"] = "Mission5", ["state"] = 0, ["name"] = "The Tundra", },

["region1"] = {["mission"] = "Mission7", ["state"] = 0, ["name"] = "Cryogenic Labs", },

["region2"] = {["mission"] = "Mission2", ["state"] = 0, ["name"] = "Shielded Vaults", },

["region3"] = {["mission"] = "Mission6", ["player"] = {["battle_type"] = 0, ["iCurrentTurn"] = 0, ["iTeamTurn"] = 1, ["iState"] = 4, ["sMission"] = "Mission6", ["iMissionType"] = 0, ["sBriefingMessage"] = "Mission_FreezeMines_Briefing_CEO_Snow_1", ["podReward"] = CreateEffect({}), ["secret"] = false, ["spawn_needed"] = false, ["env_time"] = 1000, ["actions"] = 0, ["iUndoTurn"] = 1, ["aiState"] = 0, ["aiDelay"] = 0.000000, ["aiSeed"] = 1480509186, ["victory"] = 2, ["undo_pawns"] = {},


["map_data"] = {["version"] = 7, ["dimensions"] = Point( 8, 8 ), ["name"] = "snow3", ["enemy_kills"] = 0, 
["map"] = {{["loc"] = Point( 0, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 81, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 2 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 85, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 85, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 5 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 119, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 1, 1 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 1, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 193, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 1, 5 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 237, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 1, 6 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 2, 3 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 2, 4 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 2, 5 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 2, 7 ), ["terrain"] = 5, },
{["loc"] = Point( 3, 0 ), ["terrain"] = 5, },
{["loc"] = Point( 3, 2 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 200, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 3, 3 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 3, 4 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 3, 5 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 3, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 3, 7 ), ["terrain"] = 5, },
{["loc"] = Point( 4, 0 ), ["terrain"] = 5, },
{["loc"] = Point( 4, 1 ), ["terrain"] = 3, },
{["loc"] = Point( 4, 5 ), ["terrain"] = 5, },
{["loc"] = Point( 4, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 0 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 1 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 2 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 4 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 5 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 1 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 2 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 3 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 4 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 5 ), ["terrain"] = 3, },
{["loc"] = Point( 6, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 7 ), ["terrain"] = 3, },
{["loc"] = Point( 7, 0 ), ["terrain"] = 3, },
{["loc"] = Point( 7, 1 ), ["terrain"] = 3, },
{["loc"] = Point( 7, 2 ), ["terrain"] = 5, },
{["loc"] = Point( 7, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 7, 7 ), ["terrain"] = 5, },
},
["spawns"] = {"Scarab1", "Leaper1", "Jelly_Armor1", "Scarab1", },
["spawn_ids"] = {8, 9, 10, 11, },
["spawn_points"] = {Point(5,3), Point(7,4), Point(7,5), Point(7,3), },
["zones"] = {},
["tags"] = {"generic", "snow", "water", },
["pawn_count"] = 0, ["blocked_points"] = {},
["blocked_type"] = {},
},


},
["state"] = 1, ["name"] = "Ice Forest", },

["region4"] = {["mission"] = "Mission4", ["player"] = {["battle_type"] = 0, ["iCurrentTurn"] = 0, ["iTeamTurn"] = 1, ["iState"] = 4, ["sMission"] = "Mission4", ["iMissionType"] = 0, ["sBriefingMessage"] = "Mission_FreezeMines_Briefing_CEO_Snow_1", ["podReward"] = CreateEffect({}), ["secret"] = false, ["spawn_needed"] = false, ["env_time"] = 1000, ["actions"] = 0, ["iUndoTurn"] = 1, ["aiState"] = 0, ["aiDelay"] = 0.000000, ["aiSeed"] = 1440042041, ["victory"] = 2, ["undo_pawns"] = {},


["map_data"] = {["version"] = 7, ["dimensions"] = Point( 8, 8 ), ["name"] = "snow3", ["enemy_kills"] = 0, 
["map"] = {{["loc"] = Point( 0, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 78, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 2 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 77, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 86, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 5 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 84, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 1, 2 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 1, 3 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 1, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 230, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 1, 5 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 237, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 2, 0 ), ["terrain"] = 6, },
{["loc"] = Point( 2, 2 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 2, 3 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 2, 5 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 2, 6 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 2, 7 ), ["terrain"] = 5, },
{["loc"] = Point( 3, 0 ), ["terrain"] = 5, },
{["loc"] = Point( 3, 1 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 3, 2 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 208, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 3, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 3, 7 ), ["terrain"] = 5, },
{["loc"] = Point( 4, 0 ), ["terrain"] = 5, },
{["loc"] = Point( 4, 1 ), ["terrain"] = 3, },
{["loc"] = Point( 4, 2 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 4, 5 ), ["terrain"] = 5, },
{["loc"] = Point( 4, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 0 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 1 ), ["terrain"] = 3, },
{["loc"] = Point( 5, 2 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 4 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 5 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 1 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 2 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 3 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 4 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 5 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 7 ), ["terrain"] = 5, },
{["loc"] = Point( 7, 0 ), ["terrain"] = 3, },
{["loc"] = Point( 7, 1 ), ["terrain"] = 5, },
{["loc"] = Point( 7, 2 ), ["terrain"] = 5, },
{["loc"] = Point( 7, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 7, 7 ), ["terrain"] = 5, },
},
["rain"] = 3, ["rain_type"] = 2, ["spawns"] = {"Hornet1", "Hornet1", "Scarab1", "Leaper1", },
["spawn_ids"] = {12, 13, 14, 15, },
["spawn_points"] = {Point(7,4), Point(7,3), Point(5,3), Point(7,5), },
["zones"] = {},
["tags"] = {"generic", "snow", "water", },
["pawn_count"] = 0, ["blocked_points"] = {},
["blocked_type"] = {},
},


},
["state"] = 1, ["name"] = "A.I. Training", },

["region5"] = {["mission"] = "", ["state"] = 2, ["name"] = "Corporate HQ", ["objectives"] = {},
},

["region6"] = {["mission"] = "Mission3", ["player"] = {["battle_type"] = 0, ["iCurrentTurn"] = 0, ["iTeamTurn"] = 6, ["iState"] = 3, ["sMission"] = "Mission3", ["iMissionType"] = 0, ["sBriefingMessage"] = "Mission_FreezeMines_Briefing_CEO_Snow_1", ["podReward"] = CreateEffect({}), ["secret"] = false, ["spawn_needed"] = false, ["env_time"] = 1000, ["actions"] = 0, ["iUndoTurn"] = 1, ["aiState"] = 0, ["aiDelay"] = 0.000000, ["aiSeed"] = 96176224, ["victory"] = 2, ["undo_pawns"] = {},


["map_data"] = {["version"] = 7, ["dimensions"] = Point( 8, 8 ), ["name"] = "snow3", ["enemy_kills"] = 0, 
["map"] = {{["loc"] = Point( 0, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 119, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 2 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 81, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 81, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 5 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 86, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 1, 3 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 1, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 200, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 1, 5 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 233, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 2, 4 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 2, 7 ), ["terrain"] = 5, },
{["loc"] = Point( 3, 0 ), ["terrain"] = 5, },
{["loc"] = Point( 3, 1 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 3, 2 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 200, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 3, 4 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 3, 5 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 3, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 3, 7 ), ["terrain"] = 5, },
{["loc"] = Point( 4, 0 ), ["terrain"] = 5, },
{["loc"] = Point( 4, 1 ), ["terrain"] = 5, },
{["loc"] = Point( 4, 2 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 4, 3 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 4, 5 ), ["terrain"] = 3, },
{["loc"] = Point( 4, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 0 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 1 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 2 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 3 ), ["terrain"] = 0, ["item"] = "Freeze_Mine", },
{["loc"] = Point( 5, 4 ), ["terrain"] = 5, },
{["loc"] = Point( 5, 5 ), ["terrain"] = 3, },
{["loc"] = Point( 5, 6 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 0 ), ["terrain"] = 0, },
{["loc"] = Point( 6, 1 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 2 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 3 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 4 ), ["terrain"] = 5, },
{["loc"] = Point( 6, 5 ), ["terrain"] = 3, },
{["loc"] = Point( 6, 6 ), ["terrain"] = 3, },
{["loc"] = Point( 6, 7 ), ["terrain"] = 3, },
{["loc"] = Point( 7, 0 ), ["terrain"] = 5, },
{["loc"] = Point( 7, 1 ), ["terrain"] = 5, },
{["loc"] = Point( 7, 2 ), ["terrain"] = 5, },
{["loc"] = Point( 7, 3 ), ["terrain"] = 0, },
{["loc"] = Point( 7, 4 ), ["terrain"] = 0, },
{["loc"] = Point( 7, 5 ), ["terrain"] = 0, },
{["loc"] = Point( 7, 6 ), ["terrain"] = 3, },
{["loc"] = Point( 7, 7 ), ["terrain"] = 5, },
},
["pod"] = Point(4,4), ["spawns"] = {},
["spawn_ids"] = {},
["spawn_points"] = {},
["zones"] = {},
["tags"] = {"generic", "snow", "water", },


["pawn1"] = {["type"] = "PunchMech", ["name"] = "", ["id"] = 0, ["mech"] = true, ["offset"] = 0, 
["reactor"] = {["iNormalPower"] = 0, ["iUsedPower"] = 0, ["iBonusPower"] = 0, ["iUsedBonus"] = 0, ["iUndoPower"] = 0, ["iUsedUndo"] = 0, },
["movePower"] = {0, },
["healthPower"] = {0, },
["primary"] = "Prime_Punchmech", ["primary_power"] = {},
["primary_power_class"] = false, ["primary_mod1"] = {0, 0, },
["primary_mod2"] = {0, 0, 0, },
["primary_damaged"] = false, ["primary_starting"] = true, ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Original", ["name"] = "Ralph Karlsson", ["name_id"] = "Pilot_Original_Name", ["renamed"] = false, ["skill1"] = 2, ["skill2"] = 3, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = true, ["health"] = 3, ["max_health"] = 3, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(-1,-1), ["last_location"] = Point(6,3), ["bActive"] = true, ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 0, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn2"] = {["type"] = "TankMech", ["name"] = "", ["id"] = 1, ["mech"] = true, ["offset"] = 0, 
["reactor"] = {["iNormalPower"] = 0, ["iUsedPower"] = 0, ["iBonusPower"] = 0, ["iUsedBonus"] = 0, ["iUndoPower"] = 0, ["iUsedUndo"] = 0, },
["movePower"] = {0, },
["healthPower"] = {0, },
["primary"] = "Brute_Tankmech", ["primary_power"] = {},
["primary_power_class"] = false, ["primary_mod1"] = {0, 0, },
["primary_mod2"] = {0, 0, 0, },
["primary_damaged"] = false, ["primary_starting"] = true, ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Detritus", ["name"] = "Jill Ferry", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 0, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = true, ["health"] = 3, ["max_health"] = 3, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(-1,-1), ["last_location"] = Point(-1,-1), ["bActive"] = true, ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 1, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn3"] = {["type"] = "ArtiMech", ["name"] = "", ["id"] = 2, ["mech"] = true, ["offset"] = 0, 
["reactor"] = {["iNormalPower"] = 0, ["iUsedPower"] = 0, ["iBonusPower"] = 0, ["iUsedBonus"] = 0, ["iUndoPower"] = 0, ["iUsedUndo"] = 0, },
["movePower"] = {0, },
["healthPower"] = {0, },
["primary"] = "Ranged_Artillerymech", ["primary_power"] = {},
["primary_power_class"] = false, ["primary_mod1"] = {0, },
["primary_mod2"] = {0, 0, 0, },
["primary_damaged"] = false, ["primary_starting"] = true, ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Archive", ["name"] = "Elijah Tigani", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 0, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = true, ["health"] = 2, ["max_health"] = 2, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(-1,-1), ["last_location"] = Point(-1,-1), ["bActive"] = true, ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 2, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn4"] = {["type"] = "Jelly_Armor1", ["name"] = "", ["id"] = 16, ["mech"] = false, ["offset"] = 2, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 2, ["max_health"] = 2, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(7,4), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iMutation"] = 5, ["iOwner"] = 16, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn5"] = {["type"] = "Hornet1", ["name"] = "", ["id"] = 17, ["mech"] = false, ["offset"] = 0, ["primary"] = "HornetAtk1", ["primary_uses"] = 1, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 2, ["max_health"] = 2, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(7,3), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iMutation"] = 5, ["iOwner"] = 17, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn6"] = {["type"] = "Hornet1", ["name"] = "", ["id"] = 18, ["mech"] = false, ["offset"] = 0, ["primary"] = "HornetAtk1", ["primary_uses"] = 1, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 2, ["max_health"] = 2, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(7,5), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 1065353216, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iMutation"] = 5, ["iOwner"] = 18, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn7"] = {["type"] = "Leaper1", ["name"] = "", ["id"] = 19, ["mech"] = false, ["offset"] = 0, ["primary"] = "LeaperAtk1", ["primary_uses"] = 1, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 1, ["max_health"] = 1, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(6,0), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 30148095, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iMutation"] = 5, ["iOwner"] = 19, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },
["pawn_count"] = 7, ["blocked_points"] = {},
["blocked_type"] = {},
},


},
["state"] = 1, ["name"] = "Sub-Zero Range", },

["region7"] = {["mission"] = "Mission1", ["state"] = 0, ["name"] = "Lifeless Basin", },
["iBattleRegion"] = 6, }
 

GAME = { 
["WeaponDeck"] = { 
[31] = "Ranged_Ignite", 
[2] = "Prime_Lasermech", 
[8] = "Prime_Flamethrower", 
[32] = "Ranged_ScatterShot", 
[33] = "Ranged_BackShot", 
[34] = "Ranged_SmokeBlast", 
[35] = "Ranged_Fireball", 
[9] = "Prime_Areablast", 
[36] = "Ranged_RainingVolley", 
[37] = "Ranged_Wide", 
[38] = "Ranged_Dual", 
[39] = "Science_Pullmech", 
[10] = "Prime_Spear", 
[40] = "Science_Gravwell", 
[41] = "Science_Swap", 
[42] = "Science_Repulse", 
[43] = "Science_AcidShot", 
[11] = "Prime_Leap", 
[44] = "Science_Confuse", 
[45] = "Science_SmokeDefense", 
[46] = "Science_Shield", 
[3] = "Prime_ShieldBash", 
[12] = "Prime_SpinFist", 
[48] = "Science_LocalShield", 
[49] = "Science_PushBeam", 
[50] = "Support_Boosters", 
[51] = "Support_Smoke", 
[13] = "Prime_Sword", 
[52] = "Support_Refrigerate", 
[53] = "Support_Destruct", 
[54] = "DeploySkill_ShieldTank", 
[55] = "DeploySkill_Tank", 
[14] = "Prime_Smash", 
[56] = "Support_Force", 
[57] = "Support_SmokeDrop", 
[58] = "Support_Repair", 
[59] = "Support_Wind", 
[15] = "Brute_Jetmech", 
[60] = "Support_Blizzard", 
[61] = "Passive_FlameImmune", 
[62] = "Passive_Electric", 
[1] = "Prime_Lightning", 
[4] = "Prime_Rockmech", 
[16] = "Brute_Mirrorshot", 
[64] = "Passive_MassRepair", 
[65] = "Passive_Defenses", 
[66] = "Passive_Burrows", 
[17] = "Brute_PhaseShot", 
[68] = "Passive_Psions", 
[69] = "Passive_Boosters", 
[70] = "Passive_Medical", 
[18] = "Brute_Grapple", 
[72] = "Passive_ForceAmp", 
[73] = "Passive_CritDefense", 
[19] = "Brute_Shrapnel", 
[5] = "Prime_RightHook", 
[20] = "Brute_Sniper", 
[21] = "Brute_Shockblast", 
[22] = "Brute_Beetle", 
[23] = "Brute_Unstable", 
[6] = "Prime_RocketPunch", 
[24] = "Brute_Heavyrocket", 
[25] = "Brute_Splitshot", 
[26] = "Brute_Bombrun", 
[27] = "Brute_Sonic", 
[7] = "Prime_Shift", 
[28] = "Ranged_Rockthrow", 
[29] = "Ranged_Defensestrike", 
[71] = "Passive_FriendlyFire", 
[67] = "Passive_AutoShields", 
[30] = "Ranged_Rocket", 
[63] = "Passive_Leech", 
[47] = "Science_FireBeam" 
}, 
["PodWeaponDeck"] = { 
[27] = "DeploySkill_ShieldTank", 
[2] = "Prime_Spear", 
[38] = "Passive_Defenses", 
[3] = "Prime_Leap", 
[4] = "Prime_SpinFist", 
[5] = "Prime_Sword", 
[6] = "Prime_Smash", 
[7] = "Brute_Grapple", 
[8] = "Brute_Sniper", 
[10] = "Brute_Beetle", 
[12] = "Brute_Bombrun", 
[14] = "Ranged_SmokeBlast", 
[16] = "Ranged_RainingVolley", 
[20] = "Science_FireBeam", 
[24] = "Support_Smoke", 
[28] = "DeploySkill_Tank", 
[32] = "Support_Wind", 
[40] = "Passive_AutoShields", 
[33] = "Support_Blizzard", 
[41] = "Passive_Psions", 
[17] = "Ranged_Dual", 
[21] = "Science_LocalShield", 
[25] = "Support_Refrigerate", 
[29] = "Support_Force", 
[34] = "Passive_FlameImmune", 
[42] = "Passive_Boosters", 
[9] = "Brute_Shockblast", 
[11] = "Brute_Heavyrocket", 
[13] = "Brute_Sonic", 
[15] = "Ranged_Fireball", 
[18] = "Science_SmokeDefense", 
[22] = "Science_PushBeam", 
[26] = "Support_Destruct", 
[30] = "Support_SmokeDrop", 
[36] = "Passive_Leech", 
[44] = "Passive_FriendlyFire", 
[46] = "Passive_CritDefense", 
[39] = "Passive_Burrows", 
[43] = "Passive_Medical", 
[37] = "Passive_MassRepair", 
[45] = "Passive_ForceAmp", 
[35] = "Passive_Electric", 
[1] = "Prime_Areablast", 
[19] = "Science_Shield", 
[23] = "Support_Boosters", 
[31] = "Support_Repair" 
}, 
["PilotDeck"] = { 
[7] = "Pilot_Genius", 
[1] = "Pilot_Soldier", 
[2] = "Pilot_Youth", 
[4] = "Pilot_Aquatic", 
[8] = "Pilot_Recycler", 
[9] = "Pilot_Assassin", 
[5] = "Pilot_Medic", 
[10] = "Pilot_Leader", 
[3] = "Pilot_Warrior", 
[6] = "Pilot_Hotshot", 
[11] = "Pilot_Repairman" 
}, 
["Enemies"] = { 
[1] = { 
[6] = "Crab", 
[2] = "Hornet", 
[3] = "Scorpion", 
[1] = "Firefly", 
[4] = "Jelly_Health", 
[5] = "Blobber", 
["island"] = 1 
}, 
[2] = { 
[6] = "Blobber", 
[2] = "Scorpion", 
[3] = "Firefly", 
[1] = "Scarab", 
[4] = "Jelly_Explode", 
[5] = "Beetle", 
["island"] = 2 
}, 
[4] = { 
[6] = "Spider", 
[2] = "Firefly", 
[3] = "Hornet", 
[1] = "Scorpion", 
[4] = "Jelly_Regen", 
[5] = "Beetle", 
["island"] = 4 
}, 
[3] = { 
[6] = "Digger", 
[2] = "Leaper", 
[3] = "Scarab", 
[1] = "Hornet", 
[4] = "Jelly_Armor", 
[5] = "Centipede", 
["island"] = 3 
} 
}, 
["PodDeck"] = { 
[1] = { 
["cores"] = 1 
}, 
[2] = { 
["cores"] = 1 
}, 
[3] = { 
["cores"] = 1 
}, 
[4] = { 
["cores"] = 1, 
["weapon"] = "random" 
}, 
[5] = { 
["cores"] = 1, 
["weapon"] = "random" 
}, 
[6] = { 
["cores"] = 1, 
["weapon"] = "random" 
}, 
[7] = { 
["cores"] = 1, 
["weapon"] = "random" 
}, 
[8] = { 
["cores"] = 1, 
["pilot"] = "random" 
}, 
[9] = { 
["cores"] = 1, 
["pilot"] = "random" 
} 
}, 
["Bosses"] = { 
[1] = "Mission_FireflyBoss", 
[2] = "Mission_HornetBoss", 
[4] = "Mission_BeetleBoss", 
[3] = "Mission_BlobBoss" 
}, 
["Island"] = 3, 
["Missions"] = { 
[1] = { 
["ID"] = "Mission_FreezeMines", 
["BonusObjs"] = { 
[1] = 5 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "snow3" 
} 
}, 
[2] = { 
["ID"] = "Mission_FreezeMines", 
["BonusObjs"] = { 
[1] = 5 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "snow3" 
} 
}, 
[3] = { 
["BonusObjs"] = { 
[1] = 5 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "snow3" 
}, 
["BlockedSpawns"] = 0, 
["MineLocations"] = { 
[1] = Point( 3, 5 ), 
[2] = Point( 3, 1 ), 
[3] = Point( 1, 3 ), 
[4] = Point( 5, 3 ), 
[5] = Point( 4, 3 ), 
[6] = Point( 2, 4 ), 
[7] = Point( 3, 4 ), 
[8] = Point( 4, 2 ) 
}, 
["Spawner"] = { 
["used_bosses"] = 0, 
["num_spawns"] = 4, 
["curr_weakRatio"] = { 
[1] = 0, 
[2] = 1 
}, 
["curr_upgradeRatio"] = { 
[1] = 0, 
[2] = 1 
}, 
["upgrade_streak"] = 0, 
["num_bosses"] = 0, 
["pawn_counts"] = { 
["Jelly_Armor"] = 1, 
["Hornet"] = 2, 
["Leaper"] = 1 
} 
}, 
["LiveEnvironment"] = { 
}, 
["ID"] = "Mission_FreezeMines", 
["VoiceEvents"] = { 
}, 
["MineCount"] = 8, 
["PowerStart"] = 5 
}, 
[4] = { 
["BonusObjs"] = { 
[1] = 5 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "snow3" 
}, 
["MineLocations"] = { 
[1] = Point( 2, 3 ), 
[2] = Point( 2, 6 ), 
[3] = Point( 3, 1 ), 
[4] = Point( 4, 2 ), 
[5] = Point( 2, 5 ), 
[6] = Point( 1, 2 ), 
[7] = Point( 1, 3 ), 
[8] = Point( 2, 2 ) 
}, 
["Spawner"] = { 
["used_bosses"] = 0, 
["num_spawns"] = 4, 
["curr_weakRatio"] = { 
[1] = 1, 
[2] = 1 
}, 
["curr_upgradeRatio"] = { 
[1] = 0, 
[2] = 1 
}, 
["upgrade_streak"] = 0, 
["num_bosses"] = 0, 
["pawn_counts"] = { 
["Hornet"] = 2, 
["Leaper"] = 1, 
["Scarab"] = 1 
} 
}, 
["LiveEnvironment"] = { 
}, 
["ID"] = "Mission_FreezeMines", 
["VoiceEvents"] = { 
}, 
["MineCount"] = 8 
}, 
[5] = { 
["ID"] = "Mission_FreezeMines", 
["BonusObjs"] = { 
[1] = 5 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "snow3" 
} 
}, 
[6] = { 
["BonusObjs"] = { 
[1] = 5 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "snow3" 
}, 
["MineLocations"] = { 
[1] = Point( 2, 3 ), 
[2] = Point( 1, 6 ), 
[3] = Point( 2, 5 ), 
[4] = Point( 1, 1 ), 
[5] = Point( 3, 5 ), 
[6] = Point( 3, 3 ), 
[7] = Point( 2, 4 ), 
[8] = Point( 3, 4 ) 
}, 
["Spawner"] = { 
["used_bosses"] = 0, 
["num_spawns"] = 4, 
["curr_weakRatio"] = { 
[1] = 1, 
[2] = 1 
}, 
["curr_upgradeRatio"] = { 
[1] = 0, 
[2] = 1 
}, 
["upgrade_streak"] = 0, 
["num_bosses"] = 0, 
["pawn_counts"] = { 
["Jelly_Armor"] = 1, 
["Scarab"] = 2, 
["Leaper"] = 1 
} 
}, 
["LiveEnvironment"] = { 
}, 
["ID"] = "Mission_FreezeMines", 
["VoiceEvents"] = { 
}, 
["MineCount"] = 8 
}, 
[7] = { 
["ID"] = "Mission_FreezeMines", 
["BonusObjs"] = { 
[1] = 5 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "snow3" 
} 
}, 
[8] = { 
["ID"] = "Mission_BlobBoss", 
["BonusObjs"] = { 
[1] = 1 
}, 
["AssetId"] = "Str_Tower" 
} 
}, 
["SeenPilots"] = { 
[1] = "Pilot_Original", 
[2] = "Pilot_Detritus", 
[4] = "Pilot_Miner", 
[3] = "Pilot_Archive" 
} 
}

 

SquadData = {
["money"] = 0, ["cores"] = 0, ["bIsFavor"] = false, ["repairs"] = 0, ["CorpReward"] = {CreateEffect({weapon = "Ranged_Ice",}), CreateEffect({skill1 = "Reactor",skill2 = "Grid",pilot = "Pilot_Miner",}), CreateEffect({power = 2,}), },
["RewardClaimed"] = false, 
["skip_pawns"] = true, 

["storage_size"] = 3, ["CorpStore"] = {CreateEffect({weapon = "DeploySkill_PullTank",money = -2,}), CreateEffect({weapon = "Support_Missiles",money = -2,}), CreateEffect({stock = 0,}), CreateEffect({stock = 0,}), CreateEffect({money = -3,stock = -1,cores = 1,}), CreateEffect({money = -1,power = 1,stock = -1,}), },
["island_store_count"] = 0, ["store_undo_size"] = 0, }
 

