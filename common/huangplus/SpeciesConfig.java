package huangplus;

import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/** 在启动或执行重载指令时，将中文参数转换成 Cobblemon 的物种格式。 */
public record SpeciesConfig(JsonObject species, double walkSpeed) {
    public static final double PLAYER_WALK = 4.317;
    private static final String[] STATS = {"hp","attack","defence","special_attack","special_defence","speed"};
    private static final String[] LABELS = {"HP","物攻","防御","特攻","特防","速度"};
    private static final String[] RIDE = {"SPEED","ACCELERATION","JUMP","SKILL","STAMINA"};
    private static final String[] RIDE_LABELS = {"速度","加速","跳跃","转向","耐力"};
    private static final String[] METHODS = {"tm","tutor","legacy","egg"};
    private static final String[] SOURCES = {"招式学习器","教学","旧世代","遗传"};
    private static final Set<String> GROWTH = Set.of("erratic","fast","medium_fast","medium_slow","slow","fluctuating");

    private static final class Names {
        final Map<String,String> names = new HashMap<>(), ids = new HashMap<>();

        Names(JsonObject lang, String kind) {
            String prefix = "cobblemon." + kind + ".";
            lang.entrySet().forEach(entry -> {
                if (!entry.getKey().startsWith(prefix)) return;
                String id = entry.getKey().substring(prefix.length());
                if (!id.matches("[a-z0-9_]+")) return;
                String display = entry.getValue().getAsString();
                names.put(id, display);
                ids.merge(display, id, (a,b) -> "");
            });
        }
        String show(String id) {
            if (id.startsWith("h:")) return "h:" + show(id.substring(2));
            String name = names.get(id);
            return name != null && id.equals(ids.get(name)) ? name : id;
        }
        String id(String text) {
            String s = text.strip();
            String result = ids.getOrDefault(s, s.toLowerCase(Locale.ROOT));
            if (!result.matches("[a-z0-9_]+"))
                throw new IllegalArgumentException("名称无法识别或有重名，请填写英文 ID，当前值为 " + text);
            return result;
        }
    }

