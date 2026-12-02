GameData = {["save_version"] = 1, ["language"] = 1, ["network"] = 5, ["networkMax"] = 7, ["overflow"] = 0, ["seed"] = 20261034, ["new_enemies"] = 0, ["new_missions"] = 0, ["new_equip"] = 0, ["difficulty"] = 2, ["new_abilities"] = 0, ["ach_info"] = {["squad"] = "Archive_A", ["trackers"] = {["Detritus_B_2"] = 0, ["Global_Challenge_Power"] = 0, ["Archive_A_1"] = 0, ["Archive_B_2"] = 0, ["Rust_A_2"] = 0, ["Rust_A_3"] = 0, ["Pinnacle_A_3"] = 0, ["Archive_B_1"] = 0, ["Pinnacle_B_3"] = 0, ["Detritus_B_1"] = 0, ["Pinnacle_B_1"] = 0, ["Global_Island_Mechs"] = 0, ["Global_Island_Building"] = 0, ["Squad_Mist_1"] = 0, ["Squad_Spiders_1"] = 0, ["Squad_Mist_2"] = 0, ["Squad_Heat_1"] = 0, ["Squad_Cataclysm_1"] = 0, ["Squad_Cataclysm_2"] = 0, ["Squad_Cataclysm_3"] = 0, },
},


["current"] = {["score"] = 0, ["time"] = 9098.975586, ["kills"] = 0, ["damage"] = 0, ["failures"] = 0, ["difficulty"] = 2, ["victory"] = false, ["squad"] = 0, 
["mechs"] = {"PunchMech", "TankMech", "ArtiMech", },
["colors"] = {0, 0, 0, },
["weapons"] = {"Prime_Punchmech", "", "Brute_Tankmech", "", "Ranged_Artillerymech", "", },
["pilot0"] = {["id"] = "Pilot_Original", ["name"] = "Ralph Karlsson", ["name_id"] = "Pilot_Original_Name", ["renamed"] = false, ["skill1"] = 2, ["skill2"] = 3, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["pilot1"] = {["id"] = "Pilot_Detritus", ["name"] = "Jill Ferry", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 0, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["pilot2"] = {["id"] = "Pilot_Archive", ["name"] = "Elijah Tigani", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 0, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
},
["current_squad"] = 0, }
 

RegionData = {
["sector"] = 0, ["island"] = 3, ["secret"] = false, 
["island0"] = {["corporation"] = "Corp_Grass", ["id"] = 0, ["secured"] = false, },
["island1"] = {["corporation"] = "Corp_Desert", ["id"] = 1, ["secured"] = false, },
["island2"] = {["corporation"] = "Corp_Snow", ["id"] = 2, ["secured"] = false, },
["island3"] = {["corporation"] = "Corp_Factory", ["id"] = 3, ["secured"] = false, },

["turn"] = 0, ["iTower"] = 2, ["quest_tracker"] = 0, ["quest_id"] = 0, ["podRewards"] = {CreateEffect({cores = 1,}), },


["region0"] = {["mission"] = "Mission1", ["state"] = 0, ["name"] = "The Wasteland", },

["region1"] = {["mission"] = "Mission5", ["player"] = {["battle_type"] = 0, ["iCurrentTurn"] = 0, ["iTeamTurn"] = 1, ["iState"] = 4, ["sMission"] = "Mission5", ["iMissionType"] = 0, ["sBriefingMessage"] = "Mission_Disposal_Briefing_CEO_Acid_1", ["podReward"] = CreateEffect({}), ["secret"] = false, ["spawn_needed"] = false, ["env_time"] = 1000, ["actions"] = 0, ["iUndoTurn"] = 1, ["aiState"] = 0, ["aiDelay"] = 0.000000, ["aiSeed"] = 1762302470, ["victory"] = 2, ["undo_pawns"] = {},


["map_data"] = {["version"] = 7, ["dimensions"] = Point( 8, 8 ), ["name"] = "disposal15", ["enemy_kills"] = 0, 
["map"] = {{["loc"] = Point( 0, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 165, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 3 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 139, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 135, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 6 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 131, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 1, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 334, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 1, 6 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 305, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 3, 2 ), ["terrain"] = 0, },
{["loc"] = Point( 3, 3 ), ["terrain"] = 4, },
{["loc"] = Point( 3, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 291, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 4, 3 ), ["terrain"] = 4, },
{["loc"] = Point( 4, 4 ), ["terrain"] = 4, },
{["loc"] = Point( 5, 1 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 2, },
{["loc"] = Point( 5, 4 ), ["terrain"] = 4, },
{["loc"] = Point( 5, 7 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 1, },
{["loc"] = Point( 6, 7 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 1, },
{["loc"] = Point( 7, 3 ), ["terrain"] = 4, },
{["loc"] = Point( 7, 7 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 1, },
},
["spawns"] = {"Jelly_Regen1", "Firefly1", "Firefly1", "Scorpion2", },
["spawn_ids"] = {9, 10, 11, 12, },
["spawn_points"] = {Point(6,5), Point(7,2), Point(5,3), Point(7,5), },
["zones"] = {["disposal"] = {Point( 3, 2 ), },
},
["tags"] = {"generic", "acid", "disposal", },


["pawn1"] = {["type"] = "Disposal_Unit", ["name"] = "", ["id"] = 8, ["mech"] = false, ["offset"] = 0, ["primary"] = "Disposal_Attack", ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Detritus", ["name"] = "Alexis Kirk", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 1, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = false, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 2, ["max_health"] = 2, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(3,2), ["last_location"] = Point(-1,-1), ["bActive"] = true, ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = -31, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 8, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },
["pawn_count"] = 1, ["blocked_points"] = {},
["blocked_type"] = {},
},


},
["state"] = 1, ["name"] = "Nano Silos", },

["region2"] = {["mission"] = "", ["state"] = 2, ["name"] = "Corporate HQ", ["objectives"] = {},
},

["region3"] = {["mission"] = "Mission2", ["player"] = {["battle_type"] = 0, ["iCurrentTurn"] = 0, ["iTeamTurn"] = 1, ["iState"] = 4, ["sMission"] = "Mission2", ["iMissionType"] = 0, ["sBriefingMessage"] = "Mission_Disposal_Briefing_CEO_Acid_2", ["podReward"] = CreateEffect({}), ["secret"] = false, ["spawn_needed"] = false, ["env_time"] = 1000, ["actions"] = 0, ["iUndoTurn"] = 1, ["aiState"] = 0, ["aiDelay"] = 0.000000, ["aiSeed"] = 846842721, ["victory"] = 2, ["undo_pawns"] = {},


["map_data"] = {["version"] = 7, ["dimensions"] = Point( 8, 8 ), ["name"] = "disposal15", ["enemy_kills"] = 0, 
["map"] = {{["loc"] = Point( 0, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 174, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 3 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 136, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 161, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 5 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 2, },
{["loc"] = Point( 0, 6 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 135, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 1, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 292, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 1, 3 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 0, },
{["loc"] = Point( 1, 5 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 2, },
{["loc"] = Point( 1, 6 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 311, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 2, 2 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 0, },
{["loc"] = Point( 2, 7 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 1, },
{["loc"] = Point( 3, 2 ), ["terrain"] = 0, },
{["loc"] = Point( 3, 3 ), ["terrain"] = 4, },
{["loc"] = Point( 3, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 291, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 3, 5 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 2, },
{["loc"] = Point( 3, 7 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 1, },
{["loc"] = Point( 4, 3 ), ["terrain"] = 4, },
{["loc"] = Point( 4, 4 ), ["terrain"] = 4, },
{["loc"] = Point( 4, 5 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 2, },
{["loc"] = Point( 5, 1 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 3, },
{["loc"] = Point( 5, 2 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 0, },
{["loc"] = Point( 5, 4 ), ["terrain"] = 4, },
{["loc"] = Point( 5, 7 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 1, },
{["loc"] = Point( 6, 2 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 0, },
{["loc"] = Point( 6, 4 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 3, },
{["loc"] = Point( 6, 7 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 1, },
{["loc"] = Point( 7, 3 ), ["terrain"] = 4, },
{["loc"] = Point( 7, 4 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 3, },
{["loc"] = Point( 7, 5 ), ["terrain"] = 0, ["poison"] = 1, ["acid_pool"] = 2, },
{["loc"] = Point( 7, 7 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 1, },
},
["spawns"] = {"Hornet1", "Scorpion2", "Firefly1", "Firefly1", },
["spawn_ids"] = {19, 20, 21, 22, },
["spawn_points"] = {Point(6,5), Point(5,5), Point(5,3), Point(6,3), },
["zones"] = {["disposal"] = {Point( 3, 2 ), },
},
["tags"] = {"generic", "acid", "disposal", },


["pawn1"] = {["type"] = "Disposal_Unit", ["name"] = "", ["id"] = 18, ["mech"] = false, ["offset"] = 0, ["primary"] = "Disposal_Attack", ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Detritus", ["name"] = "Maria Prieto", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 3, ["skill2"] = 0, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = false, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 2, ["max_health"] = 2, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(3,2), ["last_location"] = Point(-1,-1), ["bActive"] = true, ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 18, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },
["pawn_count"] = 1, ["blocked_points"] = {},
["blocked_type"] = {},
},


},
["state"] = 1, ["name"] = "Chemical Field A", },

["region4"] = {["mission"] = "Mission7", ["state"] = 0, ["name"] = "Waste Chambers", },

["region5"] = {["mission"] = "Mission3", ["player"] = {["battle_type"] = 0, ["iCurrentTurn"] = 0, ["iTeamTurn"] = 6, ["iState"] = 3, ["sMission"] = "Mission3", ["iMissionType"] = 0, ["sBriefingMessage"] = "Mission_Disposal_Briefing_CEO_Acid_2", ["podReward"] = CreateEffect({}), ["secret"] = false, ["spawn_needed"] = false, ["env_time"] = 1000, ["actions"] = 0, ["iUndoTurn"] = 1, ["aiState"] = 0, ["aiDelay"] = 0.000000, ["aiSeed"] = 369309600, ["victory"] = 2, ["undo_pawns"] = {},


["map_data"] = {["version"] = 7, ["dimensions"] = Point( 8, 8 ), ["name"] = "disposal15", ["enemy_kills"] = 0, 
["map"] = {{["loc"] = Point( 0, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 129, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 3 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 132, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 168, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 6 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 171, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 1, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 294, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 1, 6 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 266, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 3, 2 ), ["terrain"] = 0, },
{["loc"] = Point( 3, 3 ), ["terrain"] = 4, },
{["loc"] = Point( 3, 4 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 340, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 4, 3 ), ["terrain"] = 4, },
{["loc"] = Point( 4, 4 ), ["terrain"] = 4, },
{["loc"] = Point( 5, 1 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 1, },
{["loc"] = Point( 5, 4 ), ["terrain"] = 4, },
{["loc"] = Point( 5, 5 ), ["terrain"] = 0, },
{["loc"] = Point( 5, 7 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 1, },
{["loc"] = Point( 6, 4 ), ["terrain"] = 0, },
{["loc"] = Point( 6, 7 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 1, },
{["loc"] = Point( 7, 2 ), ["terrain"] = 0, },
{["loc"] = Point( 7, 3 ), ["terrain"] = 4, },
{["loc"] = Point( 7, 5 ), ["terrain"] = 0, },
{["loc"] = Point( 7, 7 ), ["terrain"] = 3, ["poison"] = 1, ["acid_pool"] = 1, },
},
["pod"] = Point(5,3), ["spawns"] = {},
["spawn_ids"] = {},
["spawn_points"] = {},
["zones"] = {["disposal"] = {Point( 3, 2 ), },
},
["tags"] = {"generic", "acid", "disposal", },


["pawn1"] = {["type"] = "Disposal_Unit", ["name"] = "", ["id"] = 13, ["mech"] = false, ["offset"] = 0, ["primary"] = "Disposal_Attack", ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Detritus", ["name"] = "Thuy Romano", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 3, ["skill2"] = 0, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = false, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 2, ["max_health"] = 2, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(3,2), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 13, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn2"] = {["type"] = "PunchMech", ["name"] = "", ["id"] = 0, ["mech"] = true, ["offset"] = 0, 
["reactor"] = {["iNormalPower"] = 0, ["iUsedPower"] = 0, ["iBonusPower"] = 0, ["iUsedBonus"] = 0, ["iUndoPower"] = 0, ["iUsedUndo"] = 0, },
["movePower"] = {0, },
["healthPower"] = {0, },
["primary"] = "Prime_Punchmech", ["primary_power"] = {},
["primary_power_class"] = false, ["primary_mod1"] = {0, 0, },
["primary_mod2"] = {0, 0, 0, },
["primary_damaged"] = false, ["primary_starting"] = true, ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Original", ["name"] = "Ralph Karlsson", ["name_id"] = "Pilot_Original_Name", ["renamed"] = false, ["skill1"] = 2, ["skill2"] = 3, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = true, ["health"] = 3, ["max_health"] = 3, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(-1,-1), ["last_location"] = Point(6,3), ["bActive"] = true, ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 0, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn3"] = {["type"] = "TankMech", ["name"] = "", ["id"] = 1, ["mech"] = true, ["offset"] = 0, 
["reactor"] = {["iNormalPower"] = 0, ["iUsedPower"] = 0, ["iBonusPower"] = 0, ["iUsedBonus"] = 0, ["iUndoPower"] = 0, ["iUsedUndo"] = 0, },
["movePower"] = {0, },
["healthPower"] = {0, },
["primary"] = "Brute_Tankmech", ["primary_power"] = {},
["primary_power_class"] = false, ["primary_mod1"] = {0, 0, },
["primary_mod2"] = {0, 0, 0, },
["primary_damaged"] = false, ["primary_starting"] = true, ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Detritus", ["name"] = "Jill Ferry", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 0, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = true, ["health"] = 3, ["max_health"] = 3, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(-1,-1), ["last_location"] = Point(-1,-1), ["bActive"] = true, ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 1, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn4"] = {["type"] = "ArtiMech", ["name"] = "", ["id"] = 2, ["mech"] = true, ["offset"] = 0, 
["reactor"] = {["iNormalPower"] = 0, ["iUsedPower"] = 0, ["iBonusPower"] = 0, ["iUsedBonus"] = 0, ["iUndoPower"] = 0, ["iUsedUndo"] = 0, },
["movePower"] = {0, },
["healthPower"] = {0, },
["primary"] = "Ranged_Artillerymech", ["primary_power"] = {},
["primary_power_class"] = false, ["primary_mod1"] = {0, },
["primary_mod2"] = {0, 0, 0, },
["primary_damaged"] = false, ["primary_starting"] = true, ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Archive", ["name"] = "Elijah Tigani", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 0, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = true, ["health"] = 2, ["max_health"] = 2, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(-1,-1), ["last_location"] = Point(-1,-1), ["bActive"] = true, ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 2, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn5"] = {["type"] = "Hornet1", ["name"] = "", ["id"] = 14, ["mech"] = false, ["offset"] = 0, ["primary"] = "HornetAtk1", ["primary_uses"] = 1, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 2, ["max_health"] = 2, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(6,4), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 1044549468, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 14, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn6"] = {["type"] = "Firefly1", ["name"] = "", ["id"] = 15, ["mech"] = false, ["offset"] = 0, ["primary"] = "FireflyAtk1", ["primary_uses"] = 1, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 3, ["max_health"] = 3, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(7,5), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 1036831949, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 15, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn7"] = {["type"] = "Scorpion1", ["name"] = "", ["id"] = 16, ["mech"] = false, ["offset"] = 0, ["primary"] = "ScorpionAtk1", ["primary_uses"] = 1, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 3, ["max_health"] = 3, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(7,2), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 16, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn8"] = {["type"] = "Firefly1", ["name"] = "", ["id"] = 17, ["mech"] = false, ["offset"] = 0, ["primary"] = "FireflyAtk1", ["primary_uses"] = 1, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 3, ["max_health"] = 3, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(5,5), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = -9502278, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 17, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },
["pawn_count"] = 8, ["blocked_points"] = {},
["blocked_type"] = {},
},


},
["state"] = 1, ["name"] = "Downtown", },

["region6"] = {["mission"] = "Mission6", ["state"] = 0, ["name"] = "Scrapheap", },

["region7"] = {["mission"] = "Mission4", ["state"] = 0, ["name"] = "Reprocessing", },
["iBattleRegion"] = 5, }
 

GAME = { 
["WeaponDeck"] = { 
[31] = "Ranged_ScatterShot", 
[2] = "Prime_Lasermech", 
[8] = "Prime_Areablast", 
[32] = "Ranged_BackShot", 
[33] = "Ranged_Ice", 
[34] = "Ranged_SmokeBlast", 
[35] = "Ranged_Fireball", 
[9] = "Prime_Spear", 
[36] = "Ranged_RainingVolley", 
[37] = "Ranged_Wide", 
[38] = "Science_Pullmech", 
[39] = "Science_Gravwell", 
[10] = "Prime_Leap", 
[40] = "Science_Swap", 
[41] = "Science_Repulse", 
[42] = "Science_AcidShot", 
[43] = "Science_Confuse", 
[11] = "Prime_SpinFist", 
[44] = "Science_SmokeDefense", 
[45] = "Science_Shield", 
[46] = "Science_FireBeam", 
[3] = "Prime_Rockmech", 
[12] = "Prime_Sword", 
[48] = "Science_LocalShield", 
[49] = "Science_PushBeam", 
[50] = "Support_Boosters", 
[51] = "Support_Smoke", 
[13] = "Prime_Smash", 
[52] = "Support_Refrigerate", 
[53] = "Support_Destruct", 
[54] = "DeploySkill_ShieldTank", 
[55] = "DeploySkill_Tank", 
[14] = "Brute_Jetmech", 
[56] = "DeploySkill_PullTank", 
[57] = "Support_Force", 
[58] = "Support_SmokeDrop", 
[59] = "Support_Repair", 
[15] = "Brute_Mirrorshot", 
[60] = "Support_Wind", 
[61] = "Support_Blizzard", 
[62] = "Passive_FlameImmune", 
[1] = "Prime_Lightning", 
[4] = "Prime_RightHook", 
[16] = "Brute_PhaseShot", 
[64] = "Passive_Leech", 
[65] = "Passive_MassRepair", 
[66] = "Passive_Defenses", 
[17] = "Brute_Grapple", 
[68] = "Passive_Psions", 
[69] = "Passive_Boosters", 
[70] = "Passive_Medical", 
[18] = "Brute_Shrapnel", 
[72] = "Passive_ForceAmp", 
[73] = "Passive_CritDefense", 
[19] = "Brute_Sniper", 
[5] = "Prime_RocketPunch", 
[20] = "Brute_Shockblast", 
[21] = "Brute_Beetle", 
[22] = "Brute_Unstable", 
[23] = "Brute_Heavyrocket", 
[6] = "Prime_Shift", 
[24] = "Brute_Splitshot", 
[25] = "Brute_Bombrun", 
[26] = "Brute_Sonic", 
[27] = "Ranged_Rockthrow", 
[7] = "Prime_Flamethrower", 
[28] = "Ranged_Defensestrike", 
[29] = "Ranged_Rocket", 
[71] = "Passive_FriendlyFire", 
[67] = "Passive_AutoShields", 
[30] = "Ranged_Ignite", 
[63] = "Passive_Electric", 
[47] = "Science_FreezeBeam" 
}, 
["PodWeaponDeck"] = { 
[27] = "Support_Destruct", 
[2] = "Prime_Spear", 
[38] = "Passive_Leech", 
[3] = "Prime_Leap", 
[4] = "Prime_SpinFist", 
[5] = "Prime_Sword", 
[6] = "Prime_Smash", 
[7] = "Brute_Grapple", 
[8] = "Brute_Sniper", 
[10] = "Brute_Beetle", 
[12] = "Brute_Bombrun", 
[14] = "Ranged_Ice", 
[16] = "Ranged_Fireball", 
[20] = "Science_FireBeam", 
[24] = "Support_Boosters", 
[28] = "DeploySkill_ShieldTank", 
[32] = "Support_SmokeDrop", 
[40] = "Passive_Defenses", 
[33] = "Support_Repair", 
[41] = "Passive_AutoShields", 
[17] = "Ranged_RainingVolley", 
[21] = "Science_FreezeBeam", 
[25] = "Support_Smoke", 
[29] = "DeploySkill_Tank", 
[34] = "Support_Wind", 
[42] = "Passive_Psions", 
[9] = "Brute_Shockblast", 
[11] = "Brute_Heavyrocket", 
[13] = "Brute_Sonic", 
[15] = "Ranged_SmokeBlast", 
[18] = "Science_SmokeDefense", 
[22] = "Science_LocalShield", 
[26] = "Support_Refrigerate", 
[30] = "DeploySkill_PullTank", 
[36] = "Passive_FlameImmune", 
[44] = "Passive_Medical", 
[47] = "Passive_CritDefense", 
[46] = "Passive_ForceAmp", 
[39] = "Passive_MassRepair", 
[43] = "Passive_Boosters", 
[37] = "Passive_Electric", 
[45] = "Passive_FriendlyFire", 
[35] = "Support_Blizzard", 
[1] = "Prime_Areablast", 
[19] = "Science_Shield", 
[23] = "Science_PushBeam", 
[31] = "Support_Force" 
}, 
["PilotDeck"] = { 
[7] = "Pilot_Miner", 
[1] = "Pilot_Soldier", 
[2] = "Pilot_Youth", 
[4] = "Pilot_Aquatic", 
[8] = "Pilot_Recycler", 
[9] = "Pilot_Assassin", 
[5] = "Pilot_Medic", 
[10] = "Pilot_Leader", 
[3] = "Pilot_Warrior", 
[6] = "Pilot_Genius", 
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
["cores"] = 1, 
["weapon"] = "random" 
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
["pilot"] = "random" 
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
["Island"] = 4, 
["Missions"] = { 
[1] = { 
["ID"] = "Mission_Disposal", 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "disposal15" 
} 
}, 
[2] = { 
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
["Firefly"] = 2, 
["Hornet"] = 1, 
["Scorpion"] = 1 
} 
}, 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["DisposalId"] = 18, 
["ID"] = "Mission_Disposal", 
["MapList"] = { 
[1] = "disposal15" 
}, 
["LiveEnvironment"] = { 
}, 
["VoiceEvents"] = { 
} 
}, 
[3] = { 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["DisposalId"] = 13, 
["MapList"] = { 
[1] = "disposal15" 
}, 
["Spawner"] = { 
["used_bosses"] = 0, 
["num_spawns"] = 4, 
["curr_weakRatio"] = { 
[1] = 1, 
[2] = 1 
}, 
["curr_upgradeRatio"] = { 
[1] = 1, 
[2] = 1 
}, 
["upgrade_streak"] = 0, 
["num_bosses"] = 0, 
["pawn_counts"] = { 
["Firefly"] = 2, 
["Hornet"] = 1, 
["Scorpion"] = 1 
} 
}, 
["LiveEnvironment"] = { 
}, 
["ID"] = "Mission_Disposal", 
["VoiceEvents"] = { 
}, 
["PowerStart"] = 5 
}, 
[4] = { 
["ID"] = "Mission_Disposal", 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "disposal15" 
} 
}, 
[5] = { 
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
["upgrade_streak"] = 1, 
["num_bosses"] = 0, 
["pawn_counts"] = { 
["Firefly"] = 2, 
["Scorpion"] = 1, 
["Jelly_Regen"] = 1 
} 
}, 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["DisposalId"] = 8, 
["ID"] = "Mission_Disposal", 
["MapList"] = { 
[1] = "disposal15" 
}, 
["LiveEnvironment"] = { 
}, 
["VoiceEvents"] = { 
} 
}, 
[6] = { 
["ID"] = "Mission_Disposal", 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "disposal15" 
} 
}, 
[7] = { 
["ID"] = "Mission_Disposal", 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "disposal15" 
} 
}, 
[8] = { 
["ID"] = "Mission_BeetleBoss", 
["BonusObjs"] = { 
[1] = 1 
}, 
["AssetId"] = "Str_Tower" 
} 
}, 
["SeenPilots"] = { 
[1] = "Pilot_Original", 
[2] = "Pilot_Detritus", 
[4] = "Pilot_Hotshot", 
[3] = "Pilot_Archive" 
} 
}

 

SquadData = {
["money"] = 0, ["cores"] = 0, ["bIsFavor"] = false, ["repairs"] = 0, ["CorpReward"] = {CreateEffect({weapon = "DeploySkill_AcidTank",}), CreateEffect({skill1 = "Reactor",skill2 = "Move",pilot = "Pilot_Hotshot",}), CreateEffect({power = 2,}), },
["RewardClaimed"] = false, 
["skip_pawns"] = true, 

["storage_size"] = 3, ["CorpStore"] = {CreateEffect({weapon = "Ranged_Dual",money = -2,}), CreateEffect({weapon = "Support_Missiles",money = -2,}), CreateEffect({stock = 0,}), CreateEffect({stock = 0,}), CreateEffect({money = -3,stock = -1,cores = 1,}), CreateEffect({money = -1,power = 1,stock = -1,}), },
["island_store_count"] = 0, ["store_undo_size"] = 0, }
 

