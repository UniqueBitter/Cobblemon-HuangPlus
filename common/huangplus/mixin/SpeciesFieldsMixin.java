package huangplus.mixin;

import com.cobblemon.mod.common.api.abilities.AbilityPool;
import com.cobblemon.mod.common.api.pokemon.egg.EggGroup;
import com.cobblemon.mod.common.api.pokemon.experience.ExperienceGroup;
import com.cobblemon.mod.common.api.pokemon.moves.Learnset;
import com.cobblemon.mod.common.api.pokemon.stats.Stat;
import com.cobblemon.mod.common.api.types.ElementalType;
import com.cobblemon.mod.common.pokemon.Species;
import huangplus.SpeciesUpdate;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;

import java.util.HashMap;
import java.util.HashSet;

/** 保持物种及标准形态的对象身份，队伍、电脑、场上实体继续使用同一份数据。 */
@Mixin(value = Species.class, remap = false)
abstract class SpeciesFieldsMixin implements SpeciesUpdate.Fields {
    @Shadow private HashMap<Stat,Integer> baseStats;
    @Shadow private ElementalType primaryType;
    @Shadow private ElementalType secondaryType;
    @Shadow private AbilityPool abilities;
    @Shadow private Learnset moves;
    @Shadow private float height;
    @Shadow private float weight;
    @Shadow private float maleRatio;
    @Shadow private float baseScale;
    @Shadow private ExperienceGroup experienceGroup;
    @Shadow private int baseExperienceYield;
    @Shadow private int baseFriendship;
    @Shadow private int catchRate;
    @Shadow private int eggCycles;
    @Shadow private HashSet<EggGroup> eggGroups;
    @Shadow private HashMap<Stat,Integer> evYield;

    @Override
    public void huangplus$copyFields(Species src, boolean server) {
        baseStats = src.getBaseStats();
        primaryType = src.getPrimaryType();
        secondaryType = src.getSecondaryType();
        abilities = src.getAbilities();
        moves = src.getMoves();
        height = src.getHeight();
        weight = src.getWeight();
        maleRatio = src.getMaleRatio();
        baseScale = src.getBaseScale();
        experienceGroup = src.getExperienceGroup();
        if (server) {
            baseExperienceYield = src.getBaseExperienceYield();
            baseFriendship = src.getBaseFriendship();
            catchRate = src.getCatchRate();
            eggCycles = src.getEggCycles();
            eggGroups = src.getEggGroups();
            evYield = src.getEvYield();
        }
    }
}