    public static SpeciesConfig load(Path file, JsonObject base, JsonObject lang) throws IOException {
        boolean create = Files.notExists(file);
        JsonObject cfg = create ? new JsonObject() : JsonParser.parseString(Files.readString(file)).getAsJsonObject();
        JsonObject result = base.deepCopy();
        Names moves = new Names(lang,"move"), types = new Names(lang,"type");
        Names abilities = new Names(lang,"ability"), eggs = new Names(lang,"egg_group");
        if (create) {
            JsonObject help = section(cfg,"使用说明");
            help.addProperty("使用","保存为 UTF-8，执行 /huangplus reload 立即生效。删除本文件可在下次启动恢复默认配置。");
            help.addProperty("骑乘","步行速度单位为格/秒，默认 4.317。其余五项为 0 到 120 的整数。加速时间下限始终为 0.1 秒。");
            help.addProperty("名称","属性、特性、蛋群和招式可填中文名或英文 ID。副属性填空字符串可改为单属性。隐藏特性加 h: 前缀。");
            help.addProperty("成长速度","可选 erratic、fast、medium_fast、medium_slow、slow、fluctuating。");
            help.addProperty("招式","升级一栏的数字是学习等级，同一级可填多个招式。其他栏目对应不同的学习方式，空数组表示不提供。");
            help.addProperty("示例","在升级的 1 级列表添加「地震」或「earthquake」即可。数组项要用英文双引号和逗号。");
            help.addProperty("体型","身高用于图鉴。模型缩放影响场上身高和碰撞箱，调整幅度过大会影响公主抱的位置。");
        }
        JsonObject riding = section(cfg,"骑乘");
        double walk = number(riding,"步行速度",PLAYER_WALK,.5,12);
        JsonObject land = result.getAsJsonObject("riding").getAsJsonObject("behaviours").getAsJsonObject("LAND");
        JsonObject stats = land.getAsJsonObject("stats");
        for (int i=0;i<RIDE.length;i++) {
            int value = integer(riding,RIDE_LABELS[i],Integer.parseInt(stats.get(RIDE[i]).getAsString().split("-")[0]),0,120);
            stats.addProperty(RIDE[i],value+"-"+value);
        }
        attributes(section(cfg,"种族值"),result.getAsJsonObject("baseStats"),false);
        JsonObject meta = section(cfg,"基本信息");
        String primary = types.id(text(meta,"主属性",types.show(base.get("primaryType").getAsString())));
        String secondary = text(meta,"副属性",types.show(base.get("secondaryType").getAsString())).strip();
        result.addProperty("primaryType",primary);
        if (secondary.isEmpty()) result.remove("secondaryType");
        else result.addProperty("secondaryType",types.id(secondary));
        if (!meta.has("特性")) {
            JsonArray defaults = new JsonArray();
            for (var entry : base.getAsJsonArray("abilities")) defaults.add(abilities.show(entry.getAsString()));
            meta.add("特性",defaults);
        }
        JsonArray pool = new JsonArray();
        for (var entry : meta.getAsJsonArray("特性")) {
            String ability = entry.getAsString().strip();
            pool.add(ability.startsWith("h:") ? "h:"+abilities.id(ability.substring(2)) : abilities.id(ability));
        }
        if (pool.isEmpty()) throw new IllegalArgumentException("特性列表不能为空");
        result.add("abilities",pool);
        result.addProperty("height",number(meta,"身高（米）",base.get("height").getAsDouble()/10,.1,1000)*10);
        result.addProperty("weight",number(meta,"体重（千克）",base.get("weight").getAsDouble()/10,.1,100000)*10);
        result.addProperty("baseScale",number(meta,"模型缩放",base.get("baseScale").getAsDouble(),.1,5));
        double ratio = number(meta,"雄性比例（-1 表示无性别）",base.get("maleRatio").getAsDouble(),-1,1);
        if (ratio < 0 && ratio != -1) throw new IllegalArgumentException("雄性比例应为 -1 或 0 到 1");
        result.addProperty("maleRatio",ratio);
        result.addProperty("catchRate",integer(meta,"捕获率",base.get("catchRate").getAsInt(),0,255));
        result.addProperty("baseFriendship",integer(meta,"基础亲密度",base.get("baseFriendship").getAsInt(),0,255));
        result.addProperty("baseExperienceYield",integer(meta,"基础经验",base.get("baseExperienceYield").getAsInt(),0,65535));
        String growth = text(meta,"成长速度",base.get("experienceGroup").getAsString()).strip();
        if (!GROWTH.contains(growth)) throw new IllegalArgumentException("未知的成长速度 "+growth);
        result.addProperty("experienceGroup",growth);
        result.addProperty("eggCycles",integer(meta,"蛋周期",base.get("eggCycles").getAsInt(),0,255));
        if (!meta.has("蛋群")) {
            JsonArray defaults = new JsonArray();
            for (var egg : base.getAsJsonArray("eggGroups")) defaults.add(eggs.show(egg.getAsString()));
            meta.add("蛋群",defaults);
        }
        JsonArray groups = new JsonArray();
        for (var egg : meta.getAsJsonArray("蛋群")) groups.add(eggs.id(egg.getAsString()));
        result.add("eggGroups",groups);
        attributes(section(cfg,"击败后获得的努力值"),result.getAsJsonObject("evYield"),true);
        JsonObject learnset = section(cfg,"可学习招式");
        if (!learnset.has("升级")) {
            JsonObject levels = section(learnset,"升级");
            for (var entry : base.getAsJsonArray("moves")) {
                String[] parts = entry.getAsString().split(":",2);
                if (parts[0].matches("[0-9]+")) {
                    if (!levels.has(parts[0])) levels.add(parts[0],new JsonArray());
                    levels.getAsJsonArray(parts[0]).add(moves.show(parts[1]));
                }
            }
        }
        Set<String> unique = new LinkedHashSet<>();
        for (var entry : learnset.getAsJsonObject("升级").entrySet()) {
            if (!entry.getKey().matches("[1-9][0-9]?|100"))
                throw new IllegalArgumentException("升级等级应在 1 到 100 之间，当前值为 "+entry.getKey());
            for (JsonElement move : entry.getValue().getAsJsonArray())
                unique.add(entry.getKey()+":"+moves.id(move.getAsString()));
        }
        for (int i=0;i<METHODS.length;i++) {
            String prefix = METHODS[i]+":";
            if (!learnset.has(SOURCES[i])) {
                JsonArray list = new JsonArray();
                for (JsonElement move : base.getAsJsonArray("moves")) {
                    String value = move.getAsString();
                    if (value.startsWith(prefix)) list.add(moves.show(value.substring(prefix.length())));
                }
                learnset.add(SOURCES[i],list);
            }
            for (JsonElement move : learnset.getAsJsonArray(SOURCES[i]))
                unique.add(prefix+moves.id(move.getAsString()));
        }
        JsonArray nativeMoves = new JsonArray();
        unique.forEach(nativeMoves::add);
        result.add("moves",nativeMoves);
        if (create) {
            String json = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create().toJson(cfg);
            Files.createDirectories(file.getParent());
            Files.writeString(file,json+System.lineSeparator(),StandardOpenOption.CREATE_NEW);
        }
        return new SpeciesConfig(result,walk);
    }

    private static void attributes(JsonObject source, JsonObject target, boolean yield) {
        for (int i=0;i<STATS.length;i++)
            target.addProperty(STATS[i],integer(source,LABELS[i],target.get(STATS[i]).getAsInt(),
                    !yield && i==0 ? 1 : 0, yield ? 3 : 255));
    }
    private static JsonObject section(JsonObject parent,String key) {
        if (!parent.has(key)) parent.add(key,new JsonObject());
        return parent.getAsJsonObject(key);
    }
    private static String text(JsonObject parent,String key,String fallback) {
        if (!parent.has(key)) parent.addProperty(key,fallback);
        return parent.get(key).getAsString();
    }
    private static double number(JsonObject obj,String name,double fallback,double min,double max) {
        if (!obj.has(name)) obj.addProperty(name,fallback);
        double value = obj.get(name).getAsDouble();
        if (!Double.isFinite(value) || value<min || value>max)
            throw new IllegalArgumentException(name+" 应在 "+min+" 到 "+max+" 之间");
        return value;
    }
    private static int integer(JsonObject obj,String name,int fallback,int min,int max) {
        double value = number(obj,name,fallback,min,max);
        if (value != Math.rint(value)) throw new IllegalArgumentException(name+" 必须为整数");
        obj.addProperty(name,(int)value);
        return (int)value;
    }
}
