#!/usr/bin/env python3
"""Recomputes every measured number, table and plot of the whitepaper from data/.
usage: analyse.py DATA_DIR OUTPUT_DIR

Output: fig-*.pdf, tab-*.tex and numbers.tex with one LaTeX macro per quoted number."""
import sys, re, csv, calendar, time
import numpy as np, matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt
D, O = sys.argv[1].rstrip("/")+"/", sys.argv[2].rstrip("/")+"/"
BLUE, ORANGE, AQUA, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": "#b0b0b0", "axes.labelcolor": INK2, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 8.5, "axes.titlelocation": "left", "axes.axisbelow": True, "lines.linewidth": 1.2, "legend.frameon": False, "pdf.fonttype": 42})
N = {}                                    # LaTeX macro name -> text
def num(name, v, f="%.0f"):
    assert name.isalpha(), name
    s = f % v
    if abs(v) >= 1e4: s = s[:-3]+"{,}"+s[-3:]
    N[name] = s.replace("-", "$-$") if not float(f % v) == 0 else s.replace("-", "")
def table(name, rows): open(O+"tab-%s.tex" % name, "w").write("".join(" & ".join(r)+" \\\\\n" for r in rows))
def save(fig, name): fig.savefig(O+"fig-%s.pdf" % name, bbox_inches="tight", metadata={"CreationDate": None}); plt.close(fig)
def utc(s): return calendar.timegm(time.strptime("2026-12-16 "+s, "%Y-%m-%d %H:%M:%S"))
def load(f):
    """pulse log -> {second: row}; columns are explained in data/README.md"""
    r = {}
    for l in open(D+f):
        if l[0] != "#": v = list(map(int, l.split())); r[round(v[0]/1e9)] = v
    return r
def col(L, c, a, b): return np.array([L[k][c] for k in range(a, b) if k in L], float)
def d2(x):
    """second differences over three consecutive seconds of {second: ns}"""
    return np.array([x[k+2]-2*x[k+1]+x[k] for k in sorted(x) if k+1 in x and k+2 in x])
