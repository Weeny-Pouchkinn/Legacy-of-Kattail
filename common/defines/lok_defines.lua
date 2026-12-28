NDefines.NGame.MAP_SCALE_PIXEL_TO_KM = 8.053
NDefines.NGame.START_DATE = "100.1.1.12"
NDefines.NGame.END_DATE = "120.1.1.1"
NDefines.NGame.ENERGY_RESOURCE = "energy"
NDefines.NCountry.MIN_STABILITY = -1.0
NDefines.NCountry.MAX_STABILITY = 1.0
NDefines.NCountry.MIN_WAR_SUPPORT = -1.0
NDefines.NCountry.MAX_WAR_SUPPORT = 1.0
NDefines.NCountry.NUCLEAR_BOMB_DROP_WAR_SUPPORT_EFFECT_MAX_INFRA = 0
NDefines.NCountry.NUCLEAR_BOMB_DROP_WAR_SUPPORT_EFFECT_MAX_VP = 1000
NDefines.NMilitary.SLOWEST_SPEED = 4
NDefines.NMilitary.BASE_FEMALE_DIVISIONAL_COMMANDER_CHANCE = 0.5		--Chance to receive a female divisonal commander. This is set to zero in the base game, as we do not have generic female portraits for many graphical culture groups.
NDefines.NMilitary.NUKE_DELAY_HOURS = 0
NDefines.NProduction.RESOURCE_TO_ENERGY_COEFFICIENT = 1.0
NDefines.NProduction.MINIMUM_NUMBER_OF_FACTORIES_TAKEN_BY_CONSUMER_GOODS_VALUE = 1		-- The minimum number of factories we have to put on consumer goods, by value.
NDefines.NProduction.MINIMUM_NUMBER_OF_FACTORIES_TAKEN_BY_CONSUMER_GOODS_PERCENT = 0;	-- The minimum number of factories we have to put on consumer goods, in percent.
-- Peace conference puppets and liberations are priced out (x100): releases go through decide_fate_of_nation
NDefines.NDiplomacy.BASE_PEACE_PUPPET_FACTOR = 10000
NDefines.NDiplomacy.BASE_PEACE_LIBERATE_FACTOR = 10000
NDefines.NDiplomacy.VOLUNTEERS_DIVISIONS_REQUIRED = 20		-- Small nations take part in regional wars, 30 in vanilla
-- The AI fixes supply before hubs are full, and puts hubs and air bases ahead of factories (see lok_construction_ai.txt)
NDefines.NAI.DIPLOMACY_CREATE_FACTION_FACTOR = 0		-- 0.75 in vanilla, factions are only created by script
NDefines.NAI.FIX_SUPPLY_BOTTLENECK_SATURATION_THRESHOLD = 0.70		-- 0.85 in vanilla
NDefines.NAI.CONSTRUCTION_PRIO_SUPPLY_BUILDING = 3.00		-- 1.10 in vanilla, railways 4.00
NDefines.NAI.CONSTRUCTION_PRIO_UNSPECIFIED = 0.90		-- 0.50 in vanilla, air bases and power plants
-- Losers kept a last state because the winners could not afford it (see LOK_peace_remnant_effects.md)
NDefines.NDiplomacy.BASE_PEACE_TAKE_UNCONTROLLED_STATE_FACTOR = 2.0		-- 10.0 in vanilla
NDefines.NDiplomacy.PEACE_SCORE_SCALE_FACTOR = 2.0		-- 1.35 in vanilla
-- The AI never justifies wargoals by hand, it goes to war through script (see common/wargoals/00_invasion.txt)
NDefines.NAI.GENERATE_WARGOAL_THREAT_BASELINE = 1000		-- 1.0 in vanilla, world threat the AI waits for
NDefines.NAI.GENERATE_WARGOAL_ANTAGONIZE_SCALE = 0		-- 0.35 in vanilla
NDefines.NAI.MAX_EXTRA_WARGOAL_GENERATION = 0		-- 2 in vanilla
