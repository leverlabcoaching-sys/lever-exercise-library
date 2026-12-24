#!/usr/bin/env python3
"""Lever — regolazione uniforme dei video di esecuzione.

Uso:  python3 lever_video.py <video_grezzo> <CODICE> <cartella_uscita> [--target 110]

Cosa fa, sempre uguale per ogni video:
  1. se il video è HDR (iPhone, Dolby Vision/HLG) lo converte in standard SDR bt709
  2. misura la luminosità media e la porta al valore TARGET (stessa luce per tutti)
  3. leggero contrasto, colori neutri, verticale 1080x1920, 30 fps, audio rimosso
  4. salva "CODICE Nome esercizio.mp4" (il nome diventa il titolo su YouTube)
  5. salva un'anteprima "CODICE_prima-dopo.jpg" da mostrare per l'approvazione
"""
import json, os, subprocess, sys, statistics, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET_Y = 110        # luminosità media (0-255) uguale per tutti i video
CONTRAST = 1.06       # contrasto leggero
SATURATION = 1.0


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True)


def probe(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
               "stream=width,height,color_transfer,color_primaries:stream_side_data=rotation:format=duration",
               "-of", "json", path]).stdout
    j = json.loads(out)
    s = j["streams"][0]
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    return {"w": s["width"], "h": s["height"], "trc": s.get("color_transfer", ""),
            "dur": float(j["format"]["duration"]), "rot": rot}


def base_filter(info):
    hdr = info["trc"] in ("arib-std-b67", "smpte2084")
    f = []
    if hdr:
        f.append("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,"
                 "tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
    # verticale 1080x1920 senza deformare
    f.append("scale=1080:1920:force_original_aspect_ratio=decrease:flags=lanczos,"
             "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1")
    return ",".join(f), hdr


def mean_luma(path, vf, dur):
    vals = []
    for t in [dur * k / 6 for k in range(1, 6)]:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1",
                            "-vf", vf + ",signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
                            "-f", "null", "-"], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            if "YAVG=" in line:
                vals.append(float(line.split("YAVG=")[1]))
    return statistics.median(vals) if vals else TARGET_Y


def main():
    args = sys.argv[1:]
    target = TARGET_Y
    if "--target" in args:
        i = args.index("--target"); target = float(args[i + 1]); del args[i:i + 2]
    src, code, outdir = args[0], args[1].upper(), args[2]
    db = json.load(open(os.path.join(HERE, "esercizi.json"), encoding="utf-8"))
    if code not in db:
        sys.exit(f"Codice {code} non trovato")
    name = db[code]["name"].replace("/", "-")
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, f"{code} {name}.mp4")

    info = probe(src)
    vf0, hdr = base_filter(info)
    y = mean_luma(src, vf0, info["dur"])
    # gamma per portare la media al target (gamma>1 schiarisce, <1 scurisce)
    import math
    g = math.log(max(y, 1) / 255) / math.log(target / 255) if 0 < y < 255 else 1.0
    g = max(0.6, min(1.6, g))
    vf = f"{vf0},eq=gamma={g:.3f}:contrast={CONTRAST}:saturation={SATURATION}"

    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", vf, "-r", "30", "-an",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-movflags", "+faststart", out])
    y2 = mean_luma(out, "null", probe(out)["dur"])

    # anteprima prima/dopo
    t = info["dur"] / 2
    prev = os.path.join(outdir, f"{code}_prima-dopo.jpg")
    with tempfile.TemporaryDirectory() as td:
        a, b = os.path.join(td, "a.png"), os.path.join(td, "b.png")
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1",
             "-vf", ("zscale=t=bt709:m=bt709:r=tv,format=yuv420p," if hdr else "") +
             "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,scale=540:-2", a])
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", out, "-frames:v", "1",
             "-vf", "scale=540:-2", b])
        run(["ffmpeg", "-y", "-v", "error", "-i", a, "-i", b, "-filter_complex", "hstack", "-q:v", "3", prev])
    print(json.dumps({"output": out, "anteprima": prev, "hdr": hdr, "luma_prima": round(y, 1),
                      "luma_dopo": round(y2, 1), "gamma": round(g, 3),
                      "mb": round(os.path.getsize(out) / 1e6, 1)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
