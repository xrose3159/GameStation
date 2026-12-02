GameData = {["save_version"] = 1, ["language"] = 1, ["network"] = 5, ["networkMax"] = 7, ["overflow"] = 0, ["seed"] = 20261020, ["new_enemies"] = 0, ["new_missions"] = 0, ["new_equip"] = 0, ["difficulty"] = 1, ["new_abilities"] = 0, ["ach_info"] = {["squad"] = "Archive_A", ["trackers"] = {["Detritus_B_2"] = 0, ["Global_Challenge_Power"] = 0, ["Archive_A_1"] = 0, ["Archive_B_2"] = 0, ["Rust_A_2"] = 0, ["Rust_A_3"] = 0, ["Pinnacle_A_3"] = 0, ["Archive_B_1"] = 0, ["Pinnacle_B_3"] = 0, ["Detritus_B_1"] = 0, ["Pinnacle_B_1"] = 0, ["Global_Island_Mechs"] = 0, ["Global_Island_Building"] = 0, ["Squad_Mist_1"] = 0, ["Squad_Spiders_1"] = 0, ["Squad_Mist_2"] = 0, ["Squad_Heat_1"] = 0, ["Squad_Cataclysm_1"] = 0, ["Squad_Cataclysm_2"] = 0, ["Squad_Cataclysm_3"] = 0, },
},


["current"] = {["score"] = 0, ["time"] = 9037.511719, ["kills"] = 0, ["damage"] = 0, ["failures"] = 0, ["difficulty"] = 1, ["victory"] = false, ["squad"] = 0, 
["mechs"] = {"PunchMech", "TankMech", "ArtiMech", },
["colors"] = {0, 0, 0, },
["weapons"] = {"Prime_Punchmech", "", "Brute_Tankmech", "", "Ranged_Artillerymech", "", },
["pilot0"] = {["id"] = "Pilot_Original", ["name"] = "Ralph Karlsson", ["name_id"] = "Pilot_Original_Name", ["renamed"] = false, ["skill1"] = 2, ["skill2"] = 3, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["pilot1"] = {["id"] = "Pilot_Detritus", ["name"] = "Jill Ferry", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 0, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["pilot2"] = {["id"] = "Pilot_Archive", ["name"] = "Elijah Tigani", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 0, ["skill2"] = 2, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
},
["current_squad"] = 0, }
 

RegionData = {
["sector"] = 0, ["island"] = 0, ["secret"] = false, 
["island0"] = {["corporation"] = "Corp_Grass", ["id"] = 0, ["secured"] = false, },
["island1"] = {["corporation"] = "Corp_Desert", ["id"] = 1, ["secured"] = false, },
["island2"] = {["corporation"] = "Corp_Snow", ["id"] = 2, ["secured"] = false, },
["island3"] = {["corporation"] = "Corp_Factory", ["id"] = 3, ["secured"] = false, },

["turn"] = 0, ["iTower"] = 0, ["quest_tracker"] = 0, ["quest_id"] = 0, ["podRewards"] = {CreateEffect({weapon = "random",cores = 1,}), },


["region0"] = {["mission"] = "", ["state"] = 2, ["name"] = "Corporate HQ", ["objectives"] = {},
},

["region1"] = {["mission"] = "Mission5", ["state"] = 0, ["name"] = "Exhibits Archive", },

["region2"] = {["mission"] = "Mission6", ["player"] = {["battle_type"] = 0, ["iCurrentTurn"] = 0, ["iTeamTurn"] = 1, ["iState"] = 4, ["sMission"] = "Mission6", ["iMissionType"] = 0, ["sBriefingMessage"] = "Mission_Train_Briefing_CEO_Grass_3", ["podReward"] = CreateEffect({}), ["secret"] = false, ["spawn_needed"] = false, ["env_time"] = 1000, ["actions"] = 0, ["iUndoTurn"] = 1, ["aiState"] = 0, ["aiDelay"] = 0.000000, ["aiSeed"] = 1148482982, ["victory"] = 2, ["undo_pawns"] = {},


["map_data"] = {["version"] = 7, ["dimensions"] = Point( 8, 8 ), ["name"] = "train0", ["enemy_kills"] = 0, 
["map"] = {{["loc"] = Point( 0, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 118, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 2 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 115, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 6 ), ["terrain"] = 6, },
{["loc"] = Point( 1, 1 ), ["terrain"] = 6, },
{["loc"] = Point( 1, 6 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 85, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 1, 7 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 81, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 2, 0 ), ["terrain"] = 6, },
{["loc"] = Point( 2, 2 ), ["terrain"] = 6, },
{["loc"] = Point( 2, 3 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 207, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 2, 6 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 199, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 2, 7 ), ["terrain"] = 4, },
{["loc"] = Point( 3, 0 ), ["terrain"] = 3, },
{["loc"] = Point( 3, 1 ), ["terrain"] = 6, },
{["loc"] = Point( 3, 3 ), ["terrain"] = 6, },
{["loc"] = Point( 3, 4 ), ["terrain"] = 6, },
{["loc"] = Point( 3, 6 ), ["terrain"] = 4, },
{["loc"] = Point( 3, 7 ), ["terrain"] = 4, },
{["loc"] = Point( 4, 0 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 1 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 2 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 3 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 4 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 5 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 6 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 7 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 5, 0 ), ["terrain"] = 3, },
{["loc"] = Point( 5, 2 ), ["terrain"] = 6, },
{["loc"] = Point( 5, 3 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 195, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 5, 6 ), ["terrain"] = 4, },
{["loc"] = Point( 5, 7 ), ["terrain"] = 4, },
{["loc"] = Point( 6, 0 ), ["terrain"] = 3, },
{["loc"] = Point( 6, 6 ), ["terrain"] = 4, },
{["loc"] = Point( 6, 7 ), ["terrain"] = 4, },
{["loc"] = Point( 7, 0 ), ["terrain"] = 3, },
{["loc"] = Point( 7, 1 ), ["terrain"] = 3, },
{["loc"] = Point( 7, 6 ), ["terrain"] = 4, },
{["loc"] = Point( 7, 7 ), ["terrain"] = 4, },
},
["rain"] = 3, ["rain_type"] = 0, ["spawns"] = {"Hornet1", "Jelly_Health1", "Scorpion1", },
["spawn_ids"] = {9, 10, 11, },
["spawn_points"] = {Point(7,3), Point(6,4), Point(7,5), },
["zones"] = {},
["tags"] = {"train", "any_sector", },


["pawn1"] = {["type"] = "Train_Pawn", ["name"] = "", ["id"] = 8, ["mech"] = false, ["offset"] = 0, ["primary"] = "Train_Move", ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Archive", ["name"] = "Clara Singh", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 2, ["skill2"] = 1, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = false, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = true, ["health"] = 1, ["max_health"] = 1, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(4,6), ["last_location"] = Point(-1,-1), ["bActive"] = true, ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 503379312, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 8, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },
["pawn_count"] = 1, ["blocked_points"] = {},
["blocked_type"] = {},
},


},
["state"] = 1, ["name"] = "Restoration Center", },

["region3"] = {["mission"] = "Mission2", ["state"] = 0, ["name"] = "Artifact Vaults", },

["region4"] = {["mission"] = "Mission3", ["state"] = 0, ["name"] = "Accord Repository", },

["region5"] = {["mission"] = "Mission1", ["state"] = 0, ["name"] = "Colonial Park", },

["region6"] = {["mission"] = "Mission7", ["player"] = {["battle_type"] = 0, ["iCurrentTurn"] = 0, ["iTeamTurn"] = 6, ["iState"] = 3, ["sMission"] = "Mission7", ["iMissionType"] = 0, ["sBriefingMessage"] = "Mission_Train_Briefing_CEO_Grass_3", ["podReward"] = CreateEffect({}), ["secret"] = false, ["spawn_needed"] = false, ["env_time"] = 1000, ["actions"] = 0, ["iUndoTurn"] = 1, ["aiState"] = 0, ["aiDelay"] = 0.000000, ["aiSeed"] = 262540857, ["victory"] = 2, ["undo_pawns"] = {},


["map_data"] = {["version"] = 7, ["dimensions"] = Point( 8, 8 ), ["name"] = "train0", ["enemy_kills"] = 0, 
["map"] = {{["loc"] = Point( 0, 0 ), ["terrain"] = 6, },
{["loc"] = Point( 0, 1 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 110, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 0, 2 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 88, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 1, 6 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 85, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 1, 7 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 112, ["people2"] = 0, ["health_max"] = 1, },
{["loc"] = Point( 2, 1 ), ["terrain"] = 6, },
{["loc"] = Point( 2, 3 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 208, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 2, 4 ), ["terrain"] = 6, },
{["loc"] = Point( 2, 6 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 204, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 2, 7 ), ["terrain"] = 4, },
{["loc"] = Point( 3, 0 ), ["terrain"] = 3, },
{["loc"] = Point( 3, 3 ), ["terrain"] = 6, },
{["loc"] = Point( 3, 6 ), ["terrain"] = 4, },
{["loc"] = Point( 3, 7 ), ["terrain"] = 4, },
{["loc"] = Point( 4, 0 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 1 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 2 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 3 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 4 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 5 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 6 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 4, 7 ), ["terrain"] = 0, ["custom"] = "ground_rail.png", },
{["loc"] = Point( 5, 0 ), ["terrain"] = 3, },
{["loc"] = Point( 5, 1 ), ["terrain"] = 6, },
{["loc"] = Point( 5, 3 ), ["terrain"] = 1, ["populated"] = 1, ["people1"] = 193, ["people2"] = 0, ["health_max"] = 2, },
{["loc"] = Point( 5, 4 ), ["terrain"] = 0, },
{["loc"] = Point( 5, 6 ), ["terrain"] = 4, },
{["loc"] = Point( 5, 7 ), ["terrain"] = 4, },
{["loc"] = Point( 6, 0 ), ["terrain"] = 3, },
{["loc"] = Point( 6, 3 ), ["terrain"] = 0, },
{["loc"] = Point( 6, 6 ), ["terrain"] = 4, },
{["loc"] = Point( 6, 7 ), ["terrain"] = 4, },
{["loc"] = Point( 7, 0 ), ["terrain"] = 3, },
{["loc"] = Point( 7, 1 ), ["terrain"] = 3, },
{["loc"] = Point( 7, 4 ), ["terrain"] = 0, },
{["loc"] = Point( 7, 6 ), ["terrain"] = 4, },
{["loc"] = Point( 7, 7 ), ["terrain"] = 4, },
},
["pod"] = Point(5,5), ["rain"] = 3, ["rain_type"] = 0, ["spawns"] = {},
["spawn_ids"] = {},
["spawn_points"] = {},
["zones"] = {},
["tags"] = {"train", "any_sector", },


["pawn1"] = {["type"] = "PunchMech", ["name"] = "", ["id"] = 0, ["mech"] = true, ["offset"] = 0, 
["reactor"] = {["iNormalPower"] = 0, ["iUsedPower"] = 0, ["iBonusPower"] = 0, ["iUsedBonus"] = 0, ["iUndoPower"] = 0, ["iUsedUndo"] = 0, },
["movePower"] = {0, },
["healthPower"] = {0, },
["primary"] = "Prime_Punchmech", ["primary_power"] = {},
["primary_power_class"] = false, ["primary_mod1"] = {0, 0, },
["primary_mod2"] = {0, 0, 0, },
["primary_damaged"] = false, ["primary_starting"] = true, ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Original", ["name"] = "Ralph Karlsson", ["name_id"] = "Pilot_Original_Name", ["renamed"] = false, ["skill1"] = 2, ["skill2"] = 3, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = true, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = true, ["health"] = 3, ["max_health"] = 3, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(-1,-1), ["last_location"] = Point(-1,-1), ["bActive"] = true, ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 0, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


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


["pawn4"] = {["type"] = "Hornet1", ["name"] = "", ["id"] = 13, ["mech"] = false, ["offset"] = 0, ["primary"] = "HornetAtk1", ["primary_uses"] = 1, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 3, ["max_health"] = 3, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(7,4), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 0, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iMutation"] = 1, ["iOwner"] = 13, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn5"] = {["type"] = "Jelly_Health1", ["name"] = "", ["id"] = 14, ["mech"] = false, ["offset"] = 4, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 2, ["max_health"] = 2, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(6,3), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 10934928, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iMutation"] = 1, ["iOwner"] = 14, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn6"] = {["type"] = "Firefly1", ["name"] = "", ["id"] = 15, ["mech"] = false, ["offset"] = 0, ["primary"] = "FireflyAtk1", ["primary_uses"] = 1, ["iTeamId"] = 6, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = false, ["health"] = 4, ["max_health"] = 4, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(5,4), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 14341144, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iMutation"] = 1, ["iOwner"] = 15, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },


["pawn7"] = {["type"] = "Train_Pawn", ["name"] = "", ["id"] = 12, ["mech"] = false, ["offset"] = 0, ["primary"] = "Train_Move", ["primary_uses"] = 1, ["pilot"] = {["id"] = "Pilot_Archive", ["name"] = "Willow Smith", ["name_id"] = "", ["renamed"] = false, ["skill1"] = 1, ["skill2"] = 0, ["exp"] = 0, ["level"] = 0, ["travel"] = 0, ["final"] = 0, ["starting"] = false, },
["iTeamId"] = 1, ["timebonus"] = false, ["iFaction"] = 0, ["iKills"] = 0, ["is_corpse"] = true, ["health"] = 1, ["max_health"] = 1, ["undo_state"] = {["health"] = 5, ["max_health"] = 5, },
["undo_ready"] = false, ["undo_point"] = Point(-1,-1), ["iMissionDamage"] = 0, ["location"] = Point(4,6), ["last_location"] = Point(-1,-1), ["iCurrentWeapon"] = 0, ["iTurnCount"] = 0, ["iTurnsRemaining"] = 315686800, ["undoPosition"] = Point(-1,-1), ["undoReady"] = false, ["iKillCount"] = 0, ["iOwner"] = 12, ["piTarget"] = Point(-1,-1), ["piOrigin"] = Point(-1,-1), ["piQueuedShot"] = Point(-1,-1), ["iQueuedSkill"] = -1, ["priorityTarget"] = Point(-1,-1), ["targetHistory"] = Point(-1,-1), },
["pawn_count"] = 7, ["blocked_points"] = {},
["blocked_type"] = {},
},


},
["state"] = 1, ["name"] = "Renovation Complex", },

["region7"] = {["mission"] = "Mission4", ["state"] = 0, ["name"] = "Old Town", },
["iBattleRegion"] = 6, }
 

GAME = { 
["WeaponDeck"] = { 
[31] = "Ranged_BackShot", 
[2] = "Prime_Lasermech", 
[8] = "Prime_Flamethrower", 
[32] = "Ranged_Ice", 
[33] = "Ranged_SmokeBlast", 
[34] = "Ranged_Fireball", 
[35] = "Ranged_RainingVolley", 
[9] = "Prime_Spear", 
[36] = "Ranged_Wide", 
[37] = "Ranged_Dual", 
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
[46] = "Science_FreezeBeam", 
[3] = "Prime_ShieldBash", 
[12] = "Prime_Sword", 
[48] = "Science_PushBeam", 
[49] = "Support_Boosters", 
[50] = "Support_Smoke", 
[51] = "Support_Refrigerate", 
[13] = "Prime_Smash", 
[52] = "Support_Destruct", 
[53] = "DeploySkill_ShieldTank", 
[54] = "DeploySkill_Tank", 
[55] = "DeploySkill_AcidTank", 
[14] = "Brute_Mirrorshot", 
[56] = "Support_Force", 
[57] = "Support_SmokeDrop", 
[58] = "Support_Repair", 
[59] = "Support_Missiles", 
[15] = "Brute_PhaseShot", 
[60] = "Support_Wind", 
[61] = "Support_Blizzard", 
[62] = "Passive_FlameImmune", 
[1] = "Prime_Lightning", 
[4] = "Prime_Rockmech", 
[16] = "Brute_Grapple", 
[64] = "Passive_Leech", 
[65] = "Passive_MassRepair", 
[66] = "Passive_Burrows", 
[17] = "Brute_Shrapnel", 
[68] = "Passive_Psions", 
[69] = "Passive_Boosters", 
[70] = "Passive_Medical", 
[18] = "Brute_Sniper", 
[72] = "Passive_ForceAmp", 
[73] = "Passive_CritDefense", 
[19] = "Brute_Shockblast", 
[5] = "Prime_RightHook", 
[20] = "Brute_Beetle", 
[21] = "Brute_Unstable", 
[22] = "Brute_Heavyrocket", 
[23] = "Brute_Splitshot", 
[6] = "Prime_RocketPunch", 
[24] = "Brute_Bombrun", 
[25] = "Brute_Sonic", 
[26] = "Ranged_Rockthrow", 
[27] = "Ranged_Defensestrike", 
[7] = "Prime_Shift", 
[28] = "Ranged_Rocket", 
[29] = "Ranged_Ignite", 
[71] = "Passive_FriendlyFire", 
[67] = "Passive_AutoShields", 
[30] = "Ranged_ScatterShot", 
[63] = "Passive_Electric", 
[47] = "Science_LocalShield" 
}, 
["PodWeaponDeck"] = { 
[27] = "DeploySkill_ShieldTank", 
[2] = "Prime_Leap", 
[38] = "Passive_Leech", 
[3] = "Prime_SpinFist", 
[4] = "Prime_Sword", 
[5] = "Prime_Smash", 
[6] = "Brute_Grapple", 
[7] = "Brute_Sniper", 
[8] = "Brute_Shockblast", 
[10] = "Brute_Heavyrocket", 
[12] = "Brute_Sonic", 
[14] = "Ranged_SmokeBlast", 
[16] = "Ranged_RainingVolley", 
[20] = "Science_FreezeBeam", 
[24] = "Support_Smoke", 
[28] = "DeploySkill_Tank", 
[32] = "Support_Repair", 
[40] = "Passive_Burrows", 
[33] = "Support_Missiles", 
[41] = "Passive_AutoShields", 
[17] = "Ranged_Dual", 
[21] = "Science_LocalShield", 
[25] = "Support_Refrigerate", 
[29] = "DeploySkill_AcidTank", 
[34] = "Support_Wind", 
[42] = "Passive_Psions", 
[9] = "Brute_Beetle", 
[11] = "Brute_Bombrun", 
[13] = "Ranged_Ice", 
[15] = "Ranged_Fireball", 
[18] = "Science_SmokeDefense", 
[22] = "Science_PushBeam", 
[26] = "Support_Destruct", 
[30] = "Support_Force", 
[36] = "Passive_FlameImmune", 
[44] = "Passive_Medical", 
[47] = "Passive_CritDefense", 
[46] = "Passive_ForceAmp", 
[39] = "Passive_MassRepair", 
[43] = "Passive_Boosters", 
[37] = "Passive_Electric", 
[45] = "Passive_FriendlyFire", 
[35] = "Support_Blizzard", 
[1] = "Prime_Spear", 
[19] = "Science_Shield", 
[23] = "Support_Boosters", 
[31] = "Support_SmokeDrop" 
}, 
["PilotDeck"] = { 
[7] = "Pilot_Genius", 
[1] = "Pilot_Soldier", 
[2] = "Pilot_Youth", 
[4] = "Pilot_Aquatic", 
[8] = "Pilot_Miner", 
[9] = "Pilot_Recycler", 
[5] = "Pilot_Medic", 
[10] = "Pilot_Assassin", 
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
["Island"] = 1, 
["Missions"] = { 
[1] = { 
["ID"] = "Mission_Train", 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "train0" 
} 
}, 
[2] = { 
["ID"] = "Mission_Train", 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "train0" 
} 
}, 
[3] = { 
["ID"] = "Mission_Train", 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "train0" 
} 
}, 
[4] = { 
["ID"] = "Mission_Train", 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "train0" 
} 
}, 
[5] = { 
["ID"] = "Mission_Train", 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["MapList"] = { 
[1] = "train0" 
} 
}, 
[6] = { 
["Train"] = 8, 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["Spawner"] = { 
["used_bosses"] = 0, 
["num_spawns"] = 3, 
["curr_weakRatio"] = { 
[1] = 2, 
[2] = 2 
}, 
["curr_upgradeRatio"] = { 
[1] = 0, 
[2] = 2 
}, 
["upgrade_streak"] = 0, 
["num_bosses"] = 0, 
["pawn_counts"] = { 
["Jelly_Health"] = 1, 
["Hornet"] = 1, 
["Scorpion"] = 1 
} 
}, 
["ID"] = "Mission_Train", 
["MapList"] = { 
[1] = "train0" 
}, 
["LiveEnvironment"] = { 
}, 
["VoiceEvents"] = { 
} 
}, 
[7] = { 
["BonusObjs"] = { 
}, 
["MapTags"] = "", 
["TrainLoc"] = Point( 4, 6 ), 
["MapList"] = { 
[1] = "train0" 
}, 
["Spawner"] = { 
["used_bosses"] = 0, 
["num_spawns"] = 3, 
["curr_weakRatio"] = { 
[1] = 1, 
[2] = 2 
}, 
["curr_upgradeRatio"] = { 
[1] = 0, 
[2] = 2 
}, 
["upgrade_streak"] = 0, 
["num_bosses"] = 0, 
["pawn_counts"] = { 
["Jelly_Health"] = 1, 
["Hornet"] = 1, 
["Firefly"] = 1 
} 
}, 
["LiveEnvironment"] = { 
}, 
["ID"] = "Mission_Train", 
["VoiceEvents"] = { 
}, 
["Train"] = 12, 
["PowerStart"] = 5 
}, 
[8] = { 
["ID"] = "Mission_FireflyBoss", 
["BonusObjs"] = { 
[1] = 1 
}, 
["AssetId"] = "Str_Tower" 
} 
}, 
["SeenPilots"] = { 
[1] = "Pilot_Original", 
[2] = "Pilot_Detritus", 
[4] = "Pilot_Leader", 
[3] = "Pilot_Archive" 
} 
}

 

SquadData = {
["money"] = 0, ["cores"] = 0, ["bIsFavor"] = false, ["repairs"] = 0, ["CorpReward"] = {CreateEffect({weapon = "Science_FireBeam",}), CreateEffect({skill1 = "Reactor",skill2 = "Move",pilot = "Pilot_Leader",}), CreateEffect({power = 2,}), },
["RewardClaimed"] = false, 
["skip_pawns"] = true, 

["storage_size"] = 3, ["CorpStore"] = {CreateEffect({weapon = "Prime_Areablast",money = -2,}), CreateEffect({weapon = "Brute_Jetmech",money = -2,}), CreateEffect({stock = 0,}), CreateEffect({stock = 0,}), CreateEffect({money = -3,stock = -1,cores = 1,}), CreateEffect({money = -1,power = 1,stock = -1,}), },
["island_store_count"] = 0, ["store_undo_size"] = 0, }
 

