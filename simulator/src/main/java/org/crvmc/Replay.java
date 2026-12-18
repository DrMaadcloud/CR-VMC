package org.crvmc;

import org.cloudsimplus.allocationpolicies.VmAllocationPolicySimple;
import org.cloudsimplus.brokers.DatacenterBroker;
import org.cloudsimplus.brokers.DatacenterBrokerSimple;
import org.cloudsimplus.cloudlets.Cloudlet;
import org.cloudsimplus.cloudlets.CloudletSimple;
import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.datacenters.Datacenter;
import org.cloudsimplus.datacenters.DatacenterSimple;
import org.cloudsimplus.hosts.Host;
import org.cloudsimplus.hosts.HostSimple;
import org.cloudsimplus.resources.Pe;
import org.cloudsimplus.resources.PeSimple;
import org.cloudsimplus.schedulers.vm.VmSchedulerTimeShared;
import org.cloudsimplus.utilizationmodels.UtilizationModelAbstract;
import org.cloudsimplus.utilizationmodels.UtilizationModelFull;
import org.cloudsimplus.vms.Vm;
import org.cloudsimplus.vms.VmSimple;

import java.nio.file.*;
import java.util.*;

/**
 * CloudSim Plus 8.5.7 replay check (Section 6). The engine runs as usual; on every test cycle its placement is executed in
 * CloudSim Plus: VMs that changed host are live-migrated by CloudSim (migration time = VM memory / half of the 10 Gbit/s
 * host link), cloudlets follow each VM's trace, and after the 300 s step the CPU MIPS that CloudSim allocated on every
 * host are read back. Energy (same SPECpower curve), active hosts, SLATAH and executed migrations are computed from
 * CloudSim's state and written next to the engine's own figures for the same run.
 *
 * Usage: java -cp ... org.crvmc.Replay [dataDir] [outDir] [testDays] [nVms] [seeds]
 * CloudSim Plus reserves one host PE per VM PE at nominal MIPS, so every host is given HOST_SLOTS PEs of one core's MIPS
 * (enough for any overcommitted VM set); its physical capacity of 64 cores is applied when utilisation is computed.
 */
public final class Replay {
    static final double CORE_MIPS = 1000, HOST_BW_MBPS = 10_000;
    static final int HOST_SLOTS = 1024;
    /** CloudSim Plus holds a VM's memory on both hosts while it migrates; the engine has already enforced the real
     *  memory limit, so hosts get spare memory here to keep simultaneous migrations from being rejected and VMs dropped. */
    static final long RAM_HEADROOM = 4;

