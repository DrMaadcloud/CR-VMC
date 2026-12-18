package org.crvmc;
import java.nio.file.*;
public class TrajCap {
  public static void main(String[] a) throws Exception {
    Data D = new Data(Paths.get(a[0]));
    for (double cap : new double[]{2, 5}) {
      Spec sp = new Spec("traj", "hl_adaptive", 0.01, 1, 3000); sp.capMult = cap; sp.trajectory = true;
      System.out.println(new Sim(D, sp).run(Paths.get(a[1])).get("window_overload_rate"));
    }
  }
}
