package gamebench;

import java.lang.instrument.*;
import java.security.ProtectionDomain;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import jdk.internal.org.objectweb.asm.*;

/** Gate the next frame only after the previous frame has been presented. */
public final class SpireClock implements ClassFileTransformer {
    static Path directory; static boolean active; static int id, remaining, ticks;
    public static void install(Instrumentation instrumentation) {
        String value=System.getenv("GAMEBENCH_SPIRE_CLOCK");
        if(value==null)return;
        directory=Paths.get(value); instrumentation.addTransformer(new SpireClock());
    }
    public byte[] transform(ClassLoader loader,String name,Class<?> cls,ProtectionDomain domain,byte[] bytes) {
        final boolean splitMonster=name.equals("com/megacrit/cardcrawl/monsters/exordium/SlimeBoss")
            || name.equals("com/megacrit/cardcrawl/monsters/exordium/AcidSlime_L")
            || name.equals("com/megacrit/cardcrawl/monsters/exordium/SpikeSlime_L");
        if(!splitMonster && !name.equals("com/badlogic/gdx/backends/lwjgl/LwjglGraphics"))return null;
        ClassReader reader=new ClassReader(bytes); ClassWriter writer=new ClassWriter(reader,ClassWriter.COMPUTE_MAXS);
        reader.accept(new ClassVisitor(Opcodes.ASM5,writer) {
            public MethodVisitor visitMethod(int access,String name,String desc,String signature,String[] exceptions) {
                MethodVisitor mv=super.visitMethod(access,name,desc,signature,exceptions);
                return new MethodVisitor(Opcodes.ASM5,mv) {
                    public void visitCode() {
                        super.visitCode();
                        if(splitMonster && name.equals("takeTurn") && desc.equals("()V")) {
                            visitVarInsn(Opcodes.ALOAD,0);
                            visitMethodInsn(Opcodes.INVOKESTATIC,"gamebench/Progress","beforeTurn","(Lcom/megacrit/cardcrawl/monsters/AbstractMonster;)V",false);
                        }
                        if(name.equals("updateTime") && desc.equals("()V"))
                            visitMethodInsn(Opcodes.INVOKESTATIC,"gamebench/SpireClock","boundary","()V",false);
                    }
                    public void visitInsn(int opcode) {
                        if(splitMonster && name.equals("takeTurn") && desc.equals("()V") && opcode==Opcodes.RETURN) {
                            visitVarInsn(Opcodes.ALOAD,0);
                            visitMethodInsn(Opcodes.INVOKESTATIC,"gamebench/Progress","afterTurn","(Lcom/megacrit/cardcrawl/monsters/AbstractMonster;)V",false);
                        }
                        if((name.equals("getDeltaTime") || name.equals("getRawDeltaTime")) && opcode==Opcodes.FRETURN)
                            visitMethodInsn(Opcodes.INVOKESTATIC,"gamebench/SpireClock","delta","(F)F",false);
                        super.visitInsn(opcode);
                    }
                };
            }
        },0);
        return writer.toByteArray();
    }
    public static float delta(float original) {return active?1f/60f:original;}
    static void publish() throws Exception {
        Observer.snapshot();
        String value="{\"paused\":true,\"command_id\":"+id+",\"ticks_elapsed\":"+ticks+",\"remaining_frames\":0,\"elapsed_game_seconds\":"+(ticks/60.0)+"}";
        Path tmp=directory.resolve("clock.tmp");Files.write(tmp,value.getBytes(StandardCharsets.UTF_8));
        Files.move(tmp,directory.resolve("clock.json"),StandardCopyOption.REPLACE_EXISTING,StandardCopyOption.ATOMIC_MOVE);
    }
    public static void boundary() {
        try {
            if(!active) {if(!Files.exists(directory.resolve("enable")))return;active=true;}
            else if(remaining>0) {ticks++;remaining--;Progress.collect();}
            if(remaining>0)return;
            publish();
            while(true) {
                Path cmd=directory.resolve("command.txt");
                if(Files.exists(cmd)) {
                    String[] a=new String(Files.readAllBytes(cmd),StandardCharsets.UTF_8).trim().split(",");
                    int next=Integer.parseInt(a[0]),frames=Integer.parseInt(a[1]);
                    if(next>id && frames>=0 && frames<=300) {
                        id=next;remaining=frames;
                        if(remaining>0)return;
                        publish();
                    }
                }
                Thread.sleep(2);
            }
        } catch(Throwable e) {e.printStackTrace();Runtime.getRuntime().halt(72);}
    }
}