    public static void main(String[] args) throws Exception {
        org.cloudsimplus.util.Log.setLevel(ch.qos.logback.classic.Level.OFF);
        Path data = Paths.get(args.length > 0 ? args[0] : "../data/azure2019/sim");
        Path out = Paths.get(args.length > 1 ? args[1] : "../results/sim");
        int days = args.length > 2 ? Integer.parseInt(args[2]) : 2;
        int nVms = args.length > 3 ? Integer.parseInt(args[3]) : 1000;
        int seeds = args.length > 4 ? Integer.parseInt(args[4]) : 3;
        int firstSeed = args.length > 5 ? Integer.parseInt(args[5]) : 1;
        Files.createDirectories(out);
        Data D = new Data(data);
        Path csv = out.resolve("cloudsim_replay.csv");
        if (!Files.exists(csv)) Files.writeString(csv, "run_id,method,knob,seed,n_vms,test_days,source,energy_kwh,active_hosts_mean,slatah,host_step_overload_rate,migrations,failed_migrations,wall_s" + System.lineSeparator());
        java.util.Set<String> done = new java.util.HashSet<>();
        for (String l : Files.readAllLines(csv)) if (l.contains(",cloudsim,")) done.add(l.split(",")[0] + "|" + l.split(",")[5]);
        for (int s = firstSeed; s < firstSeed + seeds; s++)
            for (String[] mk : new String[][]{{"hl_adaptive", "0.01"}, {"hl_static", "0.01"}, {"gauss", "0.01"}, {"thr", "0.8"}}) {
                Spec sp = new Spec("replay", mk[0], Double.parseDouble(mk[1]), s, nVms);
                if (done.contains(sp.id() + "|" + days)) { System.out.println("already done: " + sp.id()); continue; }
                long t0 = System.currentTimeMillis();
                Replay r = new Replay(D, sp, days);
                Map<String, Double> eng = r.sim.run(null);
                double wall = (System.currentTimeMillis() - t0) / 1000.0;
                String base = String.format(Locale.ROOT, "%s,%s,%s,%d,%d,%d", sp.id(), sp.method, sp.knob, s, nVms, days);
                String a = String.format(Locale.ROOT, "%s,engine,%.6f,%.4f,%.6g,%.6g,%.0f,0,%.1f", base, eng.get("energy_kwh"), eng.get("active_hosts_mean"),
                        eng.get("slatah"), eng.get("host_step_overload_rate"), eng.get("migrations"), wall);
                String b = String.format(Locale.ROOT, "%s,cloudsim,%.6f,%.4f,%.6g,%.6g,%d,%d,%.1f", base, r.energyWs / 3.6e6, r.activeSum / r.cycles,
                        r.slatah(), r.cycles == 0 ? 0 : r.overSteps / Math.max(1, r.actSteps), r.migrations, r.failed, wall);
                Files.writeString(csv, a + System.lineSeparator() + b + System.lineSeparator(), StandardOpenOption.APPEND);
                System.out.println(a); System.out.println(b);
            }
        r_done(out);
    }
    static void r_done(Path out) throws java.io.IOException { Files.writeString(out.resolve("REPLAY_DONE.txt"), "done" + System.lineSeparator()); }

    final Sim sim; final Data D;
    CloudSimPlus cs; Datacenter dc; List<Host> hosts; List<Vm> vms; Map<Host, Integer> hIdx;
    double energyWs = 0, activeSum = 0, overSteps = 0, actSteps = 0; int cycles = 0; long migrations = 0, failed = 0, notCreated = 0;
    double[] actT, overT;
    int startStep;

    Replay(Data d, Spec sp, int testDays) {
        this.D = d;
        sim = new Sim(d, sp);
        sim.lastCycle = d.calSteps + testDays * 288 - 1;
        sim.hook = this::onCycle;
    }

    /** First test cycle: build CloudSim Plus with the placement the engine holds after its warm-up. */
    void build(Sim s) {
        cs = new CloudSimPlus(1.0);
        hosts = new ArrayList<>();
        for (int h = 0; h < s.m; h++) {
            List<Pe> pes = new ArrayList<>();
            for (int p = 0; p < HOST_SLOTS; p++) pes.add(new PeSimple(CORE_MIPS));
            Host host = new HostSimple((long) (s.ramCap * 1024) * RAM_HEADROOM, (long) HOST_BW_MBPS, 100_000_000, pes);
            host.setVmScheduler(new VmSchedulerTimeShared());
            hosts.add(host);
        }
        hIdx = new IdentityHashMap<>();
        for (int h = 0; h < s.m; h++) hIdx.put(hosts.get(h), h);
        int[] initial = s.at.clone();
        VmAllocationPolicySimple alloc = new VmAllocationPolicySimple();
        alloc.setFindHostForVmFunction((pol, vm) -> Optional.of(hosts.get(initial[(int) vm.getId()])));
        dc = new DatacenterSimple(cs, hosts, alloc);
        dc.setSchedulingInterval(D.stepS);
        DatacenterBroker broker = new DatacenterBrokerSimple(cs);
        vms = new ArrayList<>(); List<Cloudlet> cls = new ArrayList<>();
        for (int i = 0; i < s.n; i++) {
            int pes = (int) s.cores[i];
            Vm vm = new VmSimple(i, CORE_MIPS, pes);
            vm.setRam((long) (s.mem[i] * 1024)).setBw(1).setSize(1000);
            final int v = s.g[i]; final double c = s.cores[i];
            Cloudlet cl = new CloudletSimple(i, -1, pes);
            cl.setUtilizationModelCpu(new UtilizationModelAbstract() {
                @Override protected double getUtilizationInternal(double time) {
                    int st = Math.min(D.steps - 1, startStep + (int) Math.floor(time / D.stepS));
                    return Math.min(1.0, D.demand(v, st) / c);
                }
            });
            cl.setUtilizationModelRam(new UtilizationModelFull());
            cl.setUtilizationModelBw(new UtilizationModelFull());
            cl.setVm(vm);
            vms.add(vm); cls.add(cl);
        }
        broker.submitVmList(vms); broker.submitCloudletList(cls);
        cs.startSync();
        for (int k = 0; k < 50 && vms.stream().anyMatch(vm -> !vm.isCreated()); k++) advance(1.0);
        long nc = vms.stream().filter(vm -> !vm.isCreated()).count();
        if (nc > 0) System.out.println("warning: " + nc + " VMs could not be created in CloudSim Plus");
        actT = new double[s.m]; overT = new double[s.m];
    }

