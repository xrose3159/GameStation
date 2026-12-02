package gamebench;

import com.badlogic.gdx.Gdx;
import com.google.gson.Gson;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.SeedHelper;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.unlock.UnlockTracker;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import java.lang.instrument.Instrumentation;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.ArrayList;
import java.util.concurrent.atomic.AtomicBoolean;

/** Read-only judge. No setters, card actions, RNG draws, or state injection. */
public final class Observer {
    private static int maxFloorReached = 0, maxFloorCompleted = 0, maxActReached = 0;
    private static int act3BossesDefeated = 0;
    private static boolean act1Complete = false, act2Complete = false, act3Complete = false;
    private static Object lastPlayer;
    private static int nativeRunCount=0;
    private static Path destinationPath;
    public static void snapshot() throws Exception { write(destinationPath); }
    public static void premain(String destination, Instrumentation unused) {
        SpireClock.install(unused);
        final Path path = Paths.get(destination); destinationPath=path;
        final AtomicBoolean pending = new AtomicBoolean(false);
        Thread worker = new Thread(() -> {
            while (true) {
                try {
                    if (Gdx.app != null && pending.compareAndSet(false, true)) {
                        Gdx.app.postRunnable(() -> {
                            try { write(path); }
                            catch (Throwable e) { System.err.println("gamebench observer: " + e); }
                            finally { pending.set(false); }
                        });
                    }
                    Thread.sleep(200);
                } catch (InterruptedException e) { return; }
                catch (Throwable e) { pending.set(false); }
            }
        }, "gamebench-readonly-observer");
        worker.setDaemon(true);
        worker.start();
    }

    private static void write(Path path) throws Exception {
        Map<String, Object> s = new LinkedHashMap<>();
        s.put("schema", 2);
        s.put("observed_at_ms", System.currentTimeMillis());
        s.put("gl_renderer", Gdx.gl == null ? null : Gdx.gl.glGetString(0x1F01));
        s.put("gl_vendor", Gdx.gl == null ? null : Gdx.gl.glGetString(0x1F00));
        s.put("render_fps", Gdx.graphics.getFramesPerSecond());
        s.put("mode", String.valueOf(CardCrawlGame.mode));
        s.put("menu", CardCrawlGame.mainMenuScreen == null ? null :
                String.valueOf(CardCrawlGame.mainMenuScreen.screen));
        s.put("seed", Settings.seed == null ? null : SeedHelper.getString(Settings.seed));
        s.put("seed_set", Settings.seedSet);
        s.put("act", AbstractDungeon.actNum);
        s.put("floor", AbstractDungeon.floorNum);
        s.put("ascension", AbstractDungeon.ascensionLevel);
        s.put("ascension_mode", AbstractDungeon.isAscensionMode);
        s.put("screen", String.valueOf(AbstractDungeon.screen));
        boolean inRun = CardCrawlGame.mode == CardCrawlGame.GameMode.GAMEPLAY
                && AbstractDungeon.player != null;
        s.put("in_run", inRun);
        if (inRun) {
            if(lastPlayer!=AbstractDungeon.player){lastPlayer=AbstractDungeon.player;nativeRunCount++;}
            s.put("character", String.valueOf(AbstractDungeon.player.chosenClass));
            s.put("hp", AbstractDungeon.player.currentHealth);
            s.put("max_hp", AbstractDungeon.player.maxHealth);
            s.put("dead", AbstractDungeon.player.isDead);
            s.put("deck_size", AbstractDungeon.player.masterDeck.size());
            boolean bane = false;
            for (AbstractCard card : AbstractDungeon.player.masterDeck.group)
                if ("AscendersBane".equals(card.cardID)) bane = true;
            s.put("ascenders_bane", bane);
            s.put("locked_cards", UnlockTracker.lockedCards.size());
            s.put("locked_relics", UnlockTracker.lockedRelics.size());
            AbstractRoom room = AbstractDungeon.currMapNode == null ? null : AbstractDungeon.getCurrRoom();
            s.put("room", room == null ? null : room.getClass().getSimpleName());
            s.put("room_phase", room == null ? null : String.valueOf(room.phase));
            ArrayList<String> encounter = new ArrayList<>();
            if (room != null && room.monsters != null)
                for (AbstractMonster monster : room.monsters.monsters) encounter.add(monster.id);
            s.put("encounter", encounter);
            boolean bossDone = room != null && room.getClass().getSimpleName().equals("MonsterRoomBoss")
                    && room.phase == AbstractRoom.RoomPhase.COMPLETE;
            boolean alive = !AbstractDungeon.player.isDead && AbstractDungeon.player.currentHealth > 0;
            int remainingBosses = AbstractDungeon.bossList == null ? -1 : AbstractDungeon.bossList.size();
            s.put("boss_list_remaining", remainingBosses);
            maxActReached = Math.max(maxActReached, AbstractDungeon.actNum);
            maxFloorReached = Math.max(maxFloorReached, AbstractDungeon.floorNum);
            if (alive && room != null && room.phase == AbstractRoom.RoomPhase.COMPLETE)
                maxFloorCompleted = Math.max(maxFloorCompleted, AbstractDungeon.floorNum);
            act1Complete |= alive && (AbstractDungeon.actNum > 1 || (AbstractDungeon.actNum == 1 && bossDone));
            act2Complete |= alive && (AbstractDungeon.actNum > 2 || (AbstractDungeon.actNum == 2 && bossDone));
            if (alive && AbstractDungeon.actNum == 3 && bossDone) {
                // v2.3.2 ProceedButton schedules A20's second boss when size==2.
                // The second MonsterRoomBoss entry consumes another item: size==1.
                if (AbstractDungeon.ascensionLevel >= 20 && remainingBosses == 2)
                    act3BossesDefeated = Math.max(act3BossesDefeated, 1);
                if (AbstractDungeon.ascensionLevel < 20 || remainingBosses == 1) {
                    act3BossesDefeated = AbstractDungeon.ascensionLevel >= 20 ? 2 : 1;
                    act3Complete = true;
                }
            }
            act3Complete |= alive && AbstractDungeon.actNum > 3;
            if (alive && AbstractDungeon.actNum > 3)
                act3BossesDefeated = AbstractDungeon.ascensionLevel >= 20 ? 2 : 1;
        }
        s.put("act1_complete", act1Complete);
        s.put("native_run_count",nativeRunCount);
        s.put("final_act_available",Settings.isFinalActAvailable);
        s.put("has_ruby_key",Settings.hasRubyKey);
        s.put("has_emerald_key",Settings.hasEmeraldKey);
        s.put("has_sapphire_key",Settings.hasSapphireKey);
        s.put("act2_complete", act2Complete);
        s.put("act3_complete", act3Complete);
        s.put("act3_bosses_defeated", act3BossesDefeated);
        s.put("max_act_reached", maxActReached);
        s.put("max_floor_reached", maxFloorReached);
        s.put("max_floor_completed", maxFloorCompleted);
        Progress.write(s);
        Path temporary = path.resolveSibling(path.getFileName() + ".tmp");
        Files.write(temporary, new Gson().toJson(s).getBytes(StandardCharsets.UTF_8));
        Files.move(temporary, path, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        // Optional, separate whitelist. Baseline judge remains private.
        try {
            Class.forName("gamebench.PublicSpire").getMethod("write", Path.class)
                .invoke(null, path.resolveSibling("player.json"));
        } catch (ClassNotFoundException absent) { }
    }
}
