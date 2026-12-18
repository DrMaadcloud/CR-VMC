package org.crvmc;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.channels.FileChannel;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Trace and forecast data exported by code/offline/s4_step_forecasts.py (data/azure2019/sim).
 * All CPU quantities are held in cores: demand = 5-minute max CPU % x allocated cores / 100.
 * Step index s runs over the calibration and test days (0 .. steps-1); the test period starts at calSteps.
 * Data are read once and shared read-only by every run.
 */
public final class Data {
    public final int n, steps, calSteps, K;
    public final double stepS;
    public final float[] cores, memGb;
    public final int[] sub;
    public final String[] category;
    /** Row-major [vm * steps + s], in cores. */
    final float[] dem, yhat, sig;
    public static final double SIGMA_FLOOR_PCT = 0.5;

    public Data(Path dir) throws IOException {
        String meta = Files.readString(dir.resolve("meta.json"));
        n = intField(meta, "vms"); steps = intField(meta, "steps"); calSteps = intField(meta, "calibration_steps");
        K = intField(meta, "window_readings"); stepS = intField(meta, "step_seconds");
        List<String> lines = Files.readAllLines(dir.resolve("vms.csv"));
        cores = new float[n]; memGb = new float[n]; sub = new int[n]; category = new String[n];
        String[] head = lines.get(0).split(",");
        int iC = idx(head, "cores"), iM = idx(head, "mem_gb"), iS = idx(head, "sub"), iK = idx(head, "category"), iV = idx(head, "vm");
        for (int r = 1; r < lines.size(); r++) {
            String[] f = lines.get(r).split(",");
            int v = Integer.parseInt(f[iV]);
            cores[v] = Float.parseFloat(f[iC]); memGb[v] = Float.parseFloat(f[iM]);
            sub[v] = Integer.parseInt(f[iS]); category[v] = f[iK];
        }
        short[] d = readU16(dir.resolve("demand_u16.bin")), y = readU16(dir.resolve("yhat_u16.bin")), q = readU16(dir.resolve("q90_u16.bin"));
        dem = new float[n * steps]; yhat = new float[n * steps]; sig = new float[n * steps];
        for (int v = 0; v < n; v++) {
            double c = cores[v] / 10000.0;            // stored value = CPU % x 100
            float last = 0f;
            for (int s = 0; s < steps; s++) {
                int i = v * steps + s;
                int dv = d[i] & 0xFFFF, yv = y[i] & 0xFFFF, qv = q[i] & 0xFFFF;
                float dd = dv == 65535 ? last : (float) (dv * c);      // a missing reading carries the last one forward
                dem[i] = dd; last = dd;
                float yy = yv == 65535 ? 0f : (float) (yv * c);
                float qq = qv == 65535 ? yy : (float) (qv * c);
                yhat[i] = yy;
                sig[i] = (float) Math.max(qq - yy, SIGMA_FLOOR_PCT * cores[v] / 100.0);
            }
        }
    }

    public double demand(int v, int s) { return dem[v * steps + s]; }
    public double yhat(int v, int s) { return yhat[v * steps + s]; }
    public double sigma(int v, int s) { return sig[v * steps + s]; }

    private static short[] readU16(Path p) throws IOException {
        try (FileChannel ch = FileChannel.open(p, StandardOpenOption.READ)) {
            ByteBuffer bb = ByteBuffer.allocate((int) ch.size()).order(ByteOrder.LITTLE_ENDIAN);
            while (bb.hasRemaining() && ch.read(bb) > 0) { }
            bb.flip();
            short[] out = new short[bb.remaining() / 2];
            bb.asShortBuffer().get(out);
            return out;
        }
    }
    private static int intField(String json, String key) {
        Matcher m = Pattern.compile("\"" + key + "\"\\s*:\\s*([0-9]+)").matcher(json);
        if (!m.find()) throw new IllegalArgumentException("meta.json has no " + key);
        return Integer.parseInt(m.group(1));
    }
    private static int idx(String[] head, String name) {
        for (int i = 0; i < head.length; i++) if (head[i].trim().equals(name)) return i;
        throw new IllegalArgumentException("vms.csv has no column " + name);
    }
}