def jitter(x): return d2(x).std()/6**.5
def p(v, q): s = np.sort(np.abs(v)); return s[len(s)*q//100]
ns = lambda v, f="%.0f": ((f % v).replace("-", "$-$") if float(f % v) else (f % 0))

# ---------------------------------------------------------------- round 1: capture methods
R1 = load("round1-pulses.log"); IRQ = {}
for r in csv.reader(open(D+"irq-vs-pio.csv")):
    if r[0][0] != "#": IRQ[int(r[0])] = (float(r[1]), float(r[2]))
txt = open(D+"recorded/pps-approaches.txt").read(); SEG = {}
for m in re.finditer(r"=== (\d+)\s+(.*?)\s+\[(\d\d:\d\d:\d\d) UTC, 240s\] (\d+)C(.*?)(?====|###)", txt, re.S):
    SEG[int(m[1])] = dict(a=utc(m[3]), temp=m[4], sysmax=int(re.search(r"system clock offset.*max\|x\| (\d+)", m[5])[1]))
NAMES = {1: "Polling", 2: "Polling + PIO", 3: "PIO only", 4: "Polling + PIO, own CPU, 1.5 GHz", 5: "PIO only, own CPU, 1.5 GHz", 6: "Polling + PIO, own CPU, 2.4 GHz",
         7: "PIO only, own CPU, 2.4 GHz", 8: "Polling + PIO, full load", 9: "PIO only, full load", 10: "PIO only, own CPU, full load"}
rows = []
for i, s in SEG.items():
    a, b = s["a"], s["a"]+240
    x = {k: R1[k][6]/1000 for k in range(a, b) if k in R1}; s["j"] = jitter(x); s["d2"] = d2(x)
    late = np.array([IRQ[k][0]-IRQ[k][1] for k in range(a, b) if k in IRQ]); s["late"] = late
    rows.append([NAMES[i], str(len(x)), ns(s["j"], "%.1f"), ns(p(s["d2"], 99)), ns(np.median(late)/1000, "%.1f"), ns(late.max()/1000, "%.1f"), str(s["sysmax"])])
table("round1", rows)
for i, n in ((1, "Poll"), (3, "Pio"), (9, "PioLoad")): num("jit"+n, SEG[i]["j"], "%.0f" if i != 3 else "%.1f")
num("lateIdleMin", np.median(SEG[2]["late"])/1000, "%.1f"); num("lateIdleMax", np.median(SEG[3]["late"])/1000, "%.1f")
num("lateMin", min(s["late"].min() for s in SEG.values())/1000, "%.1f"); num("lateLoad", np.median(SEG[9]["late"])/1000, "%.1f"); num("lateWorst", max(s["late"].max() for s in SEG.values())/1000)
irq = {k: v[0] for k, v in IRQ.items()}                    # same pulse, so the clock's own motion cancels in the difference
num("jitIrq", jitter({k: R1[k][6]/1000+IRQ[k][0]-IRQ[k][1] for k in range(SEG[2]["a"], SEG[2]["a"]+240) if k in IRQ and k in R1}))
fig, ax = plt.subplots(figsize=(6.1, 2.5))
for i, c, n in ((2, BLUE, "idle, CPU awake (polling)"), (3, ORANGE, "idle, CPU asleep before the pulse"), (9, AQUA, "all CPUs loaded")):
    v = np.sort(SEG[i]["late"])/1000; ax.step(v, np.arange(1, len(v)+1)/len(v)*100, color=c, lw=1.8, where="post", label=n)
ax.set(xlabel="interrupt timestamp minus true edge (µs)", ylabel="pulses (%)", xlim=(0, 62), ylim=(0, 101)); ax.legend(loc="lower right", fontsize=7.5); save(fig, "irq")

a = SEG[2]["a"]; fig, axs = plt.subplots(1, 2, figsize=(6.1, 2.1), sharey=True)
f = {k: R1[k][6]/1000 for k in range(a, a+240) if k in R1 and R1[k][1]}; c = {k: f[k]+R1[k][2] for k in f}
num("jitCoarse", jitter(c))
for ax, x, n, co in ((axs[0], c, "CPU polling", ORANGE), (axs[1], f, "PIO, same pulses", BLUE)):
    v = d2(x); ax.plot(np.arange(len(v)), v, ".", ms=3.5, color=co); ax.set_title("%s: jitter %.0f ns" % (n, jitter(x))); ax.set_xlabel("pulse")
axs[0].set_ylabel("second difference (ns)"); save(fig, "capture")

rows = []                                                  # first attempt: tune the system around the interrupt
for l, j, m in re.findall(r"=== (.*?)\s+\[.*?pulse jitter\s+: stdev\(diff\)/sqrt2=\s*(\d+).*?max\|x\|=\s*(\d+)", open(D+"recorded/pps-jitter-experiments.txt").read(), re.S):
    n = {"1": "No change", "2": "Pulse interrupt on its own CPU", "3": "+ fixed maximum CPU clock", "4": "+ CPU 3 isolated", "5": "+ CPU 3 never idle", "A": "PCIe power saving off", "B": "+ pulse interrupt on its own CPU"}[l[0]]
    rows.append([n, j, m])
table("tuning", rows); assert len(rows) == 7
RT = {n: [int(x) for x in re.findall(n+r" min \d+ p10 \d+ median (\d+)", open(D+"recorded/rp1-rtt.txt").read())] for n in ("GPIO input", "Ethernet clock")}
num("rttGpio", np.median(RT["GPIO input"])); num("rttPhc", np.median(RT["Ethernet clock"]))

# ---------------------------------------------------------------- round 2: ways to steer the PHC
R2 = load("round2-pulses.log"); txt = open(D+"recorded/pps-round2.txt").read(); rows = []; S2 = {}
for m in re.finditer(r"=== (\w) (.*?) \[(\d\d:\d\d:\d\d)\]", txt): S2[m[1]] = utc(m[3])
for k, n in (("A", "Kernel servo, gain 0.6"), ("B", "Kernel servo, gain 0.3"), ("D", "chrony 1 s + phc2sys"), ("E", "chrony 16 s + phc2sys")):
    a = S2[k]; v = [col(R2, 7, a+x, a+y) for x, y in ((0, 150), (150, 270), (270, 390))]
    rows.append([n]+[ns(z.std(), "%.0f") for z in v]+["{:,}".format(int(abs(z).max())) for z in v])
    num("worst"+k, max(abs(z).max() for z in v))
table("round2", rows); m = col(R2, 7, S2["C"]-120, S2["C"]); num("memStd", m.std()); num("memMax", abs(m).max())
fig, axs = plt.subplots(3, 1, figsize=(6.1, 3.9), sharex=True)
for ax, k, n in zip(axs, "ADE", ("Kernel servo", "chrony every second + phc2sys", "chrony every 16 s + phc2sys")):
    a = S2[k]; t = np.array([x for x in range(a, a+390) if x in R2]); y = np.array([R2[x][7] for x in t]); big = abs(y).max() > 2000
    ax.axvspan(150, 270, color="#f3f3f3", lw=0); ax.plot(t-a, y/1000 if big else y, color=BLUE); ax.set_title(n); ax.set_ylabel("µs" if big else "ns")
axs[0].text(152, axs[0].get_ylim()[1], "CPU heating", va="top", fontsize=7, color=INK2); axs[2].set_xlabel("time (s)"); axs[2].set_xlim(0, 390)
fig.align_ylabels(); fig.tight_layout(h_pad=.4); save(fig, "round2")

# ---------------------------------------------------------------- 15 minutes with two heat cycles, temperature model
CY = load("cycles-pulses.log"); a, b = (int(open(D+"cycles."+x).read()) for x in ("start", "end")); T = {}
for l in open(D+"temperature.log"): f = l.split(); T[int(f[0])] = (int(f[1])/1000, int(f[2])/1000)
v = col(CY, 7, a, b); fr = col(CY, 8, a, b); tc = np.array([T[k][0] for k in range(a, b) if k in T])
for n, x, f in (("cycN", len(v), "%d"), ("cycMean", v.mean(), "%.1f"), ("cycStd", v.std(), "%.0f"), ("cycPnn", p(v, 99), "%.0f"), ("cycMax", abs(v).max(), "%.0f"),
                ("cycTmin", tc.min(), "%.0f"), ("cycTmax", tc.max(), "%.0f"), ("cycFspan", np.ptp(fr), "%.0f")): num(n, x, f)
fig, axs = plt.subplots(3, 1, figsize=(6.1, 3.9), sharex=True); t = [k for k in range(a, b) if k in CY]
for ax, x, y, n, u in ((axs[0], t, [CY[k][7] for k in t], "PHC minus GPS pulse", "ns"), (axs[1], t, [CY[k][8]/1000 for k in t], "Frequency correction applied by the servo", "ppm"),
                       (axs[2], [k for k in range(a, b) if k in T], [T[k][0] for k in range(a, b) if k in T], "CPU temperature", "°C")):
    ax.plot(np.array(x)-a, y, color=BLUE); ax.set_title(n); ax.set_ylabel(u)
axs[2].set_xlabel("time (s)"); axs[2].set_xlim(0, b-a); fig.align_ylabels(); fig.tight_layout(h_pad=.4); save(fig, "cycles")

ks = [k for k in sorted(CY) if a-40 <= k < b]; F = {ks[0]: 0.}                     # free-running phase: undo the corrections
for q, k in zip(ks, ks[1:]): F[k] = F[q]+(CY[k][7]-CY[q][7])-CY[k][8]*(k-q)
tk = [k for k in range(min(ks), max(ks)+1) if k in T]
def lp(tau):
    o = {}; s = T[tk[0]][0]; q = tk[0]
    for k in tk: s += (T[k][0]-s)*(1-np.exp(-(k-q)/tau)); q = k; o[k] = s
    return o
W = 8; cut = a+120+150+180; Y = {k: (F[k+W]-F[k-W])/(2*W) for k in ks if k-W in F and k+W in F and k in T}
tr = [k for k in Y if k < cut]; va = [k for k in Y if k >= cut]; best = None
for taus in [(x,) for x in (10, 20, 40, 80, 160)]+[(x, y) for x in (5, 10, 20, 40) for y in (60, 120, 240)]:
    L = [lp(x) for x in taus]; me = [np.mean([l[k] for k in tr]) for l in L]
    row = lambda k: [1]+[l[k]-q for l, q in zip(L, me)]
    c = np.linalg.lstsq(np.array([row(k) for k in tr]), np.array([Y[k] for k in tr]), rcond=None)[0]; M = {k: float(np.dot(c, row(k))) for k in tk}
    e = np.std([Y[k]-M[k] for k in tr])
    if best is None or e < best[0]: best = (e, taus, c, M)
e, taus, c, M = best; assert taus == (40, 240), taus
num("tcOne", c[1], "%.2f"); num("tcTwo", c[2], "%.2f"); num("fitRaw", np.std([Y[k] for k in va])); num("fitRes", np.std([Y[k]-M[k] for k in va])); rows = []
for H in (10, 30, 60):
    A, B = [], []
    for k in va:
        if k-30 in F and k+H in F and k-30 in M and k+H in M:
            f0 = (F[k]-F[k-30])/30; x = F[k+H]-F[k]-f0*H; A.append(x)
            B.append(x-(np.mean([M[z] for z in range(k, k+H) if z in M])-np.mean([M[z] for z in range(k-30, k) if z in M]))*H)
    r = lambda v: np.sqrt(np.mean(np.square(v))); rows.append(["%d s" % H, ns(r(A)), ns(r(B))])
table("model", rows)

# ---------------------------------------------------------------- simulated GPS loss, live
CO = load("coast-pulses.log"); rec = [tuple(map(int, re.findall(r" s\s+(-?\d+)", l))) for l in open(D+"recorded/coast-test.txt") if l.startswith("run")]
lab = [(r, tc, h) for r in (1, 2) for tc in (1, 0) for h in (0, 1)]; st = []; k0 = min(CO)
for r in rec:                                  # find each coast by its recorded readings after 10, 30 and 60 s
    hit = [k for k in CO if all(k+o in CO and CO[k+o][7] == x for o, x in zip((10, 30, 60), r))]; assert len(hit) == 1, (r, hit); st.append(hit[0])
fig, axs = plt.subplots(1, 2, figsize=(6.1, 2.4)); rows = []
for (r, tc, h), s, x in zip(lab, st, rec):
    y = [CO[s+i][7]/1000 for i in range(61)]; axs[h].plot(range(61), y, color=BLUE if tc else ORANGE, ls="-" if r == 1 else "--")
    rows.append([("Heating" if h else "Steady"), ("with" if tc else "without"), str(r)]+[ns(z) for z in x])
for ax, n in zip(axs, ("Steady temperature", "CPU heating")): ax.set_title(n); ax.set_xlabel("seconds without GPS"); ax.set_xlim(0, 60)
axs[0].set_ylabel("PHC minus GPS pulse (µs)"); axs[1].plot([], [], color=BLUE, label="temperature model"); axs[1].plot([], [], color=ORANGE, label="no model"); axs[1].legend(loc="lower left", fontsize=7.5)
fig.tight_layout(); save(fig, "coast"); table("coast", sorted(rows, key=lambda r: (r[0] != "Steady", r[1] != "with", r[2])))

# ---------------------------------------------------------------- receiver rounding error
Q = {k: v for k, v in load("qerr-pulses.log").items() if v[9] > -10**6}; raw = {k: v[6]/1000 for k, v in Q.items()}; cor = {k: raw[k]+Q[k][9]/1000 for k in Q}
num("qRaw", jitter(raw), "%.1f"); num("qCor", jitter(cor), "%.1f"); num("qN", len(Q), "%d"); E = {0: [], 1: []}
q = np.array([v[9]/1000 for v in Q.values()]); num("qSpan", abs(q).max(), "%.1f")
for l in open(D+"qerr-blocks.txt"): c, s, e = map(int, l.split()); E[c] += [Q[k][7]+Q[k][9]/1000 for k in range(s, e) if k in Q]
for c, n in ((0, "Off"), (1, "On")): num("qPhc"+n, np.std(E[c]), "%.1f"); num("qPhcMax"+n, np.abs(E[c]).max())
ks = sorted(Q); s = next(k for k in ks[200:] if all(z in Q for z in range(k, k+60))); t = np.arange(60); fig, ax = plt.subplots(figsize=(6.1, 2.2))
for x, c, n in ((raw, ORANGE, "pulse as received"), (cor, BLUE, "after correction")):
    y = np.array([x[s+i]-cor[s]-i*1e9 for i in t]); ax.plot(t, y-np.polyval(np.polyfit(t, np.array([cor[s+i]-cor[s]-i*1e9 for i in t]), 3), t), ".-", color=c, ms=4, label=n)
ax.set(xlabel="time (s)", ylabel="pulse residual (ns)", xlim=(0, 59)); ax.legend(ncol=2, loc="lower center", bbox_to_anchor=(.5, 1), fontsize=7.5); save(fig, "qerr")

# ---------------------------------------------------------------- long run of the final software
LR = load("longrun-pulses.log"); ks = sorted(LR); x = {k: LR[k][7]+(LR[k][9]/1000 if LR[k][9] > -10**6 else 0) for k in ks}; v = np.array([x[k] for k in ks])
TL = {int(l.split()[0]): int(l.split()[1])/1000 for l in open(D+"longrun-temperature.log")}
for n, z, f in (("lrN", len(ks), "%d"), ("lrMin", (ks[-1]-ks[0]+1)/60, "%.0f"), ("lrMiss", ks[-1]-ks[0]+1-len(ks), "%d"), ("lrMean", v.mean(), "%.2f"), ("lrStd", v.std(), "%.1f"), ("lrPnn", p(v, 99), "%.0f"), ("lrMax", abs(v).max(), "%.0f"),
                ("lrTmin", min(TL[k] for k in ks if k in TL), "%.0f"), ("lrTmax", max(TL[k] for k in ks if k in TL), "%.0f"), ("lrQ", sum(LR[k][9] > -10**6 for k in ks)/len(ks)*100, "%.1f")): num(n, z, f)
ping = np.array([LR[k][4] for k in ks]); num("rttPingMin", p(ping, 1)); num("rttPingMax", p(ping, 99)); num("biasPtp", (p(ping, 99)-np.median(RT["Ethernet clock"]))/2)
g = np.interp(np.arange(ks[0], ks[-1]+1), ks, v)                              # missing seconds are interpolated
taus = [t for t in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024) if t < len(g)//3]; win = np.lib.stride_tricks.sliding_window_view
mtie = [np.ptp(win(g, t+1), axis=1).max() for t in taus]
def tdev(x, n): s = np.convolve(x, np.ones(n)/n, "valid"); return np.sqrt(np.mean((s[2*n:]-2*s[n:-n]+s[:-2*n])**2)/6)
td = [tdev(g, t) for t in taus]
fig, axs = plt.subplots(2, 1, figsize=(6.1, 2.9), sharex=True); tt = [k for k in ks if k in TL]
axs[0].plot((np.array(ks)-ks[0])/60, v, color=BLUE, lw=.7); axs[0].set_title("PHC minus corrected GPS pulse"); axs[0].set_ylabel("ns")
axs[1].plot((np.array(tt)-ks[0])/60, [TL[k] for k in tt], color=BLUE, lw=.9); axs[1].set_title("CPU temperature"); axs[1].set_ylabel("°C"); axs[1].set_xlabel("time (min)"); axs[1].set_xlim(0, (ks[-1]-ks[0])/60)
fig.align_ylabels(); fig.tight_layout(h_pad=.4); save(fig, "longrun")
fig, ax = plt.subplots(figsize=(4.6, 2.4)); ax.loglog(taus, mtie, "o-", color=BLUE, ms=4); ax.loglog(taus, td, "o-", color=ORANGE, ms=4)
for y, n in ((mtie, "MTIE"), (td, "TDEV")): ax.annotate(n, (taus[-1], y[-1]), xytext=(6, 0), textcoords="offset points", va="center")
ax.set(xlabel="observation interval (s)", ylabel="ns"); save(fig, "mtie"); num("mtieLong", mtie[-1]); num("mtieTau", taus[-1], "%d"); num("tdevOne", td[0], "%.1f")

open(O+"numbers.tex", "w").write("".join("\\newcommand{\\%s}{%s}\n" % i for i in sorted(N.items())))
for k, v in sorted(N.items()): print("%-14s %s" % (k, v))