    void onCycle(Sim s, int t) {
        if (cs == null) { startStep = t; build(s); }
        double cycleStart = (t - startStep) * (double) D.stepS;
        if (cs.clock() < cycleStart) advance(cycleStart - cs.clock());
        // execute the engine's placement for this cycle through CloudSim live migrations
        for (Host h : hosts) resyncPes(h);
        for (int i = 0; i < s.n; i++) {
            Vm vm = vms.get(i); Host target = hosts.get(s.at[i]);
            if (!vm.isCreated() || vm.getHost() == Host.NULL) { notCreated++; continue; }
            if (vm.getHost() == target || vm.isInMigration()) continue;
            if (target.isSuitableForVm(vm)) { dc.requestVmMigration(vm, target); migrations++; }
            else failed++;
        }
        advance(D.stepS - 1e-6);
        // measurement at the end of the step, from CloudSim's allocated MIPS
        double[] mips = new double[s.m];
        for (Vm vm : vms) {
            Integer h = hIdx.get(vm.getHost());
            if (h == null) continue;
            mips[h] += vm.getCpuPercentUtilization() * vm.getTotalMipsCapacity();
        }
        double cap = s.C * CORE_MIPS;
        for (int h = 0; h < s.m; h++) {
            if (hosts.get(h).getVmList().isEmpty()) continue;
            double u = mips[h] / cap;
            energyWs += HostPower.watts(u) * D.stepS; activeSum++; actSteps++; actT[h] += D.stepS;
            if (u > 1 + 1e-9) { overSteps++; overT[h] += D.stepS; }
        }
        cycles++;
    }

    double slatah() {
        double x = 0; int k = 0;
        for (int h = 0; h < actT.length; h++) if (actT[h] > 0) { x += overT[h] / actT[h]; k++; }
        return x / Math.max(1, k);
    }

    void advance(double dt) {
        double until = cs.clock() + dt; int guard = 0;
        while (cs.clock() < until - 1e-9 && guard++ < 1_000_000) cs.runFor(until - cs.clock());
    }

    /** CloudSim Plus 8.5.7 leaks busy-PE counts after live migrations; the PE status is rebuilt from the VMs held. */
    static void resyncPes(Host h) {
        long need = 0;
        for (Vm v : h.getVmList()) need += v.getPesNumber();
        for (Vm v : h.getVmsMigratingIn()) if (!h.getVmList().contains(v)) need += v.getPesNumber();
        List<Pe> pl = h.getPeList();
        org.cloudsimplus.hosts.HostAbstract ha = (org.cloudsimplus.hosts.HostAbstract) h;
        ha.setPeStatus(pl, Pe.Status.FREE);
        ha.setPeStatus(pl.subList(0, (int) Math.min(need, pl.size())), Pe.Status.BUSY);
    }
}
