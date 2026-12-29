"""Build main.cpp against sim/mbed.h, run it, and plot what the firmware reported.

    python3 sim/plot.py      # needs g++ and matplotlib
"""
import pathlib, re, subprocess, tempfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as d:
    exe = f"{d}/apps"
    subprocess.run(["g++", "-std=c++17", "-I", ROOT / "sim", ROOT / "main.cpp", "-o", exe], check=True)
    log = subprocess.run([exe], capture_output=True, text=True, check=True).stdout

t, v0, v1, torque, cut, faults = [], [], [], [], [], []
for line in log.splitlines():
    ms, _, msg = line.partition(" ")
    ms = int(ms)
    if m := re.search(r"V0:([\d.]+)V \| V1:([\d.]+)V", msg):
        t.append(ms); torque.append(None); cut.append(False)
        for s, v in zip((v0, v1), m.groups()):
            s.append(float(v))
    if m := re.search(r"Torque:(\d+)", msg): torque[-1] = int(m[1])
    if "Implausibility detected" in msg: faults.append([ms, None, None])
    if "Cutting Power" in msg:
        cut[-1] = True
        if faults[-1][1] is None: faults[-1][1] = ms
    if "Clearing" in msg: faults[-1][2] = ms
print("faults [detected, power cut, cleared] in ms:", faults)

THEMES = {"light": dict(bg="#ffffff", ink="#1f2328", mute="#59636e", grid="#e4e8ec", s0="#0969da", s1="#bc4c00", tq="#1a7f37", bad="#cf222e"),
          "dark": dict(bg="#0d1117", ink="#f0f6fc", mute="#9198a1", grid="#262c36", s0="#4493f8", s1="#db6d28", tq="#3fb950", bad="#f85149")}
nan = lambda xs: [float("nan") if x is None else x for x in xs]
for name, c in THEMES.items():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": c["ink"], "axes.labelcolor": c["mute"],
                         "xtick.color": c["mute"], "ytick.color": c["mute"]})
    fig, (top, bot) = plt.subplots(2, 1, figsize=(9, 5), sharex=True, height_ratios=(3, 2), facecolor=c["bg"])
    for ax in (top, bot):
        ax.set_facecolor(c["bg"]); ax.grid(axis="y", color=c["grid"], lw=.8); ax.set_axisbelow(True)
        for s in ax.spines.values(): s.set_visible(False)
        ax.tick_params(length=0); ax.set_ylim(-4, 116); ax.set_yticks((0, 50, 100)); ax.set_xlim(0, 2400)
        for d, k, e in faults:
            ax.axvspan(d, k or e, color=c["mute"], alpha=.16, lw=0)
            if k: ax.axvspan(k, e, color=c["bad"], alpha=.18, lw=0)
    top.plot(t, v1, color=c["s1"], lw=2); top.plot(t, v0, color=c["s0"], lw=2)
    top.set_ylim(-.12, 3.5); top.set_yticks((0, 1, 2, 3))
    top.text(1130, 2.12, "Sensor 1", color=c["s1"], ha="center", weight="bold")
    top.text(1130, 1.34, "Sensor 0", color=c["s0"], ha="center", weight="bold")
    top.set_ylabel("Pin voltage (V)"); bot.set_ylabel("Torque request (%)"); bot.set_xlabel("Time (ms)")
    bot.plot(t, nan(torque), color=c["tq"], lw=2)
    g, w = faults
    top.text((g[0] + g[2]) / 2, 3.0, f"{g[2]-g[0]} ms glitch:\nno power cut", ha="center", va="center", fontsize=9, color=c["mute"])
    top.text((w[0] + w[2]) / 2, 3.0, "Sensor 1 wire breaks:\nreads 0 V", ha="center", va="center", fontsize=9, color=c["bad"])
    bot.text((w[1] + w[2]) / 2, 50, f"Power-cut signal\n{w[1]-w[0]} ms after fault", ha="center", va="center", fontsize=9, color=c["bad"], weight="bold")
    fig.suptitle("Firmware response to two sensor faults (simulated pedal input)", x=.075, ha="left", weight="bold", fontsize=12.5)
    fig.tight_layout(); fig.savefig(ROOT / "docs" / f"plausibility-{name}.png", dpi=160, facecolor=c["bg"]); plt.close(fig)
